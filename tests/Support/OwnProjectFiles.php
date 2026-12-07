<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use Illuminate\Support\Facades\Artisan;

/**
 * The project's own versions of the four files the setup writes into an existing project:
 * a `.gitleaks.toml` with two extra rules, a commit hook that rejects a message that is not
 * a Conventional Commit, a `composer.json` whose `scripts.test` carries five extra steps, and a
 * PHPUnit file that pins a test database of its own.
 *
 * Shared by the gate tests of the merge rules (R9, R86): a helper class, never a function in one
 * test file, so a single-file run loads it. Every method only builds text or writes it into a
 * temporary copy of the `app` fixture; nothing here calls the setup.
 */
final class OwnProjectFiles
{
    /**
     * The development database the project's `.env` names.
     */
    public const DEV_DATABASE = 'storefront';

    /**
     * The test database the project's own PHPUnit file pins (never the setup's `<slug>_test`).
     */
    public const OWN_TEST_DATABASE = 'app_test';

    /**
     * The test database the setup pins by itself for this project: its composer slug plus `_test`.
     */
    public const SETUP_TEST_DATABASE = 'storefront_test';

    /**
     * The ids of the two extra rules of the project's `.gitleaks.toml`.
     */
    public const EXTRA_RULE_IDS = ['storefront-internal-token', 'storefront-tax-id'];

    /**
     * The five extra steps of the project's `scripts.test`.
     */
    public const EXTRA_STEPS = ['composer validate --strict', 'npm run lint', 'npm run typecheck', 'npm run test', 'composer audit'];

    /**
     * The steps the setup wants in `scripts.test` for this project (pint and pest required), in order.
     */
    public const SETUP_STEPS = ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check'];

    /**
     * The project's `scripts.test`: the setup's first three steps in order with the five extras between
     * them, and no gitleaks step.
     *
     * @return list<string>
     */
    public static function stepsMissingOne(): array
    {
        return [
            '@php artisan config:clear --ansi',
            'composer validate --strict',
            'pint --test',
            'npm run lint',
            'pest',
            'npm run typecheck',
            'npm run test',
            'composer audit',
        ];
    }

    /**
     * The project's `scripts.test` with every one of the setup's steps in order and the five extras between them.
     *
     * @return list<string>
     */
    public static function stepsComplete(): array
    {
        return [
            '@php artisan config:clear --ansi',
            'composer validate --strict',
            'pint --test',
            'npm run lint',
            'pest',
            'npm run typecheck',
            'npm run test',
            'composer audit',
            'bash .githooks/gitleaks-check',
        ];
    }

    /**
     * The project's `composer.json`: the `app` fixture's requirements plus pint and pest, a name whose slug is
     * `storefront`, and the given `scripts.test`.
     *
     * @param list<string> $steps
     */
    public static function composerJson(array $steps): string
    {
        $lines = [
            '{',
            '    "name": "example/storefront",',
            '    "type": "project",',
            '    "require": {',
            '        "php": "^8.3",',
            '        "laravel/framework": "^13.0",',
            '        "laravel/boost": "^2.5"',
            '    },',
            '    "require-dev": {',
            '        "laravel/pint": "^1.0",',
            '        "pestphp/pest": "^4.0"',
            '    },',
            '    "scripts": {',
            '        "test": [',
        ];

        foreach ($steps as $index => $step) {
            $lines[] = '            "'.$step.'"'.($index === count($steps) - 1 ? '' : ',');
        }

        array_push($lines, '        ]', '    }', '}');

        return implode("\n", $lines)."\n";
    }

    /**
     * The project's `.gitleaks.toml`: gitleaks' defaults, two rules of its own and an allowlist.
     */
    public static function gitleaksToml(): string
    {
        return <<<'TOML'
# The storefront's own secret rules.
title = "storefront"

[extend]
useDefault = true

[[rules]]
id = "storefront-internal-token"
description = "Internal API token"
regex = '''sf_live_[a-z0-9]{32}'''
keywords = ["sf_live_"]

[[rules]]
id = "storefront-tax-id"
description = "Customer tax identifier"
regex = '''TAX-[0-9]{9}'''
keywords = ["tax-"]

[[allowlists]]
description = "Fixtures"
paths = [
    '''(^|/)tests/Fixtures/''',
]

TOML;
    }

    /**
     * The project's own commit hook: it rejects a first line that is not a Conventional Commit.
     */
    public static function strictHook(): string
    {
        return <<<'SH'
#!/bin/sh
# The storefront's commit hook: Conventional Commits only.
first=$(grep -v '^#' "$1" | head -n 1)

if printf '%s\n' "$first" | grep -Eq '^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9_-]+\))?!?: .+'; then
    exit 0
fi

echo "commit-msg: the first line must be a Conventional Commit: $first" >&2
exit 1

SH;
    }

    /**
     * A commit hook that accepts every message, `fixed stuff` included.
     */
    public static function permissiveHook(): string
    {
        return "#!/bin/sh\n# Local hook: nothing is rejected.\nexit 0\n";
    }

