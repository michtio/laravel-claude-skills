# Single use, counters and throttles on cache stores and tables

Gap: covered partly by Boost (laravel-best-practices, rules/caching.md: "Use `Cache::add()` for atomic conditional writes"; "Configure failover cache stores in production")

Boost says `Cache::add()` writes atomically and that a failover store tries the next store when one throws. It does not say on which drivers `add` is really atomic, what the shipped failover store falls back to, how a single-use token or an exact counter breaks under two requests, or how to prove the fix. This reference covers single-use consumption (codes, challenges, magic links), counters and throttles, and the deadlock a "burn the old rows, insert the new one" write runs into.

## Pitfall 1: Cache::pull() is not a single-use consume

- `Cache::pull()` is `get` then `forget` (`Repository::pull`), not atomic on any driver: two requests can both read the value before either deletes it, and both pass.
- `DatabaseStore::forget` returns true even when no row was deleted, so the result of the delete cannot name the winner either.
- Single-use consumption needs an atomic marker, `Cache::add()` on a driver whose `add` is atomic (below), or a non-blocking lock around the read and the delete: `Cache::lock()->get()` returns false at once when another request holds it. Never a blocking `block()` around a consume that must refuse the loser.
- Pass a TTL: `Repository::add` calls the driver's own `add` only when a TTL is given; without one it runs `get` then `put` even on Redis.

```php
// One winner: the marker write is the consume.
if (! Cache::store('redis')->add('code-used:'.hash('sha256', $code), true, now()->addMinutes(15))) {
    throw new CodeAlreadyUsed();
}
```

## Pitfall 2: only some drivers have an atomic add

`Repository::add` calls the store's `add` when the method exists and otherwise falls back to `get` then `put`, which two requests can both win. Having the method is no proof either.

- The drivers with an atomic `add`, by class: RedisStore (a Lua script), MemcachedStore, DatabaseStore (`insertOrIgnore` on the key), DynamoDbStore (a conditional put) and FileStore (`flock`).
- No `add`, so `get` then `put`: ArrayStore, ApcStore, SessionStore, NullStore and any custom driver without one.
- StorageStore has an `add`, but it is itself `get` then `put`: never trust `method_exists($store, 'add')`, it does not prove atomicity.
- FailoverStore forwards `add` to whichever member answers, and the shipped `config/cache.php` defines `failover` as `database` then `array`: unwrap FailoverStore and judge every member, because an `instanceof ArrayStore` check never sees the array behind it.
- Unwrap a failover store through `cache.stores.<name>.stores` and check each named store's driver against the allowlist at boot, refusing the rest by class, for single use, locks and exact counters alike.
- Refuse the array store outside tests for single-use or lock-like cache use: it lives for one request under PHP-FPM, so every request starts with an empty store.
- With local files on several servers (the file store), a challenge is refused everywhere but the issuing server: the file store is atomic on one server only, so use a shared store for anything a load balancer spreads.

## Pitfall 3: an evicted marker reopens the token

A marker-only design ("the token is used when its used-marker exists") passes twice when the store evicts the marker early: Redis and Memcached evict under memory pressure (an LRU policy) while the issued record survives in another key or table.

- Remove the issued record after use, so eviction of the used marker cannot reopen it: the record is the token, the marker only arbitrates the race.
- Single-use keys get a TTL, never forever: a forever key is never evicted by expiry, and without a TTL the driver's atomic `add` is skipped (pitfall 1).
- Key by a hash of the token (`hash('sha256', $token)`), never the raw token, so a cache dump holds no live secret.

## Pitfall 4: write-once keys are never dropped

- The database and file drivers drop an expired entry only when that key is read again, so a key written once and never read (a used marker, an abandoned challenge) stays forever: plan a prune for write-once keys, or use a store with native expiry (Redis, Memcached, DynamoDB). `cache:prune-stale-tags` cleans Redis tags only.
- `MemcachedStore::put` returns false on failure without throwing: check the result of `put`, or an outage looks like a written key.
- Rate limit any endpoint that writes a key for a guest: an unthrottled guest endpoint fills the store, and on the database or file driver nothing removes it.
- A package that writes write-once keys ships a prune command for the database and file stores and schedules it itself with `callAfterResolving(Schedule::class, ...)` in its provider, so no consumer has to remember the schedule entry.
- A file store cannot be scoped by key, because its paths are sha1 hashes of the key with no key in the file: a prune can only delete expired files. Recommend a dedicated file store path for the package's keys, so its prune touches nothing else.

