<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Michtio\LaravelClaudeSkills\Profile\ProfileValidator;
use Michtio\LaravelClaudeSkills\Setup\JsonFile;
use Michtio\LaravelClaudeSkills\Setup\PhpunitFile;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\SetupException;

/**
 * Pins the test environment in the PHPUnit file: forced `<env>` elements so the
 * suite never reaches the dev database, a real mailer, queue or cache, or a live
 * payment provider, whatever .env says.
 *
 * File: phpunit.xml if it exists, else phpunit.xml.dist if it exists, else a new
 * phpunit.xml (app) or phpunit.xml.dist (package).
 *
 * Owned: only the pinned `<env>` elements inside `<php>`. Each is written exactly
 * as `<env name="X" value="v" force="true"/>`, replacing an element of that name
 * in place (a stock unforced element is not a hand edit) or appended to `<php>`
 * (created when absent). The file is edited as text, so everything else in it,
 * formatting and XML comments included, stays as it is; an element that only
 * appears inside a comment does not count as present.
 *
 * Pins: APP_ENV=testing, CACHE_STORE=array, QUEUE_CONNECTION=sync,
 * MAIL_MAILER=array, SESSION_DRIVER=array, DB_URL="" (an empty URL cannot point
 * at the dev database), BCRYPT_ROUNDS=4 (left alone when the file sets it
 * unforced, as Laravel's skeleton does), DB_CONNECTION and DB_DATABASE (in-memory sqlite for a
 * package or an sqlite connection, else Project::testDatabase() on the project's connection),
 * and every live-provider flag forced false. A forced-false live flag already in
 * the file stays owned when its key leaves .env, so a removed flag is neither
 * dropped silently nor reported as a hand edit.
 *
 * The pins that reach outside the process (DB_URL, DB_CONNECTION, DB_DATABASE,
 * MAIL_MAILER, QUEUE_CONNECTION and the live flags) also get a
 * `<server name="X" value="v"/>` twin: Laravel reads $_SERVER first, and a forced
 * `<env>` cannot beat a variable the process already carries, such as one
 * `testbench package:test` passes on from a package's .env.
 *
 * The profile's `laravel.test_pins` overrides single pins (SESSION_DRIVER,
 * CACHE_STORE, QUEUE_CONNECTION, MAIL_MAILER): a value replaces the standard one,
 * still forced, with its `<server>` twin; `env` writes the pin without force and
 * without a twin, the standard value as the default, so a value the shell sets
 * (`ddev exec env NAME=value ...`) wins. A twin left from an earlier value is
 * removed. Every other pin stays forced.
 *
 * The test database is the project's own when its file pins one
 * (Project::ownTestDatabase()), with its connection: the setup keeps it (R86) and
 * only fills in the twin. A pin that names the development database is the one
 * exception: notice() reports it and the plan changes it to the setup's
 * `<slug>_test`, under `--yes` too, since tests must never run on that database.
 *
 * Hand edits: the fingerprint covers the owned elements present in the file. An
 * unrecorded file is edited by hand when an owned element is already forced (or,
 * for a `<server>` twin, set) to another value, or unforced with a value that is not a
 * stock one of Laravel's skeleton (STOCK_VALUES); a DB_DATABASE that names the
 * development database never counts as a hand edit. For a hand-edited file the plan
 * also carries the merge `--yes` writes without `--replace` (PlannedFile::$ownKept):
 * the missing pins added, every value the project forced itself (and every value of a
 * pin the profile marks `env`, and an unforced value that is not a stock value of
 * Laravel's skeleton) kept, the development database pin still changed.
 *
 * @author michtio
 */
final class PhpunitPlanner implements Planner
{
    // Constants
    // =========================================================================

    /**
     * Pins that do not depend on the project, in the order they are appended.
     */
    public const STANDARD_PINS = [
        'APP_ENV' => 'testing',
        'CACHE_STORE' => 'array',
        'QUEUE_CONNECTION' => 'sync',
        'MAIL_MAILER' => 'array',
        'SESSION_DRIVER' => 'array',
        'DB_URL' => '',
    ];

