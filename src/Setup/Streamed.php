<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Closure;
use Symfony\Component\Process\Process;

/**
 * Runs a command with no time limit and passes its output (stdout and stderr) to a
 * writer as it arrives: the setup's `composer require` actions and its extra steps.
 *
 * @author michtio
 */
final class Streamed
{
    // Public Methods
    // =========================================================================

    /**
     * Run the command (an argument list, no shell of its own) in the directory; false
     * when it exits non-zero or cannot start, in which case the reason is written.
     *
     * @param list<string> $command
     * @param Closure(string): void $output
     * @author michtio
     */
    public static function run(array $command, string $cwd, Closure $output): bool
    {
        try {
            $process = new Process($command, $cwd);
            $process->setTimeout(null);
            $process->run(static function (string $type, string $buffer) use ($output): void {
                $output($buffer);
            });
        } catch (\Throwable $exception) {
            $output($exception->getMessage()."\n");

            return false;
        }

        return $process->isSuccessful();
    }
}