## Pitfall 5: RateLimiter is not an exact counter

`RateLimiter::hit()` (and `increment()`) runs `add(key, 0)`, `increment(key)`, then `put(key, $amount)` when its own `add` lost and the count reads back as `$amount`. Under concurrency a request that lost the `add` but increments first resets the counter with that `put`: RateLimiter is not an exact counter under concurrency, and parallel requests lose a hit (6 sends against a limit of 5 in field runs). It is fine for request throttling.

- An exact "at most N" uses an atomic add plus increment without the reset (`Cache::add($key, 0, $ttl)`, then `Cache::increment($key)` and compare), a Redis Lua script, or a guarded UPDATE (`UPDATE ... SET hits = hits + 1 WHERE key = ? AND hits < ?`, and check the affected rows).
- An add-plus-increment throttle fails open on stores that do not share or do not store: NullStore returns false from `put` and `increment`, ArrayStore lives for one request, and `FileStore::increment` is a read then a `put`, so parallel hits are lost. Check the throttle store's class at boot, as for single-use stores.
- `DatabaseStore::increment` never checks the expiration column: only `get` and `add` drop an expired row, so a counter past its window keeps counting until something reads it. Set the expiry again when the increment returns 1, or read before you count.
- A number read back from a cache store may be a string: `RedisStore` stores numbers raw and `get()` returns them as digit strings (Illuminate/Cache/RedisStore.php, `unserialize()` returns a numeric value as it came back), so `is_int($start)` is false only on Redis, the window start looks missing, and a fixed window restarts on every hit. Parse digit strings (`is_numeric($value) ? (int) $value : null`), never `is_int`.
- A random value kept in a cache entry (a generation, a nonce, a hex token) can come back as a number: `DynamoDbStore` stores any `is_numeric` string as a number (type N; Illuminate/Cache/DynamoDbStore.php `serialize()` and `type()`) and returns it as int or float, so a hex generation of digits only (`'0123'`, or `'1e5'`, which loses its form) loses its leading zeros or its form, and a strict compare with the issued value fails, or two values compare equal that were not. Make the value non-numeric before it is stored (a letter prefix, `'g'.bin2hex(random_bytes(16))`) and check it on read: refuse anything that is not a string with the prefix, as a missing entry.
- With several throttle buckets (per address and per account), count them in a fixed order and stop at the first over the limit (short-circuit): counting all of them lets each bucket refuse a different request, so fewer than the limit get through.
- A per-IP throttle that buckets IPv6 clients by /64 unwraps an embedded IPv4 first: a plain prefix mask puts every IPv4-mapped address (`::ffff:a.b.c.d`, inside `::ffff:0:0/96`) in the one bucket `::/64` and every NAT64 address (`64:ff9b::/96`) in `64:ff9b::/64`, so one noisy IPv4 client behind a dual-stack proxy throttles them all; bucket the unwrapped IPv4 by its full address, with a test row for each form.
- On the database cache store the statements written by a counter that calls `add()` then `increment()` depend on whether its key already exists: `DatabaseStore::add()` reads the key first (an expired key is deleted first) and runs no INSERT when it exists, `increment()` is a locking read (`lockForUpdate()`) then an UPDATE (a missing key: the locking read only), and `touch()` is an UPDATE (Illuminate/Cache/DatabaseStore.php). A throttle that counts every unknown subject on one shared key therefore writes UPDATEs where a known subject's fresh key writes an INSERT, a difference that tells which subjects exist (enumeration) to anyone who sees the statements or their timing: when the answer must not say whether the subject exists, key both branches per subject, and run the equal-write test on a `database` cache store too.
- A decoy branch that stands in for an issuance (an unknown subject, a disabled channel) answers as the issuing branch does, its throttle refusal included. It hits the same per-address limiter key exactly as the issuing branch does: a decoy that skips the hit never reaches 429 while a known subject does, which tells them apart. It checks the limit at the same point relative to that hit as the issuing branch (both before the hit or both after it), or the two refuse one request apart. The check reads without another hit: over the limit when `RateLimiter::attempts() >= $max` and `RateLimiter::availableIn() > 0`, the condition `RateLimiter::tooManyAttempts()` tests without its reset (`availableIn()` alone is above 0 from the first hit; `attempts()` alone stays at the limit after the timer expires, where `tooManyAttempts()` resets the counter and answers under the limit). Over the limit it answers 429 with the same Retry-After, else 200. Never 200 where the issuing branch answers 429.
- Prove a counter with parallel processes and exact expected counts (see [testing](testing.md), the racer): a sequential test passes either way.

