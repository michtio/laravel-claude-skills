# Sign-in and sessions: remember me, password confirmation, lookups by address

Gap: not covered by Boost

Boost's skills say nothing about what Laravel's session guard does on a remember-me sign-in, how `password.confirm` decides, what a session key written by a package means to the framework, or how a lookup by address matches under a database collation. Each item below is a Laravel 13 behavior that a correct-looking sign-in feature trips over.

## Pitfall 1: Login fires for remember-me cookies

`SessionGuard::user()` signs a user in from the recaller cookie and fires `Login` with `viaRemember()` true. A listener that treats `Login` as a fresh sign-in (a recent-auth stamp, a new-device alert, a "welcome back" mail) runs for every cookie sign-in too: such a fresh-sign-in listener checks the guard's `viaRemember()` and returns early on a remember-me cookie, or listens to its own event fired from the login form.

- A remember-me sign-in keeps the guest session's data: `user()` calls `updateSession()`, which regenerates the session id and keeps its contents, so a value written to the guest session (a code consumed before the sign-in, a stamp) is honored for whichever member the cookie signs in. Bind such a value to its member and clear it on every `Login` event for anyone else, the remember path included.
- Test it with a second member's remember cookie on the stamped session: the stamp must be gone after that sign-in.

## Pitfall 2: password.confirm honors one global timeout

- The `password.confirm` middleware (`RequirePassword`) honors `auth.password_timeout`, 3 hours by default (10800 seconds), and reads only the session key `auth.password_confirmed_at` by time.
- So anything that writes `auth.password_confirmed_at` (a passkey or code confirmation calling `passwordConfirmed()`) silences confirmation for the global timeout, not for the caller's own shorter window. Pass the window per route (`password.confirm:,600` or `RequirePassword::using(null, 600)`), or keep your own stamp.
- A package that writes a framework session key read without the package's own binding (`auth.password_confirmed_at`, the intended URL, the locale) guards the write of that session key by who is signed in: never write it when a different member is signed in than the one who confirmed. Guard the writer, not the reader, and test it with a second member signed in.
- `password.confirm` is not guard-scoped: `RequirePassword::shouldConfirmPassword()` reads `auth.password_confirmed_at` by time only, so a stamp one guard's flow writes into a session another guard shares opens that guard's `password.confirm` too. Write the stamp only when no other guard on the session holds a different user, or document that the confirmation is session-wide, and test it with a user signed in on a second guard.
- During a `Login` event the guard may still hold the previous user (an account switch in one request), so the Login path needs its own unconditional write or clear; and with both a central and a caller-side guard, give each its own test, because the gate stays green with either one removed.

## Pitfall 3: revoking one device's remember-me

- `SessionGuard::logout()` cycles the user's single `remember_token`, which kills the remember-me cookie on every device the user has.
- `logoutCurrentDevice()` does not cycle the remember token: it clears this session and this device's recaller cookie only.
- Laravel has one `remember_token` per user, so per-device revocation needs its own binding: a companion cookie named after `getRecallerName()` plus a suffix, with the recaller's expiry, path, domain and SameSite, holding a random secret whose hash sits on the device's row.
- Refuse a revoked device in a `Login` listener: on `viaRemember()`, when the companion cookie does not match a live device, call `logoutCurrentDevice()`. The guard sets its user before it fires `Login` and returns that property afterwards, so the call leaves `user()` returning null and the request stays a guest. Keep a middleware as the second line only: an opt-in middleware leaves every route without it open (pitfall 4).
- Remember me needs `getAuthPassword()` to return a string: `SessionGuard::userFromRecaller()` returns no user when it does not (Auth/SessionGuard.php, the `is_string` check), so a passwordless member can never sign back in by the recaller cookie. For such a member write no recaller, companion cookie or `remember_expires_at`, or the device list shows a live device that can never resume.
- In every `Login` listener, not only the one that refuses devices, tell the remember path apart with `viaRemember() && getUser() === $event->user`: `userFromRecaller()` sets `viaRemember` true as soon as the token matches, before it rejects the recaller (a password hash that is not a string or does not match the cookie), so `viaRemember()` stays true for the rest of the request, always for a member with no string password, and a fresh sign-in later in that request skips any stamp or check keyed on bare `viaRemember()`.

## Pitfall 4: an opt-in middleware that records state when it finds none

A per-route middleware that enforces state and records it when missing ("signed in before the feature existed, record this device now") is bypassed by one request on a route without it. There the remember-me sign-in goes unrefused and the session stores the login id; on the next request, to a covered route, `viaRemember()` is false and the middleware records a fresh live device for a revoked one.

- Trace two requests: first an uncovered route (a Sanctum stateful API route, a `withoutMiddleware` route, a public page), then a covered one. Treat every "record when missing" branch as fail-open until a test of that sequence proves otherwise.
- Enforce at the sign-in itself (the `Login` listener above) or in global middleware, and keep the per-route middleware as a second line.
- A package middleware alias that refuses revoked sessions, pushed into no group, protects only the routes that carry it: every consumer route that reads or changes session-bound data (a device list, account settings) names the alias, and the package docs say so.
- Test each such route: call it from a revoked session and assert the refusal; the test is red without the middleware on that route.

## Pitfall 5: a lookup by address matches a different address

`User::where('email', $input)` on MySQL matches under the column's collation. Laravel's default `utf8mb4_unicode_ci`, MySQL 8's `utf8mb4_0900_ai_ci` and `utf8mb4_general_ci` are case- and accent-insensitive collations; the PAD SPACE ones also ignore trailing spaces. `bob@exämple.com` finds `bob@example.com`.

