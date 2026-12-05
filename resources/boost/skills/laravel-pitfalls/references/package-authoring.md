# Writing a package: dependencies, providers, framework internals and pruning

Gap: not covered by Boost

Boost's skills are written for applications. A package runs inside apps it has never seen, so mistakes that an app gets away with (a missing dependency, a schedule entry nobody adds, a reach into a framework internal) only show up in someone else's project. Each item here is a decision a package builder had to make alone.

## Pitfall 1: the package rules an app never needs

- Declare every `illuminate/*` component the package touches in `require` (`illuminate/database` for Eloquent, `illuminate/support` for facades and the container), with the Laravel majors it supports; never lean on a component arriving through the app. For a Foundation package (below) `laravel/framework` provides those components, and listing them as well is allowed, since the framework replaces them.
- A package that uses `Illuminate\Foundation` (the `Dispatchable` trait on events, helpers such as `config()`, `__()` and `storage_path()`, the HTTP kernel's middleware priority) requires `laravel/framework`: Foundation has no split package, so no set of split components provides it. Require only split components (`illuminate/*`) for a Foundation-free package, or keep the package off Foundation helpers and traits.
- A library does not commit `composer.lock`: the consuming app resolves the versions, and a committed lock only hides what the package's own CI should test against.
- In the service provider, register binds and merges config, boot reads config and wires routes, views, commands and schedules: never resolve another service or read config in `register`, where providers that load later have not bound theirs yet.
- Validate the package config at boot and fail with a message that names the key, so a wrong value stops the app at start instead of failing later in a request.
- Make the package's service providers final: an app configures the package through config and events, never by extending the provider.
- Publishable files carry publish tags (`$this->publishes([...], 'yourpackage-config')`), so an app publishes the config without the migrations.
- Code against contracts and the container, never against the app's own classes or `App\` names.

## Pitfall 2: tagged services that can fail to resolve

`Container::tagged()` stops at the first abstract that throws: its generator resolves each tagged abstract in turn, so one sink whose dependency is missing aborts the loop with its exception, and a caller that catches around the loop loses every later sink without a trace. Laravel 13 also has no public list of a tag's abstracts: the map is a protected property, and the contract only has `tagged()`.

- Instead: a registry the provider fills through an explicit `register()` method (`$registry->register(SlackSink::class)`), which can resolve each entry on its own and report the one that fails.
- Or wrap each tagged resolution in a lazy closure at tag time, so resolving one entry never runs the others.

## Pitfall 3: a reach into a framework internal

When there is no public API and the package must read a protected property, guard it the honest way:

- Read it by reflection after a `ReflectionClass::hasProperty()` check, with a fallback to the public API when the property is gone, and a canary test that fails when the framework changes the internal.
- Never `?? []` on the property: that is the silent fallback that hides a rename in a minor release, and `property_exists` there trips PHPStan's narrowing rules.
- On an unexpected shape (the property exists but holds something else), fall back to the public API as on a missing property, or return null, and log once: a filter that returns an empty list on a changed shape drops every entry with no fallback and no log.

```php
private function tagMap(Container $container): ?array
{
    $class = new ReflectionClass($container);

    if (! $class->hasProperty('tags')) {
        return null; // gone: use the public API
    }

    $map = $class->getProperty('tags')->getValue($container);

    if (! is_array($map) || ! array_is_list($map[self::TAG] ?? [])) {
        if (! self::$shapeWarned) {
            self::$shapeWarned = true; // log once per process
            Log::warning('Container tag map has an unexpected shape; using tagged().');
        }

        return null;
    }

    return $map;
}
```

## Pitfall 4: a Testbench script that throws exits 0

A PHP script that boots Testbench's `Application::create()` and then throws can still exit with status 0 (observed with Testbench 11 on Laravel 13: the exception was rendered for the console and the process exited 0). A parent test that checks only the exit code sees a pass.

- Wrap the script's work in `try { ... } catch (Throwable $e) { fwrite(STDERR, $e->getMessage()); exit(1); }`.
- The parent requires a result marker (a `RESULT:` line the script prints last), never only the exit code.
- testbench.yaml's `env:` does not reach the framework's default config in a package with its own `config/` directory (testbench-core 11): `vendor/bin/testbench` first boots a throwaway app that caches the framework's config files, `app.php` included, before the yaml `env` exists, and the real app takes every framework file missing from the package's `config/` from that cache. So `env('APP_DEBUG')` is true while `config('app.debug')` stays false, and Boost registers no commands. Set the variable in the process instead (`env APP_DEBUG=true php vendor/bin/testbench ...`), or turn on workbench config discovery with a `workbench/config/app.php`.
- A dependency that validates its config at boot outside `testing` breaks every Testbench command in a consumer package (`boost:install`, even `composer dump-autoload` through `package:purge-skeleton`): set the keys the dependency's own config reads under `env:` in `testbench.yaml` (applied before the dependency's provider boots, so its own config sees them); framework keys such as `APP_DEBUG` need the process env instead (above).