    /**
     * The bcrypt cost for tests, as Laravel's app skeleton pins it: every hash a
     * test makes stays fast. Forced unless the file already sets it unforced; a forced
     * value is owned like every pin. Proven by tests/Profile/S9d1OutputTest.php
     * ("forces BCRYPT_ROUNDS=4") and tests/Setup/SetupIsolationRound2Test.php (the
     * unforced stock line).
     */
    public const BCRYPT_ROUNDS = '4';

    /**
     * The values Laravel's own skeleton and config defaults give a pin, unforced: a
     * test run on them is not the project's choice, so the isolation pins replace
     * them. Any other unforced value is the project's own and is kept (R86).
     */
    public const STOCK_VALUES = [
        'APP_ENV' => ['testing'],
        'BCRYPT_ROUNDS' => ['4'],
        'CACHE_STORE' => ['array', 'file'],
        'DB_CONNECTION' => ['sqlite'],
        'DB_DATABASE' => [':memory:'],
        'MAIL_MAILER' => ['array', 'log'],
        'QUEUE_CONNECTION' => ['sync'],
        'SESSION_DRIVER' => ['array', 'file'],
    ];

    /**
     * Pins also written as `<server>` elements. Laravel reads $_SERVER before $_ENV,
     * and a forced `<env>` does not override a variable the process already has
     * (an exported shell variable, or what `testbench package:test` passes on from
     * the package's .env), so the pins that reach outside the process (database,
     * mail, queue, live providers) are set in $_SERVER too.
     */
    public const SERVER_TWINS = ['DB_URL', 'DB_CONNECTION', 'DB_DATABASE', 'MAIL_MAILER', 'QUEUE_CONNECTION'];

    // Public Methods
    // =========================================================================

    /**
     * Take the profile's `laravel.test_pins`.
     *
     * @param array<string, string> $testPins Pin name => value, or `env` for an unforced pin.
     * @author michtio
     */
    public function __construct(private readonly array $testPins = [])
    {
    }

    /**
     * Plan the PHPUnit file with the pins for the project.
     *
     * @throws SetupException When the existing PHPUnit file is not well-formed XML.
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        $path = $this->path($project);
        $current = PlannedFile::read($project->root, $path);
        $present = $current === null ? [] : PhpunitFile::elements($path, $current);
        $pins = $this->pins($project, $present);
        $unforced = $this->unforced();
        // Every element the pins can own, in the order of a file without overrides, so
        // the fingerprint is the same whichever pins the profile leaves unforced.
        $candidates = $this->elements($pins);
        $elements = $this->elements($pins, $unforced);
        $dropped = array_values(array_diff(array_keys($candidates), array_keys($elements)));

        $desired = $current === null
            ? $this->newFile($project, $elements)
            : $this->merge($current, $elements, $dropped);

        // Both maps in candidate order, so the fingerprint never depends on the file's element order.
        $owned = [];

        foreach (array_keys($candidates) as $key) {
            if (isset($present[$key])) {
                $owned[$key] = $present[$key];
            }
        }

        $wanted = [];
        $forcedElsewhere = false;

        foreach ($elements as $key => [$tag, , $value, $forced]) {
            $wanted[$key] = [$value, $tag === 'env' && $forced ? 'true' : null];
        }

        // A twin the setup no longer writes (its pin is `env`) counts too: one holding
        // the standard value is removed quietly, any other value was set by hand.
        foreach ($owned as $key => [$value]) {
            if (str_starts_with($key, 'server:')) {
                $own = $value !== $candidates[$key][2] && ! self::namesDevelopmentDatabase($project, $key, $value);
            } else {
                $own = $this->isOwnValue($project, $present, substr($key, 4), $pins[substr($key, 4)]);
            }

            if ($own) {
                $forcedElsewhere = true;
            }
        }

        return new PlannedFile(
            $path,
            $current,
            $desired,
            $current === null ? null : JsonFile::fingerprint($owned),
            JsonFile::fingerprint($wanted),
            unrecordedEdit: $forcedElsewhere,
            ownKept: $current === null ? null : $this->ownKept($project, $current, $present, $pins, $candidates, $dropped),
            ownKeptRequired: $this->notice($project) !== null,
        );
    }

    /**
     * The line that reports a test database pin naming the development database, or
     * null when the PHPUnit file has none (or the suite runs on in-memory sqlite).
     * Both the `<env>` element and its `<server>` twin count: Laravel reads the twin first.
     *
     * @author michtio
     */
    public function notice(Project $project): ?string
    {
        $development = $project->developmentDatabase();

        if ($development === null || $project->usesMemoryDatabase()) {
            return null;
        }

        $elements = PhpunitFile::read($project);

        foreach (['env:DB_DATABASE', 'server:DB_DATABASE'] as $key) {
            if (($elements[$key][0] ?? null) === $development) {
                return sprintf(
                    '%1$s pins DB_DATABASE to %2$s, the development database: a test run would use it, and a suite that refreshes the database would wipe it. The setup changes the pin to %3$s when it applies the plan, with --yes too.',
                    $this->path($project),
                    $development,
                    $project->testDatabase(),
                );
            }
        }

        return null;
    }

