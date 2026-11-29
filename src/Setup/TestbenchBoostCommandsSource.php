<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Symfony\Component\Process\Process;

/**
 * Lists the `boost` commands of a Testbench package the way the documented runner
 * form runs them: `vendor/bin/testbench list boost --raw` in the package root,
 * inside the current environment (the setup runs inside the DDEV container, where
 * no `ddev` binary exists), with the runner form's `APP_DEBUG=true` prefix
 * (Project::PACKAGE_ENV) in the process environment. Proven by
 * tests/Profile/BoostCommandsInTestbenchTest.php.
 *
 * @author michtio
 */
final class TestbenchBoostCommandsSource implements BoostCommandsSource
{
    // Constants
    // =========================================================================

    /**
     * Seconds the command list may take before it counts as unreadable.
     */
    public const TIMEOUT = 20;

    /**
     * What Symfony Console prints when a namespace has no commands.
     */
    public const NO_COMMANDS = 'There are no commands defined in the "boost" namespace';

    // Public Methods
    // =========================================================================

    /**
     * The boost commands; an empty list only when Symfony Console says the namespace
     * has no commands; null when there is no `vendor/bin/testbench`, the command fails
     * otherwise, or a successful run lists no `boost:` command (unparsable output).
     *
     * @return list<string>|null
     * @author michtio
     */
    public function read(string $root): ?array
    {
        if (! is_file($root.'/vendor/bin/testbench')) {
            return null;
        }

        [$name, $value] = explode('=', Project::PACKAGE_ENV, 2);
        $process = new Process([PHP_BINARY, 'vendor/bin/testbench', 'list', 'boost', '--raw'], $root, [$name => $value], null, self::TIMEOUT);

        try {
            $process->run();
        } catch (\Throwable) {
            return null;
        }

        $output = $process->getOutput().$process->getErrorOutput();

        if (str_contains($output, self::NO_COMMANDS)) {
            return [];
        }

        if (! $process->isSuccessful()) {
            return null;
        }

        $commands = [];

        foreach (preg_split('/\R/', $process->getOutput()) ?: [] as $line) {
            if (preg_match('/^(boost:[\w:-]+)(\s|$)/', $line, $match) === 1) {
                $commands[] = $match[1];
            }
        }

        return $commands === [] ? null : $commands;
    }
}