## Pitfall 5: a package model nobody prunes

`model:prune` without `--model` only discovers the app's own models in `app/Models`, never a package's Prunable model, so expired rows stay forever unless every consumer remembers the flag.

- The package schedules `model:prune --model=...` for its own Prunable models itself (from its provider, with `callAfterResolving(Schedule::class, ...)`), or documents the schedule entry as a required install step.
- A gate that calls `model:prune --model=...` directly passes either way: it does not prove a real app prunes the model.

## Pitfall 6: a singleton that keeps what a test or an app swaps

- A route keeps its controller instance once resolved, so an action injected through the controller's constructor keeps the dispatcher (or any collaborator) of the first request: `Event::fake()` or a swap (`app()->instance(Geo::class, $fake)`) made mid-test, after a first request, never reaches it, and the event goes to the real dispatcher. Inject actions into the controller methods, never the constructor: each call then resolves them with the container's current bindings, so a fake or swap reaches them, and under Octane they come from the request's own app.
- A package singleton never captures a swappable collaborator (the event dispatcher, the mailer, a contract consumers rebind) in its constructor: it keeps the instance it was built with, so `Event::fake()` or `app()->instance(Geo::class, $fake)` after the service was first resolved never reaches it, and the event is dispatched but not recorded. Resolve such collaborators from the container per call (`$this->app->make(Dispatcher::class)` inside the method), or make the service non-shared.
- Never alias a public class name you document as swappable: `Container::instance()` and `bind()` on an alias silently remove the alias (both drop it before binding), so `app()->instance(Auditor::class, $fake)` detaches the fake from everything that resolves the other name. To keep an old name and an interface in step, keep the class as its own singleton and bind the interface per resolution to it: `$this->app->bind(Audit::class, fn ($app) => $app->make(Auditor::class))`.
- Larastan types `$this->app->make(Contract::class)` as the concrete class bound in the app it analyses with, so the provider must be registered there (in a package, the Testbench app Larastan boots); an `instanceof` guard for that concrete class on a binding an app may swap then reads `instanceof.alwaysTrue`. Widen the assignment with `/** @var Contract $resolved */` and keep the guard: a swapped binding makes it false at run time.

## Pitfall 7: config handed to another package, and components that render views

- Writing into another package's config in `register()` clobbers its nested arrays whenever your provider registers first: `mergeConfigFrom` is a shallow `array_merge`, so the other package's `tokens` array becomes the one key you set. Forward in `$app->booting()` (every provider has registered), or at once when the app has already booted.
- Validate and forward in the same `booting(` callback: validating in `packageRegistered()` reads the value before a later provider's `register()` changes it, so the check is skipped for what you forward.
- Test the hand-off with the provider order reversed and with non-default values of the sibling keys: the other package refills missing nested keys with its defaults at boot, so default values hide the loss.
- A class component that forwards its attributes takes only its own props in the constructor: a constructor parameter the container injects (a service, a `Factory`) still claims an attribute of that name. Resolve services inside `render()`.
- In a class component `$this->attributes` is still null inside `render()` (the compiled tag resolves the view before `withAttributes()`); reach extra attributes through the closure `render()` returns (`$data['attributes']`), and send rendered HTML through a view, since a closure returning a string is compiled as Blade.
- A view name from a registry is not a `view-string` for Larastan: guard it with `Factory::exists()` (with `@phpstan-assert-if-true view-string`), which also gives a clear error for a missing view.
- Package routes loaded on an already-booted app (a provider registered after boot, a test that registers the package again) keep unresolved names: `route()` names resolve only after `refreshNameLookups()`, which the app runs in its booted callback. After loading routes in `boot()`, call `refreshNameLookups()` and `refreshActionLookups()` on the route collection when the app has booted, and skip loading when `routesAreCached()`.
- With `laravel: ./` in testbench.yaml, `vendor/bin/testbench` uses the package root as `base_path()`, so `vendor:publish` or an install command run through the CLI publishes config onto, or deletes, the package's own `config/` files; Pest boots the vendor skeleton, so test publishing in Pest, never through the CLI.

## Pitfall 8: a cache that outlives its request

- A per-request cache (a schema check, a resolved setting) kept in a property of a controller, or of an action injected into its constructor, outlives the request: the route keeps its controller instance once resolved, so a second request in the same app (a test that fixes the data and calls again) reuses the first answer. Octane flushes the route's controller after each request (laravel/octane 2.x), so tests show it first; a scoped binding resolved per call is flushed by Octane and by the queue worker, but survives across requests in one test. Keep the value on the request (`$request->attributes`), never in such a property.

