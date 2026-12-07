# Transactions: boundaries and side effects

Gap: covered partly by Boost (laravel-best-practices, rules/mail.md: "Dispatch queued mail after commit"; rules/events-notifications.md: "Use ShouldDispatchAfterCommit inside transactions")

Boost covers queued mail, queued notifications and events: mark them after-commit so a rollback discards them. It also notes that this does not defer synchronous delivery. It does not cover what that leaves out: outbound HTTP and synchronous mail written inside the transaction, `DB::afterCommit()`, or the opposite mistake, where work that must succeed or fail together is split across transactions.

## Pitfall 1: a side effect inside the transaction

```php
DB::transaction(function () use ($order, $customer) {
    $order->update(['status' => 'paid']);
    $order->lines()->update(['locked' => true]);

    Http::post('https://fulfilment.example/orders', ['id' => $order->id]); // cannot be rolled back
    Mail::to($customer)->send(new OrderPaid($order));                      // sent even if we roll back

    $order->customer->increment('lifetime_cents', $order->total_cents);    // may throw: deadlock, constraint
});
```

### Why it bites

- The database rolls back. The HTTP request and the mail do not. If anything after them throws, the warehouse ships an order that is not paid, and the customer has a receipt for it.
- The network call runs while the row locks are held. A slow provider stalls every request waiting on those rows, and a timeout throws inside the transaction and rolls back a write that was fine.
- Deadlock retries make it worse: `DB::transaction($callback, 3)` runs the closure again, so the request and the mail go out again on every attempt.

### The fix

Do the side effect after the commit. Either move it below the transaction, or, when it is decided deep inside the transaction, register it with `DB::afterCommit()`. The callback runs only once the outermost transaction commits, and is dropped when it rolls back:

```php
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Mail;

DB::transaction(function () use ($order, $customer) {
    $order->update(['status' => 'paid']);
    $order->lines()->update(['locked' => true]);
    $order->customer->increment('lifetime_cents', $order->total_cents);

    DB::afterCommit(function () use ($order, $customer) {
        Http::post('https://fulfilment.example/orders', ['id' => $order->id]);
        Mail::to($customer)->send(new OrderPaid($order));
    });
});
```

`DB::afterCommit()` (and `Connection::afterCommit()`) attaches the callback to the last pending transaction of any connection, not of the connection it was called on: one `DatabaseTransactionsManager` (`db.transactions`) serves every connection, so a callback a package defers for a write on its own connection can hang on another connection's transaction: it runs when that one commits, even after the package's own transaction rolled back, and is dropped when that one rolls back after the package's write committed. A throwing callback skips every later one on that commit and surfaces after the PDO commit, when the write is already durable, so the caller sees an exception for a change that happened. Defer only when the package's own connection has a transaction open (`DB::connection($name)->transactionLevel() > 0`) and attach to that connection's record (`app('db.transactions')->callbackApplicableTransactions()->last(fn ($record) => $record->connection === $name)?->addCallback($callback)`); write security side effects (ending sessions, revoking tokens) inside the transaction, so they commit or roll back with the change, and defer only events and audit, each contained in its own `try`/`catch` so one failure skips no other (Pitfall 6).

For queued work, call `->afterCommit()` on the job (`NotifyFulfilment::dispatch($order->id)->afterCommit()`) or set `after_commit` on the queue connection. A side effect that is allowed to fail without undoing the write (email, search sync, a notification) belongs in a queued listener dispatched after commit, so a failure of its own does not reach the request.

Outside any transaction, `DB::afterCommit()` runs the callback straight away, so the same code is safe when called from a path that has not opened a transaction.

## Pitfall 2: one change split across transactions

The opposite mistake: steps that must succeed or fail together run in separate transactions, or one of them is moved into an event listener to "decouple" it.

```php
DB::transaction(fn () => $customer->decrement('credit_cents', $amount));      // committed
DB::transaction(fn () => $invoice->payments()->create(['amount_cents' => $amount])); // throws
```

The credit is spent and the payment it paid for is gone. The books still balance, and no routine check notices. The same happens when a write that must be posted together with the document is turned into an event: if the listener fails, the document stays without its posting.

