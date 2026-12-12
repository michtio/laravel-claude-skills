<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Blade;
use Michtio\LaravelClaudeSkills\Tests\Support\PlainTestbenchCase;

/**
 * The copy-in marker helper of the static-reference guide (R125, AC230): the one PHP block of
 * resources/boost/skills/laravel-gated-build/references/building-from-a-static-reference.md, copied
 * verbatim into a temp file and loaded into a plain Testbench app, renders the `data-component` and
 * `data-variant` markers outside production and nothing in production.
 *
 * Contract: tests/S13/CONTRACT.md. The block defines App\Providers\PrototypeMarkerServiceProvider, which
 * registers the Blade directive `@marker(<component>, <variant>)` (variant optional); values are escaped as
 * e() escapes them; production is app()->environment('production') alone, read when the view renders.
 */
uses(PlainTestbenchCase::class);

const STATIC_REFERENCE_PATH = __DIR__.'/../../resources/boost/skills/laravel-gated-build/references/building-from-a-static-reference.md';

const STATIC_REFERENCE_PROVIDER = 'App\\Providers\\PrototypeMarkerServiceProvider';

/**
 * The PHP blocks of the reference, verbatim.
 *
 * @return list<string>
 */
function static_reference_php_blocks(): array
{
    expect(is_file(STATIC_REFERENCE_PATH))->toBeTrue('building-from-a-static-reference.md is missing');

    preg_match_all('/^```php[ \t]*\n(.*?)^```[ \t]*$/ms', (string) file_get_contents(STATIC_REFERENCE_PATH), $matches);

    return $matches[1];
}

/**
 * Copies the reference's block into a temp file, loads it once per process and registers the provider.
 */
function static_reference_boot_helper(): void
{
    $blocks = static_reference_php_blocks();
    expect($blocks)->toHaveCount(1);

    if (! class_exists(STATIC_REFERENCE_PROVIDER, false)) {
        $file = sys_get_temp_dir().'/static-reference-helper-'.bin2hex(random_bytes(6)).'.php';
        file_put_contents($file, $blocks[0]);

        try {
            require $file;
        } finally {
            unlink($file);
        }
    }

    expect(class_exists(STATIC_REFERENCE_PROVIDER, false))->toBeTrue();

    app()->register(STATIC_REFERENCE_PROVIDER);
}

it('carries the helper as exactly one PHP block in the reference', function () {
    expect(static_reference_php_blocks())->toHaveCount(1);
})->group('R125', 'AC230');

it('renders both markers outside production', function (string $environment) {
    static_reference_boot_helper();
    app()['env'] = $environment;

    $html = Blade::render('<div @marker($component, $variant)>x</div>', ['component' => 'order-card', 'variant' => 'compact']);

    expect($html)->toContain('data-component="order-card"')
        ->and($html)->toContain('data-variant="compact"');
})->with(['local', 'testing', 'staging'])->group('R125', 'AC230');

it('renders neither marker in production', function () {
    static_reference_boot_helper();
    app()['env'] = 'production';

    $html = Blade::render('<div @marker($component, $variant)>x</div>', ['component' => 'order-card', 'variant' => 'compact']);

    expect($html)->not->toContain('data-component')
        ->and($html)->not->toContain('data-variant');
})->group('R125', 'AC230');

it('takes literal arguments in the directive', function () {
    static_reference_boot_helper();
    app()['env'] = 'local';

    $html = Blade::render("<div @marker('order-card', 'compact')>x</div>");

    expect($html)->toContain('data-component="order-card"')
        ->and($html)->toContain('data-variant="compact"');
})->group('R125', 'AC230');

it('prints no variant attribute when no variant is given', function () {
    static_reference_boot_helper();
    app()['env'] = 'local';

    $html = Blade::render("<div @marker('order-card')>x</div>");

    expect($html)->toContain('data-component="order-card"')
        ->and($html)->not->toContain('data-variant');
})->group('R125', 'AC230');

it('escapes the values so they cannot break out of the attribute', function () {
    static_reference_boot_helper();
    app()['env'] = 'local';

    $html = Blade::render('<div @marker($component, $variant)>x</div>', ['component' => 'a"b<c>', 'variant' => 'd"e']);

    expect($html)->toContain('data-component="a&quot;b&lt;c&gt;"')
        ->and($html)->toContain('data-variant="d&quot;e"');
})->group('R125', 'AC230');

it('reads the environment when the view renders, not when it compiles', function () {
    static_reference_boot_helper();
    $template = '<div @marker($component, $variant)>render-time</div>';
    $data = ['component' => 'order-card', 'variant' => 'compact'];

    app()['env'] = 'local';
    $outside = Blade::render($template, $data);

    app()['env'] = 'production';
    $inside = Blade::render($template, $data);

    expect($outside)->toContain('data-component="order-card"')
        ->and($inside)->not->toContain('data-component')
        ->and($inside)->not->toContain('data-variant');
})->group('R125', 'AC230');
