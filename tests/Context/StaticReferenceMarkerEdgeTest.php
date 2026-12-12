<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Blade;
use Michtio\LaravelClaudeSkills\Tests\Support\PlainTestbenchCase;

/**
 * Edge cases of the static-reference marker helper beyond the S13 gate: a bare directive, a null
 * component and a non-string variant print safely instead of throwing (R125, review of S13).
 */
uses(PlainTestbenchCase::class);

/**
 * Loads the reference's one PHP block once per process and registers its provider.
 */
function static_reference_edge_boot(): void
{
    $provider = 'App\\Providers\\PrototypeMarkerServiceProvider';

    if (! class_exists($provider, false)) {
        $path = __DIR__.'/../../resources/boost/skills/laravel-gated-build/references/building-from-a-static-reference.md';
        preg_match_all('/^```php[ \t]*\n(.*?)^```[ \t]*$/ms', (string) file_get_contents($path), $matches);
        expect($matches[1])->toHaveCount(1);

        $file = sys_get_temp_dir().'/static-reference-edge-'.bin2hex(random_bytes(6)).'.php';
        file_put_contents($file, $matches[1][0]);

        try {
            require $file;
        } finally {
            unlink($file);
        }
    }

    app()->register($provider);
    app()['env'] = 'local';
}

it('prints nothing for a bare directive', function () {
    static_reference_edge_boot();

    expect(Blade::render('<div @marker>x</div>'))->toBe('<div >x</div>');
})->group('R125');

it('prints nothing for a null component', function () {
    static_reference_edge_boot();

    $html = Blade::render('<div @marker($component, $variant)>x</div>', ['component' => null, 'variant' => 'compact']);

    expect($html)->not->toContain('data-component')
        ->and($html)->not->toContain('data-variant');
})->group('R125');

it('prints a non-string variant as text', function () {
    static_reference_edge_boot();

    expect(Blade::render("<div @marker('order-card', 2)>x</div>"))->toContain('data-variant="2"');
})->group('R125');