    /**
     * The PHPUnit file the setup edits, relative to the root.
     *
     * @author michtio
     */
    public function path(Project $project): string
    {
        return PhpunitFile::path($project);
    }

    /**
     * The pins for the project, name => value, in append order.
     *
     * @param array<string, array{0: string, 1: string|null}> $present Elements in the file now, "env:NAME" or "server:NAME" => [value, force].
     * @return array<string, string>
     * @author michtio
     */
    public function pins(Project $project, array $present = []): array
    {
        $pins = self::STANDARD_PINS;

        foreach ($this->testPins as $name => $value) {
            if (array_key_exists($name, $pins) && $value !== ProfileValidator::PIN_FROM_ENV) {
                $pins[$name] = $value;
            }
        }

        // A stock unforced BCRYPT_ROUNDS (Laravel's app skeleton) stays the project's.
        $bcrypt = $present['env:BCRYPT_ROUNDS'] ?? null;

        if ($bcrypt === null || ($bcrypt[1] !== null && strtolower($bcrypt[1]) === 'true')) {
            $pins['BCRYPT_ROUNDS'] = self::BCRYPT_ROUNDS;
        }

        if ($project->usesMemoryDatabase()) {
            $pins['DB_CONNECTION'] = 'sqlite';
            $pins['DB_DATABASE'] = ':memory:';
        } else {
            $pins['DB_CONNECTION'] = $project->dbConnection();
            $pins['DB_DATABASE'] = $project->testDatabase();
        }

        $flags = $project->liveFlags();

        foreach ($present as $key => [$value, $force]) {
            $name = substr($key, 4);

            if (str_starts_with($key, 'env:') && self::isLiveFlag($name) && $value === 'false' && $force !== null && strtolower($force) === 'true') {
                $flags[] = $name;
            }
        }

        $flags = array_unique($flags);
        sort($flags);

        foreach ($flags as $flag) {
            $pins[$flag] = 'false';
        }

        return $pins;
    }

    // Private Methods
    // =========================================================================

    /**
     * The pins the profile marks `env`: written without force and without a twin.
     *
     * @return list<string>
     * @author michtio
     */
    private function unforced(): array
    {
        return array_keys(array_filter($this->testPins, static fn (string $value): bool => $value === ProfileValidator::PIN_FROM_ENV));
    }

    /**
     * Whether a key is a live-provider flag.
     *
     * @author michtio
     */
    private static function isLiveFlag(string $name): bool
    {
        return preg_match('/^[A-Z][A-Z0-9_]*_LIVE(_MODE)?$/', $name) === 1;
    }

