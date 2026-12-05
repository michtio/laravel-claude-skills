# Building from a static HTML reference

A slice built from an approved static HTML prototype starts from an extraction of that prototype: its screens and states, components and variants, texts per language, tokens per theme, data shapes and prototype-only notes, as structured data. This reference maps each part onto a Laravel app. The prototype is the source of truth for what the app looks like and says; the spec is the source of truth for what it does.

## The mapping

| Extraction part | Where it goes in the app |
|---|---|
| Screens and states | Each screen becomes a route with its controller or page; each state of a screen (empty, loading, error, filled, signed out) becomes a case the route renders and a test asserts. |
| Components and variants | Each component becomes one component as the project uses: a Blade component, a Livewire component, or an Inertia page or component in Vue; each variant becomes a prop or slot of that one component, never a second copy. |
| Data shapes | Each `data-record` becomes a model with its migration and factory; each `data-field` becomes a column with the type and constraints the prototype shows. |
| Sample data | The prototype's sample data becomes synthetic seed data: a seeder that builds records with the factories, with values that look like the samples but describe no real person or company; it runs for local and demo use only, never in production. |
| Texts | Every visible text, label and screen-reader text goes into the translation files, one key per text, per language, with the prototype's wording kept exactly (publish `lang/` with `php artisan lang:publish` first; Inertia pages with Vue get the keys shared as props or through a Vue i18n layer, since they cannot read `lang/` themselves). |
| Tokens | Tokens per theme (colors, type, spacing, radii, shadows, motion) become the Tailwind theme: one CSS variable per token, set per theme under its selector (`:root`, `[data-theme=dark]`), and mapped in `@theme inline { --color-surface: var(--surface); }` in `resources/css/app.css`, so the utilities follow the theme switch (a plain `@theme` bakes the values in). |
| Prototype-only content | Prototype-only notes, callouts, proposed badges and walk tooling are read as notes for the spec and are never built. |

## Order of work

1. Tokens and the Tailwind theme first, so every component reads the same values.
2. Shared components next, the ones used on the most screens first, each with all of its variants.
3. Data shapes: migrations, models, factories and the synthetic seeder.
4. Screens, one slice each, in the order the plan names them, each with its states and texts.

## Matching the prototype box for box

A fidelity check compares each built screen with its prototype address. To match components box for box, a built component carries the same `data-component` and `data-variant` markers the prototype uses, outside production only. The package is a dev dependency, absent in production, so the marker helper is a file the app owns: copy it into `app/Providers/PrototypeMarkerServiceProvider.php` and register it in `bootstrap/providers.php`. It prints nothing in production. `@marker` covers Blade and Livewire views; a Vue component binds the same attributes itself under a non-production flag: in `<script setup>`, `const markers = import.meta.env.PROD ? {} : { 'data-component': 'order-card', 'data-variant': props.variant }`, then `v-bind="markers"` on its root element (a template expression cannot read `import.meta`).

```php
<?php

declare(strict_types=1);

namespace App\Providers;

use Illuminate\Support\Facades\Blade;
use Illuminate\Support\ServiceProvider;

/**
 * Prints the prototype's component markers on a built component outside
 * production, so a fidelity check can match it with its prototype box.
 */
class PrototypeMarkerServiceProvider extends ServiceProvider
{
    /**
     * Registers the @marker(<component>, <variant>) Blade directive.
     */
    public function boot(): void
    {
        Blade::directive('marker', static fn (string $expression): string => '<?php echo \\'.self::class.'::attributes('.$expression.'); ?>');
    }

    /**
     * The marker attributes for one component, or nothing in production.
     * The environment is read when the view renders.
     */
    public static function attributes(mixed $component = null, mixed $variant = null): string
    {
        $component = (string) $component;
        $variant = (string) $variant;

        if ($component === '' || app()->environment('production')) {
            return '';
        }

        $attributes = 'data-component="'.e($component).'"';

        if ($variant !== '') {
            $attributes .= ' data-variant="'.e($variant).'"';
        }

        return $attributes;
    }
}
```

Use it inside a component's opening tag: `<article @marker('order-card', $variant) class="...">`. The variant is optional: `@marker('order-card')` prints only `data-component`. A missing or empty component name prints nothing.

## What stays out

- Prototype-only content, as above.
- Anything the prototype shows but the spec does not ask for: it becomes an open question in the spec, not code.
- The prototype's own scripts and styles: the app is built in its own stack, from the mapping, never by copying the prototype's files.