## Pitfall 6: a guarded single-use UPDATE that only a lucky race proves

`UPDATE codes SET consumed_at = ? WHERE id = ? AND consumed_at IS NULL`, then "one affected row means I won", is the right guard. Proving it with parallel processes alone can pass by accident: PDO's MySQL driver reports changed rows, not matched rows, so two consumes in the same second that write the same timestamp both see 0 or 1 for reasons unrelated to the guard.

- Prove the guard by interleaving: hook the first consume's read (`DB::listen` on its SELECT), run a second consume between the read and the update, and give the two updates different written values (move the clock one second). Remove the `IS NULL` guard and the test goes red.
- When the answer reads another table after the burn (an account lookup by address that decides sign in or create), single use per token is not enough: two distinct tokens that share the deciding key (two links for one address) each win their own burn, and both answer "create". Guard the key, not only the token: burn every live token of the key in the same guarded write, or take a lock on the key around the burn and the answer. Interleave a second call after the burn as well as after the read, and race two tokens of the same key in two processes.
- A read-free claim (insert-or-ignore, then one guarded UPDATE, no SELECT) gives the interleave hook nothing to fire on: the test silently falls back to two sequential claims. It still catches a removed guard, but atomicity is proved only by the read-then-write mutation: turn the claim into a SELECT then an UPDATE, and the hook fires on the mutant and the test goes red. List the two as separate proofs, guard removed and read-then-write.
- Eloquent's `Builder::update()` adds `updated_at` to every update (`addUpdatedAtColumn()`), so a guarded claim run through a model query also moves the row's last-write time, which can move it back under clock skew and shorten a retention window keyed on it. A guarded write that must leave `updated_at` alone goes through `->toBase()->update([...])` (the query builder adds no timestamp), or a model with timestamps off; the test asserts the timestamp did not move.
- A revert-to-prove of a claim-by-UPDATE whose second write writes the same value (the same step, the same timestamp) stays green on MySQL and MariaDB: under Laravel's default PDO options, which leave `PDO::MYSQL_ATTR_FOUND_ROWS` unset, they count changed rows, not matched rows, so the second claim's UPDATE with the condition removed affects 0 rows and the affected-row check still refuses it. Run that revert on PostgreSQL (it counts matched rows), or revert the condition and the affected-row check together, and say which engine proved it; never rely on MySQL's changed-rows count as the guard.

## Pitfall 7: burn then insert deadlocks

"Mark the earlier codes burned, then insert the new one" inside `DB::transaction()` is the InnoDB gap-lock deadlock under REPEATABLE READ: the UPDATE locks every index record it scans and the gaps between them, the gap locks of two transactions coexist, and each INSERT then waits on the other's gap lock (MySQL manual, innodb-locking and innodb-locks-set).