    /**
     * Whether the file holds a value of the project's own for an `<env>` pin that the
     * setup would otherwise replace: a forced value that differs from the pin, or an
     * unforced one that is not a stock value of Laravel's skeleton (STOCK_VALUES), the
     * development database excepted. A stock unforced DB_CONNECTION stays the
     * project's when its DB_DATABASE is (a sqlite file on a server-database project).
     *
     * @param array<string, array{0: string, 1: string|null}> $present
     * @author michtio
     */
    private function isOwnValue(Project $project, array $present, string $name, string $wanted): bool
    {
        [$own, $force] = $present['env:'.$name] ?? [null, null];

        if ($own === null || $own === $wanted || self::namesDevelopmentDatabase($project, 'env:'.$name, $own)) {
            return false;
        }

        if ($force !== null && strtolower($force) === 'true') {
            return true;
        }

        if (! in_array($own, self::STOCK_VALUES[$name] ?? [], true)) {
            return true;
        }

        $database = $present['env:DB_DATABASE'][0] ?? null;

        return $name === 'DB_CONNECTION'
            && $database !== null
            && ! in_array($database, self::STOCK_VALUES['DB_DATABASE'], true)
            && $database !== $project->developmentDatabase();
    }

    /**
     * Whether an element is a DB_DATABASE pin (or twin) that names the development database.
     *
     * @author michtio
     */
    private static function namesDevelopmentDatabase(Project $project, string $key, string $value): bool
    {
        return substr($key, strpos($key, ':') + 1) === 'DB_DATABASE' && $value === $project->developmentDatabase();
    }

    /**
     * The merge `--yes` writes into a hand-edited file without `--replace`: the pins
     * with every value the project forced itself kept (its `<env>` forced, its
     * `<server>` twin set, or any value of a pin the profile marks `env`), a twin the
     * setup no longer writes kept when it holds a value of the project's own, and a
     * DB_DATABASE that names the development database still changed.
     *
     * @param array<string, array{0: string, 1: string|null}> $present
     * @param array<string, string> $pins
     * @param array<string, array{0: string, 1: string, 2: string, 3: bool}> $candidates
     * @param list<string> $dropped
     * @author michtio
     */
    private function ownKept(Project $project, string $current, array $present, array $pins, array $candidates, array $dropped): string
    {
        $unforced = $this->unforced();
        $keptUnforced = [];

        foreach ($pins as $name => $value) {
            [$own, $force] = $present['env:'.$name] ?? [null, null];
            $forced = $force !== null && strtolower($force) === 'true';

            if ($own === null || $own === $value || self::namesDevelopmentDatabase($project, 'env:'.$name, $own)) {
                continue;
            }

            if ($forced || in_array($name, $unforced, true) || $this->isOwnValue($project, $present, $name, $value)) {
                $pins[$name] = $own;
            }

            // A value of the project's own that it left unforced stays unforced, with no twin.
            if (! $forced && ! in_array($name, $unforced, true) && $pins[$name] === $own) {
                $keptUnforced[] = $name;
            }
        }

        $unforced = [...$unforced, ...$keptUnforced];
        $elements = $this->elements($pins, $unforced);

        foreach ($elements as $key => $element) {
            $own = $present[$key][0] ?? null;

            if ($element[0] === 'server' && $own !== null && $own !== $element[2] && ! self::namesDevelopmentDatabase($project, $key, $own)) {
                $elements[$key][2] = $own;
            }
        }

        $dropped = array_values(array_filter(
            $dropped,
            static fn (string $key): bool => ! isset($present[$key]) || $present[$key][0] === $candidates[$key][2],
        ));

        return $this->merge($current, $elements, $dropped);
    }