    /**
     * A PHPUnit file whose forced pins are the setup's own, except the test database, which is the given name
     * (the `<env>` and its `<server>` twin).
     */
    public static function phpunit(string $database): string
    {
        return <<<XML
<?xml version="1.0" encoding="UTF-8"?>
<phpunit xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:noNamespaceSchemaLocation="vendor/phpunit/phpunit/phpunit.xsd"
         bootstrap="vendor/autoload.php"
         colors="true"
>
    <testsuites>
        <testsuite name="Unit">
            <directory>tests/Unit</directory>
        </testsuite>
        <testsuite name="Feature">
            <directory>tests/Feature</directory>
        </testsuite>
    </testsuites>
    <source>
        <include>
            <directory>app</directory>
        </include>
    </source>
    <php>
        <env name="APP_ENV" value="testing" force="true"/>
        <env name="CACHE_STORE" value="array" force="true"/>
        <env name="QUEUE_CONNECTION" value="sync" force="true"/>
        <env name="MAIL_MAILER" value="array" force="true"/>
        <env name="SESSION_DRIVER" value="array" force="true"/>
        <env name="DB_URL" value="" force="true"/>
        <env name="BCRYPT_ROUNDS" value="4" force="true"/>
        <env name="DB_CONNECTION" value="mysql" force="true"/>
        <env name="DB_DATABASE" value="{$database}" force="true"/>
        <env name="APP_NAME" value="Storefront"/>
        <server name="DB_URL" value=""/>
        <server name="DB_CONNECTION" value="mysql"/>
        <server name="DB_DATABASE" value="{$database}"/>
        <server name="MAIL_MAILER" value="array"/>
        <server name="QUEUE_CONNECTION" value="sync"/>
    </php>
</phpunit>

XML;
    }

    /**
     * Run `claude-skills:setup --path=<dir>` with the given extra options, written as on a command line
     * (`--yes`, `--replace=<path>`), so a repeatable option and a single one are both read as they would be there.
     * Returns the exit code and the whole output.
     *
     * @param list<string> $options
     * @return array{int, string}
     */
    public static function run(string $dir, array $options = []): array
    {
        $line = 'claude-skills:setup --path='.escapeshellarg($dir);

        foreach ($options as $option) {
            $line .= ' '.escapeshellarg($option);
        }

        $code = Artisan::call($line);

        return [$code, Artisan::output()];
    }

    /**
     * Write a file into the project, creating its directories.
     */
    public static function put(string $dir, string $relative, string $content, bool $executable = false): void
    {
        if (! is_dir(dirname($dir.'/'.$relative))) {
            mkdir(dirname($dir.'/'.$relative), 0777, true);
        }

        file_put_contents($dir.'/'.$relative, $content);

        if ($executable) {
            chmod($dir.'/'.$relative, 0755);
        }
    }

    /**
     * Write the project's four own files and its `.env` (a MySQL development database named `storefront`).
     *
     * @param list<string> $steps The project's `scripts.test`.
     * @param string $hook The project's commit hook.
     * @param string $database The test database the project's PHPUnit file pins.
     */
    public static function install(string $dir, array $steps, string $hook, string $database): void
    {
        self::put($dir, 'composer.json', self::composerJson($steps));
        self::put($dir, '.gitleaks.toml', self::gitleaksToml());
        self::put($dir, '.githooks/commit-msg', $hook, executable: true);
        self::put($dir, 'phpunit.xml', self::phpunit($database));
        self::put($dir, '.env', "APP_NAME=Storefront\nDB_CONNECTION=mysql\nDB_DATABASE=".self::DEV_DATABASE."\n");
    }

    /**
     * Whether the project's own hook, run on a message file holding the given first line, exits 0.
     */
    public static function hookAccepts(string $dir, string $hook, string $message): bool
    {
        $file = $dir.'/COMMIT_EDITMSG_TEST';
        file_put_contents($file, $message."\n");
        exec('sh '.escapeshellarg($dir.'/'.$hook).' '.escapeshellarg($file).' 2>&1', $output, $code);
        unlink($file);

        return $code === 0;
    }

    /**
     * The value of every `<env>` and `<server>` element of a PHPUnit file named $name, as "env:VALUE" and "server:VALUE".
     *
     * @return list<string>
     */
    public static function pinned(string $phpunit, string $name): array
    {
        $document = simplexml_load_string($phpunit);
        $found = [];

        foreach (['env', 'server'] as $tag) {
            foreach ($document->php->{$tag} ?? [] as $element) {
                if ((string) $element['name'] === $name) {
                    $found[] = $tag.':'.(string) $element['value'];
                }
            }
        }

        return $found;
    }

    /**
     * The lines of a file, with a trailing comma dropped (adding a JSON array item adds a comma to the line above it).
     *
     * @return list<string>
     */
    public static function linesWithoutTrailingComma(string $content): array
    {
        return array_map(static fn (string $line): string => rtrim($line, ','), preg_split('/\R/', $content) ?: []);
    }

    /**
     * Whether $needles occur in $haystack as a subsequence, in that order (other items anywhere between).
     *
     * @param list<string> $needles
     * @param list<string> $haystack
     */
    public static function inOrder(array $needles, array $haystack): bool
    {
        $position = 0;

        foreach ($haystack as $item) {
            if ($position < count($needles) && $item === $needles[$position]) {
                $position++;
            }
        }

        return $position === count($needles);
    }

    /**
     * The output lines that are not part of a diff: a diff runs from its `--- a/` header line to the next empty line.
     *
     * @return list<string>
     */
    public static function reportLines(string $output): array
    {
        $lines = [];
        $inDiff = false;

        foreach (preg_split('/\R/', $output) ?: [] as $line) {
            if (str_starts_with($line, '--- a/')) {
                $inDiff = true;

                continue;
            }

            if ($inDiff && trim($line) === '') {
                $inDiff = false;
            }

            if (! $inDiff) {
                $lines[] = $line;
            }
        }

        return $lines;
    }
}