- An index on the supersede predicate does not stop the deadlock: an UPDATE that matches no row still takes a gap lock, and concurrent inserts into that gap deadlock (error 1213, "Deadlock found when trying to get lock").
- Insert first, commit, then read `MAX(id)` over all the subject's rows of that kind and origin, used and burned ones included, never the newest live id, and burn the live rows below it (`UPDATE codes SET burned_at = ? WHERE member_id = ? AND id < ? AND consumed_at IS NULL AND burned_at IS NULL`, bound to that maximum). Burning below your own id, or below the newest live id, leaves a hole: B inserts 6 and commits, 6 is used, then A commits 5; reading the newest live id sees 5 and burns nothing, so 5 stays live, while `MAX(id)` over every row is 6 and burns 5. Select-then-update (select the live ids with a plain read, then update by primary key) avoids the deadlock but is not race-free on its own: two overlapping issuances each burn only the rows they saw, both new codes stay live, and once the newest is used the older one is the newest live row and is accepted until it expires.
- Or retry on 1213: `DB::transaction($callback, attempts: 3)`. `DB::transaction()` retries a deadlock only when `attempts` is above 1, and the default is 1.
- A multi-row burn (`UPDATE codes SET burned_at = ? WHERE id IN (...)`) locks rows in the order its scan meets them; on PostgreSQL that is heap order, and an updated row moves, so two supersedes of one member that burn overlapping rows deadlock (`40P01`) while MySQL and MariaDB stay green. Lock first with `SELECT id FROM codes WHERE id IN (...) ORDER BY id FOR UPDATE` (PostgreSQL takes the row locks after the sort), then update the locked ids; every multi-row burn uses the same order, by primary key. A gate that races burns runs on PostgreSQL too, not only on InnoDB.
- A NOT NULL `timestamp` column with no default gets `ON UPDATE CURRENT_TIMESTAMP` on MySQL 5.7 and on MariaDB before 10.10 (with `explicit_defaults_for_timestamp` off), and only on the first TIMESTAMP column in the table, so an expiry column that is the table's first TIMESTAMP moves on every update of the row: use `dateTime` for expiry columns.

## Pitfall 8: a won claim burned by a side effect that failed

A once-per-period claim ("alert once per new place", "one reminder a day") is won, then followed by side effects: queue the mail, fire the event, write the audit. When the queue push throws, the claim is spent and the side effect never happened; when the claim row also records the fact the claim was about (the place is now known), it never fires again.