    /**
     * The owned elements for the pins: an `<env>` for each (forced unless it is in
     * $unforced), and a `<server>` twin for the forced ones in SERVER_TWINS and the
     * live flags.
     *
     * @param array<string, string> $pins
     * @param list<string> $unforced Pins written without force and without a twin.
     * @return array<string, array{0: string, 1: string, 2: string, 3: bool}> "tag:NAME" => [tag, name, value, forced], in write order.
     * @author michtio
     */
    private function elements(array $pins, array $unforced = []): array
    {
        $elements = [];

        foreach ($pins as $name => $value) {
            $elements['env:'.$name] = ['env', $name, $value, ! in_array($name, $unforced, true)];
        }

        foreach ($pins as $name => $value) {
            if ((in_array($name, self::SERVER_TWINS, true) || self::isLiveFlag($name)) && ! in_array($name, $unforced, true)) {
                $elements['server:'.$name] = ['server', $name, $value, true];
            }
        }

        return $elements;
    }

    /**
     * One owned element, as it is written.
     *
     * @author michtio
     */
    private function element(string $tag, string $name, string $value, bool $forced = true): string
    {
        $value = htmlspecialchars($value, ENT_XML1 | ENT_QUOTES);

        return match (true) {
            $tag === 'server' => sprintf('<server name="%s" value="%s"/>', $name, $value),
            $forced => sprintf('<env name="%s" value="%s" force="true"/>', $name, $value),
            default => sprintf('<env name="%s" value="%s"/>', $name, $value),
        };
    }

    /**
     * A complete PHPUnit configuration for a project without one.
     *
     * @param array<string, array{0: string, 1: string, 2: string, 3: bool}> $elements
     * @author michtio
     */
    private function newFile(Project $project, array $elements): string
    {
        $suites = $project->isPackage()
            ? ['Test' => 'tests']
            : ['Unit' => 'tests/Unit', 'Feature' => 'tests/Feature'];
        $lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<phpunit xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
            '         xsi:noNamespaceSchemaLocation="vendor/phpunit/phpunit/phpunit.xsd"',
            '         bootstrap="vendor/autoload.php"',
            '         colors="true"',
            '>',
            '    <testsuites>',
        ];

        foreach ($suites as $name => $directory) {
            $lines[] = '        <testsuite name="'.$name.'">';
            $lines[] = '            <directory>'.$directory.'</directory>';
            $lines[] = '        </testsuite>';
        }

        $lines[] = '    </testsuites>';
        $lines[] = '    <source>';
        $lines[] = '        <include>';
        $lines[] = '            <directory>'.($project->isPackage() ? 'src' : 'app').'</directory>';
        $lines[] = '        </include>';
        $lines[] = '    </source>';
        $lines[] = '    <php>';

        foreach ($elements as [$tag, $name, $value, $forced]) {
            $lines[] = '        '.$this->element($tag, $name, $value, $forced);
        }

        $lines[] = '    </php>';
        $lines[] = '</phpunit>';