- After a lookup by address, mail the stored address (`$user->email`), never the input: Laravel's reset notification is routed to the stored address (`routeNotificationForMail()`, by default the model's `email`), and `getEmailForPasswordReset()` fills the reset link. Treat a row whose stored address differs from the normalized input as not found.
- Key throttles on the matched record's key as well as the input, or one account has unlimited throttle keys.
- Compare identifiers that must match strictly (an origin, a token key, a case-sensitive code) in PHP with `hash_equals`, or give the column a binary collation (`->collation('utf8mb4_bin')`, MySQL only): a strict `where` on a `_ci` column is not strict.

## Pitfall 6: a secret derived from APP_KEY

- Derive a per-purpose secret from APP_KEY with HMAC and a fixed label (`hash_hmac('sha256', 'magic-link|'.$payload, $key)`), a domain-separation prefix so one derived value never equals another purpose's.
- Length-prefix or JSON-encode the inputs before hashing: joining `morph:key` parts with `:` collides when a part holds the separator (`a:b` + `c` against `a` + `b:c`).
- `APP_PREVIOUS_KEYS` rotation helps decryption only: a value derived from APP_KEY ignores the previous keys, so rotating the key kills every live derived value. Say so in the docblock.
- A changed morph map changes every value derived from the morph alias: derive from something stable, or treat a morph map change as a rotation.

## Pitfall 7: laravel/passkeys (pre-1.0)

`laravel/passkeys` 0.x facts a consumer relies on, read from its source at tag v0.3.0 (repository `laravel/passkeys-server`); recheck them at each minor (see its register row):

- Its actions take a `PasskeyUser` contract: the user model implements `PasskeyUser` (the package's trait helps), or the actions do not accept it.
- `Passkeys::userModel()` drives the migration's foreign key (`foreignIdFor(Passkeys::userModel())`, default `App\Models\User`): set it before the migration runs.
- Synced passkeys (platform password managers) report a signature counter of 0 on every use, so the counter check cannot catch a replay or a cloned credential.
- Its actions store no challenge: the bundled routes keep the options in the session and pull them, but when your app calls the actions itself, single use of the options is your app's job.
- Its passkey management routes use `password.confirm` by default (`passkeys.management_middleware`), with the global timeout of pitfall 2, and its events (`PasskeyVerified`, `PasskeyRegistered`) carry the user model with `SerializesModels`, so a queued listener carries only the class and key and reloads the user in the worker (see [queued payloads](queued-payloads.md)).
- It ships no test helpers or fixtures in its dist (no `tests/` directory, nothing for tests under `src/`), and Testbench discovers no package unless the test case enables discovery (`ignorePackageDiscoveriesFrom()` returns `['*']` without `WithWorkbench`), so a consumer package's gate brings its own synthetic authenticator and, in set-up (`beforeEach`), registers `PasskeysServiceProvider` with `app()->register()`, as discovery would in an app. Its `register()` merges the package config, and `passkeys.user_handle_secret` defaults to `app.key`, so set the secret only when the test app has no `app.key` (`PasskeyAuthenticatable` reads it with `Config::string()`, which throws on null). A provider registered after boot leaves its route names unresolved until `refreshNameLookups()` runs (see [package authoring, Pitfall 7](package-authoring.md)).

## Pitfall 8: email verification on the base User model

- Laravel's base `Illuminate\Foundation\Auth\User` uses the `MustVerifyEmail` trait without implementing the contract, so every user model that extends it has `hasVerifiedEmail()` and `markEmailAsVerified()`: decide whether a model verifies email with `instanceof Illuminate\Contracts\Auth\MustVerifyEmail` (only a model that implements the contract opted in), as Laravel's own verification listener does, never the trait or a check that the methods exist, which treats every user model as verifying.
- `markEmailAsVerified()` only saves `email_verified_at` and dispatches no `Illuminate\Auth\Events\Verified` event; `EmailVerificationRequest::fulfill()` dispatches it after the call, and only when `hasVerifiedEmail()` was false before it, so code that verifies another way (a magic link, an admin action) dispatches it itself under the same check: the caller's job, `event(new Verified($user))` only for a user that was not verified yet.

## Pitfall 9: a security fact a dependency reports only on an event

- When a dependency reports a security fact only on an event it fires inside the call (an address match carried on a token-consumed event, not on the return value), read it per call with an armed listener: one capture instance bound at boot (`$this->app->instance()` in the provider) and listened to as that object (`Event::listen(Consumed::class, [$capture, 'handle'])`), never a scoped service fed by a class-string listener, which splits under Octane (see [package authoring, Pitfall 10](package-authoring.md)). Arm it per call (`$capture->watch($kind, fn () => $consume())`): each watch pushes its own frame on a stack, cleared before the call, and accepts only a report of its kind and origin, so a nested call from an app's listener cannot overwrite the outer report. Never a closure listener added per call (it cannot be removed and leaks into later calls in a long-lived worker), and never the last event seen. Give the safe answer (fail closed: not verified) when nothing or more than one report was captured: an app test's `Event::fake()` silences the event, so verification is then skipped, never granted.
- A locked re-read after the dependency's proof (the row read again inside the lock before it is marked verified) compares the proved value, the address the proof matched, with the current one, not only the flag: an address changed between the proof and the lock is refused, never verified.

## How to test it

- Remember me: a feature test that sets the recaller cookie with `withCredentials()` (JSON helpers send no cookies otherwise; see [testing](testing.md)) and asserts the listener's effect, once for a fresh sign-in and once for the cookie.
- Revocation: revoke a device, send its recaller and companion cookies to a route with and without the middleware, and assert a guest each time; then send a covered request after an uncovered one.
- Lookups by address: on MySQL, look up with an accent-changed and an upper-cased address and assert the mail goes to the stored address.

## Check

Review only.