- Claim-then-side-effect flows release the claim when the side effect fails, touching only the row the claim stamped: catch around the side effects, give the claim back (delete the row this call inserted, or reset the claim column where it still equals this claim's stamp), then rethrow.
- Run the side effects the package owns before the consumer-visible one: record the audit before dispatching the event a consumer listens to.
- When the row's existence is itself the "known" flag, the give-back deletes the stamped row whoever inserted it: a racer whose insert was ignored can still win the guarded UPDATE, and resetting only the stamp leaves the row, so the place stays known with no alert sent. A losing racer can still re-insert the row after the delete, so the docs call the give-back best effort under concurrent requests, never a promise that the place stays new.
- Test the release with a queue connection whose push throws: the database queue driver with no jobs table in the test database, then assert the claim is free again and a second attempt wins.

## Pitfall 9: insert-or-ignore stores a truncated value that never matches

`insertOrIgnore()` is `INSERT IGNORE` on MySQL, which downgrades errors to warnings, truncation included: a lookup that returns `Portugal` for a `char(2)` country column stores `Po`, every later exact-match read misses, and a claim keyed on it is new forever. A plain `insert()` would have failed loudly.

- Validate width and form before insert-or-ignore: bound each value to its column length and expected shape (`mb_strlen`, an anchored pattern such as `/\A[A-Z]{2}\z/`) and refuse or normalize what does not fit, because INSERT IGNORE truncates silently.
- Bound every column of the unique key, ids included, before insert-or-ignore: a member key longer than its column is truncated too, files a garbage row, and every exact-match read on the real key misses, with no error anywhere.
- Test it on MySQL with a value one character over the column width and assert it is refused or normalized before the insert: sqlite does not enforce `char` and `varchar` widths, so the bug never shows there.

## Pitfall 10: a throttle window kept in two keys

A throttle that keeps its count and its window start as two cache keys has a gap between the two writes, and a parallel hit in that gap sees a live counter with no start. The full recipe, every step in order, is the cache-store fixed window in [concurrency](concurrency.md); the rules below are why it is shaped that way.

- A counter and its window start kept in two keys and written counter first are not atomic: a missing start is ambiguous (a fresh window, or another hit between the counter's `add` and its start write), and "reset the counter when the start is missing" lets a racer past the limit.
- Write the window start first with `add`: that add decides who owns the window, and only its winner opens it.
- The counter is keyed by the window start (`throttle:{key}:{start}`), so a new window starts a new counter and an old counter never leaks into it.
- A stale start moves on by whole windows, never to the hit's own time: `$start + $window * floor(($now - $start) / $window)`, so every process computes the same next start.
- Or write both keys in one atomic step (one Redis script) when the store has one.

## Pitfall 11: a mailed link built on the request's host

- `route()` and `url()` in a request build on the request's `Host` header, and on `X-Forwarded-Host` behind `trustProxies(at: '*')`, so a magic link, password reset or verification link mailed from a request with a forged `Host` carries the token to that host. Build mailed links on the `APP_URL` root by default. Use the request's host only when `Request::getTrustedHosts()` is non-empty (the `trustHosts()` middleware set the trusted host patterns, so Symfony's `getHost()` has already thrown `SuspiciousOperationException` for any other host; the list is empty when `trustHosts()` is not configured, in `local` and under unit tests), or when the route group is pinned to a domain read from config (`Route::domain($domain)`), so routing fixes the host. Build on `APP_URL` with `URL::useOrigin(config('app.url'))` and reset it with `URL::useOrigin(null)` in a `finally`: the URL generator is shared state that Octane and queue workers keep between requests and jobs; never use the deprecated `forceRootUrl()`. With `APP_URL` empty and no trusted source, refuse rather than mail a link.

## Pitfall 12: a burn that replaces the token hash

- A store that burns a link by replacing its token hash (with a claim value) keeps no row under that hash, so a second consume of the same link finds no row and the store reports it `unknown`, never `already_used`: the consumer passes the store's reason on as given to its internal result and its log, while the reply the user sees stays the same for every reason (see Pitfall 5's decoy rule: a reply that varies by reason tells callers which links exist), and a gate expects the reason the store's burn produces, never the one a store that flags used rows would give.

## Pitfall 13: a throttle counted after the check

- A throttle that guards a check (a one-time code, a password, a recovery code) reserves its slot atomically before the check (an atomic add plus increment, or a guarded UPDATE, refusing over the limit before anything is checked) and gives it back on a pass; never count a failure only after the check: a parallel burst has every attempt checked before any failure is counted, so guesses per window equal the concurrency, not the limit. Prove it with the throttle racer in [testing](testing.md).

## Pitfall 14: a lockout kept in its own key

A lockout (refuse every attempt for N minutes after the limit) kept in its own cache key, apart from the counter, and written only by the request whose hit reached the limit, has a dead state: the count sits at the limit with no lock when that request's lock write fails or its process dies, and every later attempt is refused by the counter or let through, never locked, until the window ends. A lock derived from the count (locked while the count is at the limit) has no such state; when the lock must live in its own key (it escalates, or outlives the window), close the gap:

- Mark the reaching slot settled only after the lock is stored: a slot marked settled before the lock write leaves nobody to retry the lock when that write fails.
- Store the lock with `add` (with a TTL), so one winner escalates the lockout and fires its event and notice; a request whose `add` lost neither escalates again nor fires.
- Let the next refusal lock: a request refused because the count sits at the limit without a lock stores the lock itself with the same `add`, so a failed or dead writer leaves the dead state for one request only.
- Measure an escalation memory (how long an earlier lockout counts toward the next, longer one) from the lockout's end, not its start: measured from the start, a memory no longer than the lockout itself has already passed when the lockout ends, so the next lockout never escalates.
- Test it with a store double whose first lock write throws: the next refused attempt must store the lock, only one of two racing attempts at the limit fires the event, and a lockout after the first one ends inside the memory escalates.

## How to test it

- Atomicity without a shared service in CI: interleave at every store step. Wrap the store in a recording double that, before each store operation of the first request in turn (every store step), runs a complete second request. Every cut must give exactly one success. The double's `add` must be atomic, as on a real driver, or the test proves the double wrong instead of the code. A blocking `block()` lock waits in-process (the second request would block the test forever), so this recipe pins non-blocking locks and atomic adds only.
- A naive `Cache::pull()` consume fails that test; an atomic `add` marker or a `Cache::lock()->get()` passes it.
- Eviction: delete the used marker by hand after a successful consume, then consume again: it must be refused because the issued record is gone.
- Counters and deadlocks: parallel processes on the real engine, with exact counts; see the racer in [testing](testing.md).
- Throttle windows: assert allowed and refused hits per window (the limit let through, the next one refused, a fresh window accepted again), never key names, so a change of key layout keeps the tests.
- Burn order: issue two codes for one member (insert the older one live after the newer one to simulate the overlap), consume the newest code, then the older one is refused.

## Check

Review only. For every single-use, lock-like or exact-count use of the cache, find the store, unwrap any failover store and confirm each member is on the atomic allowlist; for every guarded UPDATE, look for the interleaving test.