## Pitfall 9: a route parameter name a dependency binds

- A dependency's provider can bind a route parameter name for every route of the app (laravel/passkeys 0.3 calls `Route::bind('passkey', ...)` in its provider's `boot()`, even with its routes switched off), so your route `passkeys/{passkey}` gets the dependency's model of any user and answers 404 for an unknown id. Before naming a route parameter, grep the installed packages' providers for `Route::bind(` and `Route::model(` on that name, and never reuse a bound name when the id must be scoped to the user or answered the same for any value; pick another name (`{id}`).

## Pitfall 10: listener-fed state under Octane

- Under Octane a scoped service fed by a class-string listener splits: the worker clones the app for each request and `CurrentApplication::set()` rebinds only the `app` and `Container` instances, the container's static instance and the facades to the clone, while the event dispatcher, which no Octane request listener gives the clone, still resolves class-string listeners from the base app; the action resolves the scoped service from the clone, so the first request in a worker never reads the report its listener wrote. State a listener writes and an action reads is one instance bound at boot (`$this->app->instance()` in the provider) and listened to as that object (`Event::listen(Consumed::class, [$capture, 'handle'])`), never a scoped or lazily resolved service. Test it without installing Octane: clone the app, rebind the clone as the current application as `CurrentApplication::set()` does (`instance('app', ...)`, `Container::setInstance()`, `Facade::clearResolvedInstances()`, `Facade::setFacadeApplication()`), send the first request through it, and assert the action reads the report.

## Pitfall 11: a member-only package route and the app's login route

- A package's member-only route cannot take `auth:<guard>` for a guard the app configures without reading that guard at route registration, before the app's config may set it, and a package never calls `route('login')`: the app's `login` route may not exist (a package with its views off), and the framework's default guest redirect is that route. Throw `AuthenticationException` from the action (or a helper it calls) with its guards, read at request time, and a `redirectTo` of the package's own sign-in route only when that route exists (`Route::has()`): a JSON request gets a 401, a browser a redirect that keeps `url.intended`. Without that route the exception falls back to the app's `redirectGuestsTo()`, whose default is `route('login')` and needs an app `login` route: with neither, a browser request throws `RouteNotFoundException` (a 500), so the package answers the 401 itself in that case (`abort(401)` instead of the throw), or its test covers the missing-route case.

## Pitfall 12: package CSS in a cascade layer against the app's CSS

A package that ships its styles in a cascade layer (`@layer mypackage { ... }`) is easy to restyle only against one kind of app CSS. Unlayered styles beat layered ones, so the package's layered styles lose to unlayered app CSS whatever the specificity. Layers rank by the order they are first declared, the last declared winning, so a package layer printed later than an app's layered CSS (Tailwind v4 puts everything in `theme`, `base`, `components` and `utilities` layers) beats the app's utilities, even `p-4` against the package's padding.

- The fix is the app's: it declares the layer order first, one `@layer theme, base, mypackage, components, utilities;` statement before any layered CSS (above `@import "tailwindcss"`), so the package layer ranks below the app's components and utilities wherever its stylesheet is printed, and still above Tailwind's `base` layer (Preflight), whose resets would otherwise undo the package's own button, list and heading styles.
- The package docs claim says which of the two the package means: "app CSS beats these styles" holds as written for unlayered app CSS only; for a layered app (Tailwind v4) the docs give the `@layer` order statement, and the README never claims "any app rule wins" without it.
- Test it in a browser run (a computed style), never in jsdom: a page with the package stylesheet printed after a layered app rule, once without the order statement (the package wins) and once with it (the app wins), plus one package style no app rule touches that still applies over Preflight.

## How to test it

- Dependencies: a CI job that installs the package with `--prefer-lowest` against each supported Laravel major.
- Pin the framework in a CI matrix with `composer update --prefer-stable --with "laravel/framework:13.*"` (or `--prefer-lowest`), never `composer require --dev "laravel/framework:13.*" --no-update`: once `laravel/framework` is in `require`, `require --dev` moves it to require-dev, while `--with` applies the constraint for that run without editing composer.json.
- Swaps: resolve the service once, then call `Event::fake()` or rebind a contract with `app()->instance()`, run the service and assert the fake saw the call; swap each documented name in turn and assert the package uses the swap.
- Tagged services: register one sink that throws, and assert the others still receive the event.
- Reach-ins: a canary test that subclasses the framework class and asserts the property and its shape; a second test that removes it and asserts the public API path runs.
- Pruning: boot the package in Testbench, resolve the `Schedule`, and assert an event for `model:prune` with `--model` naming the package's model.

## Check

Review only.