### The fix

Do every step of the change inside one `DB::transaction()`, as direct synchronous calls. An event or queued listener is for side effects that may fail on their own, never for a write the change depends on.

```php
DB::transaction(function () use ($customer, $invoice, $amount) {
    $customer->decrement('credit_cents', $amount);
    $invoice->payments()->create(['amount_cents' => $amount, 'source' => 'credit']);
    $invoice->increment('amount_paid_cents', $amount);
});
```

Take document numbers inside the transaction that creates the document, with one atomic statement. A number taken before the transaction is lost when the transaction fails, and leaves a gap in the sequence.

## Pitfall 3: a caught query exception inside the caller's transaction

A listener or service that catches `QueryException`, logs it and carries on is fine on its own, but not inside a transaction someone else opened: InnoDB rolls the whole transaction back on a deadlock (error 1213), and PostgreSQL aborts it on any failed statement (every later statement fails with "current transaction is aborted"). The caller then keeps writing outside its transaction, or into a dead one, without knowing.

- A catch-and-log around a query rethrows the `QueryException` when the failing connection's `transactionLevel()` is above 0, so the code that opened the transaction sees the failure; or the README says the method must not be called inside a transaction.
- Read the level on the connection that failed, never the default one: `DB::connection($e->getConnectionName())->transactionLevel()`. A database queue or cache store can have its own connection, so the default connection's level throws needlessly in an intact transaction and still swallows the error that broke a transaction on the other connection.
- Why that recipe finds the right instance: `getConnectionName()` is what the connection passed in when it built the exception, `getNameWithReadWriteType()` (Illuminate/Database/Connection.php, lines 865 and 1588 in v13.44.1): the plain config name, or `name::read` and `name::write` only when the connection was itself resolved under that name, which `DB::connection()` caches under the same key.
- When the catch block also holds a fail-closed step (sign the user out, refuse the device, clear a stamp), the rethrow comes after every fail-closed step in that catch: sign out first, then rethrow. A rethrow placed first skips the sign-out, and the session guard has already stored the login id before it fired `Login`, so the next request is signed in.

```php
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;

try {
    $this->devices->record($user, $request);
} catch (QueryException $e) {
    Auth::guard('web')->logoutCurrentDevice(); // fail closed first
    Log::warning('Device check failed; signed out.', ['user_id' => $user->getKey()]);

    if (DB::connection($e->getConnectionName())->transactionLevel() > 0) {
        throw $e; // the caller's transaction is already rolled back or aborted
    }
}
```

## Pitfall 4: a read after a write on a read replica

On a connection with a `read` config, a write goes to the primary and a plain SELECT goes to the replica, which can lag behind it. A claim that burns a row and then reads it back, or a guard read before an update, can then see the state from before its own write.

- A read-after-write on a connection with a read replica reads the replica unless the connection is in a transaction, the query uses `useWritePdo()` (or the connection reads on its write connection, `useWriteConnectionWhenReading()`), or the connection is `sticky` and already wrote in this request; sticky holds per connection instance and per request (a long-running queue worker keeps it across jobs unless `Worker::$flushStickyConnections` is set), so with sticky off the readback reads a lagging replica.
- Inside a transaction `useWritePdo()` is redundant: the read PDO is the write PDO while a transaction is open, and `lockForUpdate()` sets it itself, so put the readback in the transaction rather than adding the call (a mutation that removes it stays green).
- Why: `Illuminate\Database\Connection::getReadPdo()` returns the write PDO while `transactions > 0`, when `readOnWriteConnection` is set, or when records were modified and `sticky` is on; `Illuminate\Database\Query\Builder::lock()` calls `useWritePdo()`, and `lockForUpdate()` calls `lock(true)`.
- A shared lookup that decides an outcome after a write elsewhere (an account lookup after a claim) reads the primary through an opt-in `useWritePdo()` on the one deciding query, so every other caller of the lookup keeps reading the replica; never wrap the lookup in a transaction or turn on `sticky` for the connection to get there. Its red test is the snapshot replica double of the `testing` reference: a second PDO holding a REPEATABLE READ snapshot, set with `setReadPdo()`, `sticky` off.

