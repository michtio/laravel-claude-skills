# Edge validation: input the framework accepts and should not

Gap: covered partly by Boost (laravel-best-practices, rules/config.blade.php: "Read environment variables in configuration files"; enforced by Larastan's noEnvCallsOutsideOfConfig)

Boost covers the rule that `env()` belongs in config files. It does not cover what happens to the value on the way in: a cast that turns a missing variable into zero, a boolean that passes an integer check, a regex that accepts a trailing newline, an id string the database casts, a LIKE pattern that treats the user's `%` as a wildcard, or a reference id that passes validation for a row the user may not touch. Each of these is input that Laravel and the database accept without complaint. This reference adds a check for the LIKE pattern, points to Larastan for `env()`, and gives review guidance for the rest.

## Pitfall 1: env() outside config

Once `php artisan config:cache` has run, Laravel stops loading `.env`, and `env()` returns null (or its default) anywhere outside the config files. The code works locally and in tests, then reads null in production. The rule is Boost's, and Larastan enforces it: `noEnvCallsOutsideOfConfig` is on by default, so this package ships no rule for it.

### Fix

Read the variable in a config file and use `config()` everywhere else:

```php
// config/services.php
'payments' => ['key' => env('PAYMENTS_KEY')],

// application code
$key = config('services.payments.key');
```

- Third-party service settings (keys, endpoints, timeouts) go in `config/services.php` and are read through `config()` everywhere outside config files, never `env()`: one place lists every external service the app talks to.

## Pitfall 2: a cast on env() (review only)

```php
'timeout' => (int) env('PAYMENTS_TIMEOUT'),    // unset: 0, "30s": 30, "abc": 0
'rate'    => (float) env('FX_MARGIN'),         // unset: 0.0
'verify'  => (bool) env('PAYMENTS_VERIFY_TLS'), // unset: false, TLS verification off
```

`env()` returns strings (it maps only `true`, `false`, `null` and `empty`), so people cast. The cast accepts anything: a missing or mistyped variable becomes `0`, `0.0` or `false`, and the application starts with a zero timeout or with verification turned off instead of failing at boot.

No static rule covers this: casts on `env()` are everywhere in stock Laravel configuration, where they are harmless, so a rule would flag correct code. Check it in review, and look at what a wrong value does: a timeout, a rate, or a security flag falling back to `0` or `false` silently.

### Fix

Give `env()` a default, convert strictly so a malformed value becomes null instead of zero, and read it through a typed accessor (`config()->integer()`, `config()->float()`, `config()->boolean()`). The accessor throws when the value is not of that type:

```php
// config/services.php
'payments' => [
    'timeout' => filter_var(env('PAYMENTS_TIMEOUT', 30), FILTER_VALIDATE_INT, FILTER_NULL_ON_FAILURE),
    'verify_tls' => env('PAYMENTS_VERIFY_TLS', true),
],

// application code: throws on null or a string instead of running with 0
$timeout = config()->integer('services.payments.timeout');
$verify = config()->boolean('services.payments.verify_tls');
```

For a variable that has no safe default, `Env::getOrFail('PAYMENTS_KEY')` in the config file throws when it is unset.

## Also: a boolean that passes an integer check

`env()` maps the string `true` to the boolean `true`, and `filter_var(true, FILTER_VALIDATE_INT)` returns 1, so `PAYMENTS_RETRIES=true` slips through an integer check as 1. Check `is_int($value)` or an `is_numeric` string first, then convert:

```php
$retries = env('PAYMENTS_RETRIES', 3);
$retries = is_int($retries) || (is_string($retries) && is_numeric($retries))
    ? filter_var($retries, FILTER_VALIDATE_INT, FILTER_NULL_ON_FAILURE)
    : null;
```

## Also: a validator regex that accepts a trailing newline

PCRE's `$` matches before a trailing newline, so `/^\d+$/` accepts `"8\n"`. In a validator regex use `\z` for the end of the string, or the `D` modifier (`/^\d+$/D`): a trailing newline then fails the match.

## Also: a raw string id against an integer key

`Model::query()->whereKey($request->input('id'))` with a raw string against a bigint key: Postgres throws a QueryException (a 500), MySQL casts `1abc` to 1 and finds the wrong row, and sqlite hides both. Normalize ids before querying (a positive int via `filter_var(..., FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]])`, or `ctype_digit` on the string) and refuse anything else as not found. Test with a UUID-shaped id against an integer key, and with `1abc`.

## Also: widening a character check to a Unicode category

Widening a C0 and C1 control check to a Unicode category (`/[\p{C}\p{Zl}\p{Zp}]/u`) also refuses tab and newline, which are category Cc, so a multi-line field that must keep them now fails. Carve the allowed characters out (`/(?![\t\n])[\p{C}\p{Zl}\p{Zp}]/u`), and pin every character the old check allowed as a must-still-pass case beside the new must-refuse cases.

## Also: Laravel 13's request-forgery middleware

Laravel 13 renamed the CSRF middleware: the web group runs `Illuminate\Foundation\Http\Middleware\PreventRequestForgery`, while `ValidateCsrfToken` and `$middleware->validateCsrfTokens()` are deprecated aliases of it and of `$middleware->preventRequestForgery(except: ['webhooks/*'])` in `bootstrap/app.php`. It skips every check while `app()->runningUnitTests()` is true, so a test proves an exclusion only after setting `app()['env'] = 'local'` and posting with no token and no `Sec-Fetch-Site: same-origin` header: the excluded route passes, a sibling route gets 419.

## Pitfall 3: an unescaped LIKE pattern

```php
User::query()->where('email', 'like', '%'.$request->input('q').'%')->get();
```

Bindings prevent SQL injection, but LIKE wildcards are not escaped. A search for `%` returns every row, a search for `_` matches any single character, and a "starts with" filter on an account prefix matches other accounts too.

### Fix

Escape `\`, `%` and `_` before building the pattern:

```php
$term = addcslashes($request->string('q')->toString(), '\\%_');

User::query()->whereLike('email', '%'.$term.'%')->get();
```

MySQL, MariaDB and PostgreSQL use backslash as the default LIKE escape character. SQLite has no default escape character, so on SQLite the escaped pattern needs an `ESCAPE '\'` clause (`whereRaw("email like ? escape '\\'", [$pattern])`). It also means a test run on SQLite does not prove the escaping works on the production engine.

When the escape must be portable and an explicit `ESCAPE` clause is not an option, avoid LIKE: for a prefix match prefer streaming the candidates and matching with `str_starts_with` in PHP, or a range on the key (at least the prefix, and below the prefix with its last character incremented) on a column with a binary collation.

## Pitfall 4: a reference id that exists, but not for this user

`'client_id' => 'exists:clients,id'` passes for every client in the table, including those of other tenants. The foreign key passes too. See [authorization](authorization.md), pitfall 3: constrain the rule with `Rule::exists(...)->where(...)` or resolve the id through the scoped model. Related: an unknown id that the code silently ignores (an optional tax rate, a discount code) changes the result without any error. Refuse ids that do not resolve. Treating them as absent hides the mistake.

## How to test it

- Env casts: review only. Add a boot-time test that calls `config()->integer('services.payments.timeout')` with the variable set to `abc` and expects an exception. Restore the `(int)` cast and it returns 0 instead.
- LIKE, run on the production database engine:

```php
it('treats a percent sign as a literal', function () {
    User::factory()->create(['email' => 'ann@example.test']);
    User::factory()->create(['email' => '100%@example.test']);

    $found = app(UserSearch::class)->byEmail('%');

    expect($found->pluck('email')->all())->toBe(['100%@example.test']);
});
```

Remove `addcslashes()` and the test goes red: both users match.

## Check

- `env()` outside config: Larastan's `noEnvCallsOutsideOfConfig`, on by default. This package registers no rule for it.
- The cast on `env()` (pitfall 2): review only.
- `NoUnescapedLikeRule`, in `extension.neon`, ending `See laravel-pitfalls: edge-validation`: reports `where()` and `orWhere()` with a `like` operator, and the `whereLike()` family, when the pattern is a concatenation or an interpolated string that has a part not wrapped in `addcslashes()`, `str_replace()` or an `escapeLike()` method. A pattern passed as a bare variable is not judged, because that needs data flow.

Pitfall 4 is a review item.