        return implode("\n", $lines)."\n";
    }

    /**
     * Merge the pins into existing content as text: replace each owned element in
     * place, drop later duplicates of it, append the missing ones to `<php>`, and
     * remove the dropped ones (twins of pins that became `env`). XML comments are
     * left byte-identical and never count as elements.
     *
     * @param array<string, array{0: string, 1: string, 2: string, 3: bool}> $elements
     * @param list<string> $dropped "tag:NAME" keys of elements the setup no longer writes.
     * @author michtio
     */
    private function merge(string $content, array $elements, array $dropped = []): string
    {
        // XML comments are never edited: each is swapped for a placeholder no element
        // pattern can match, and put back byte for byte at the end.
        $comments = [];
        $content = (string) preg_replace_callback(
            '/<!--.*?-->/s',
            static function (array $match) use (&$comments): string {
                $comments[] = $match[0];

                return "\0LCS_COMMENT_".(count($comments) - 1)."\0";
            },
            $content,
        );

        $merged = $this->mergeElements($content, $elements, $dropped);

        return (string) preg_replace_callback(
            '/\0LCS_COMMENT_(\d+)\0/',
            static fn (array $match): string => $comments[(int) $match[1]],
            $merged,
        );
    }

    /**
     * Merge the pins into content whose comments are already masked.
     *
     * @param array<string, array{0: string, 1: string, 2: string, 3: bool}> $elements
     * @param list<string> $dropped "tag:NAME" keys of elements to remove.
     * @author michtio
     */
    private function mergeElements(string $content, array $elements, array $dropped = []): string
    {
        $eol = str_contains($content, "\r\n") ? "\r\n" : "\n";

        if (preg_match('/<php\s*\/>/', $content) === 1) {
            $content = (string) preg_replace('/<php\s*\/>/', '<php>'.$eol.'</php>', $content, 1);
        }

        if (preg_match('/<php\b[^>]*>/', $content, $open, PREG_OFFSET_CAPTURE) !== 1) {
            $indent = preg_match('/^([ \t]+)</m', $content, $child) === 1 ? $child[1] : '    ';
            $block = $indent.'<php>'.$eol.$indent.'</php>'.$eol;
            $close = strrpos($content, '</phpunit>');

            if ($close === false) {
                return $content;
            }

            $lineStart = $this->lineStart($content, $close);
            $content = substr($content, 0, $lineStart).$block.substr($content, $lineStart);

            if (preg_match('/<php\b[^>]*>/', $content, $open, PREG_OFFSET_CAPTURE) !== 1) {
                return $content;
            }
        }

        $start = (int) $open[0][1] + strlen($open[0][0]);
        $end = strpos($content, '</php>', $start);

        if ($end === false) {
            return $content;
        }

        $body = substr($content, $start, $end - $start);
        $phpIndent = $this->indentOf($content, (int) $open[0][1]);
        $indent = preg_match('/^([ \t]*)<env\b/m', $body, $match) === 1 ? $match[1] : $phpIndent.'    ';
        $missing = [];

        foreach ($dropped as $key) {
            [$tag, $name] = explode(':', $key, 2);
            $body = (string) preg_replace($this->pattern($tag, $name), '___LCS_DROP___', $body);
            $body = (string) preg_replace('/\R?[ \t]*___LCS_DROP___/', '', $body);
        }

        foreach ($elements as [$tag, $name, $value, $forced]) {
            $count = 0;
            $body = (string) preg_replace_callback(
                $this->pattern($tag, $name),
                function () use (&$count, $tag, $name, $value, $forced): string {
                    $count++;

                    return $count === 1 ? $this->element($tag, $name, $value, $forced) : '___LCS_DROP___';
                },
                $body,
            );
            $body = (string) preg_replace('/\R?[ \t]*___LCS_DROP___/', '', $body);

            if ($count === 0) {
                $missing[] = $indent.$this->element($tag, $name, $value, $forced);
            }
        }

        if ($missing !== []) {
            $trimmed = rtrim($body, " \t");
            $body = ($trimmed === '' || str_ends_with($trimmed, "\n") ? $trimmed : $trimmed.$eol)
                .implode($eol, $missing).$eol.$phpIndent;
        }

        return substr($content, 0, $start).$body.substr($content, $end);
    }

    /**
     * The pattern that matches an element of this tag and name, self-closing or empty.
     *
     * @author michtio
     */
    private function pattern(string $tag, string $name): string
    {
        return '/<'.$tag.'\b(?=[^>]*\bname=(["\'])'.preg_quote($name, '/').'\1)[^>]*?(?:\/>|>\s*<\/'.$tag.'>)/';
    }

    /**
     * Offset of the start of the line that holds the given offset.
     *
     * @author michtio
     */
    private function lineStart(string $content, int $offset): int
    {
        $newline = strrpos(substr($content, 0, $offset), "\n");

        return $newline === false ? 0 : $newline + 1;
    }

    /**
     * The leading whitespace of the line that holds the given offset.
     *
     * @author michtio
     */
    private function indentOf(string $content, int $offset): string
    {
        $start = $this->lineStart($content, $offset);

        return preg_match('/^[ \t]*/', substr($content, $start, $offset - $start), $match) === 1 ? $match[0] : '';
    }
}