```php
use Illuminate\Support\Facades\DB;

DB::transaction(function () use ($code) {
    $claimed = DB::table('codes')->where('id', $code->id)->whereNull('used_at')->update(['used_at' => now()]);

    // Same transaction, so the write PDO: no useWritePdo() needed.
    $row = DB::table('codes')->where('id', $code->id)->first();
});
```

## Pitfall 5: savepoints and plans on PostgreSQL

Two PostgreSQL traps that MySQL and MariaDB do not show, both found in a per-call hot path that a caller can run many times inside its own transaction.

- `DB::transaction()` inside a caller's open transaction makes a savepoint; on PostgreSQL each savepoint that writes keeps a subtransaction lock until the top-level commit, so 10,000 calls in one caller transaction fail with `out of shared memory` (the `max_locks_per_transaction` pool runs out). In a hot path a caller may wrap, run the closure directly when `DB::transactionLevel()` is above 0, and open a transaction only when none is open.
- On a table created and filled in one transaction (no statistics yet), PostgreSQL plans `kind IN (...) AND (member_id = ? OR subject = ?)` on an index prefix and scans every row per call; write hot predicates as a `UNION ALL` of per-kind equality branches, which use the full indexes without statistics, and time the PostgreSQL suite so a plan like this shows as a slow run.

## Pitfall 6: side effects after a commit that removed the old state

- Events, sync listeners and a session end that run after a commit that already removed the old state strand the caller when one throws: a sync listener that throws loses the freshly generated one-time codes the caller never received, and a failed session end leaves a security setting turned off with no audit record. Keep each such side effect inside the all-or-nothing unit (the transaction), or contain it so the call completes with a record of what failed; the gate is one throwing listener per side effect, asserting all-or-nothing or completed with a record (see [single use and counters](single-use-and-counters.md), Pitfall 8, for a claim burned by a side effect that failed).

## How to test it

Fake the side effect, make the transaction fail after the point where the call is made, and assert nothing went out:

```php
it('sends nothing to fulfilment when the payment rolls back', function () {
    Http::fake();
    Mail::fake();
    $order = Order::factory()->create(['total_cents' => 5000]);
    Customer::updating(fn () => throw new RuntimeException('simulated deadlock')); // the increment fails

    expect(fn () => app(Checkout::class)->markPaid($order))->toThrow(RuntimeException::class);

    Http::assertNothingSent();
    Mail::assertNothingSent();
    expect($order->fresh()->status)->not->toBe('paid');
});
```

Move the `Http::post()` back inside the transaction, ahead of the failing step, and the test goes red. This works with `RefreshDatabase`: Laravel's testing transaction manager ignores the test's own wrapping transaction, so `DB::afterCommit()` callbacks run when the application's transaction commits, and are dropped when it rolls back.

For pitfall 2, force the second step to throw and assert the first step's change is gone (`expect($customer->fresh()->credit_cents)->toBe($before)`).

For pitfall 3, define a second connection in the test (a sqlite file database), open a transaction on it, make the caught query fail on that connection, and assert the exception reaches the caller; then make it fail with no transaction open and assert it is logged and swallowed. Read the level from the default connection instead and the first test goes red. For a catch with a fail-closed step, assert the follow-up request is a guest (on the file session driver, see [testing](testing.md)).

For pitfall 4, fake a lagging replica with a snapshot connection (the recipe in [testing](testing.md)) and assert the readback still sees the write; move the readback out of the transaction and the test goes red.

## Check

`NoSideEffectInTransactionRule` (in `extension.neon`) reports every `Http::` or `Mail::` facade call written inside a closure or arrow function passed to `DB::transaction()`, nested closures included, except inside `DB::afterCommit()`. The message ends with `See laravel-pitfalls: transactions`. A call after the transaction is not reported.

What the rule cannot see, and review has to: a side effect inside a method that the closure calls, the `DB::beginTransaction()` ... `DB::commit()` form, pitfall 2, pitfall 3 and pitfall 4.
