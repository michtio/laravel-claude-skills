<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Symfony\Component\Process\Process;

/**
 * Runs git in a project root for the planners that read or set git state
 * (the hooks path, the default branch).
 *
 * @author michtio
 */
final class Git
{
    // Public Methods
    // =========================================================================

    /**
     * Run git in the project root: its trimmed output (empty when it printed nothing),
     * or null when git failed or is missing.
     *
     * @param list<string> $arguments
     * @author michtio
     */
    public static function run(string $root, array $arguments): ?string
    {
        try {
            $process = new Process(['git', '-C', $root, ...$arguments]);
            $process->setTimeout(30);
            $process->run();
        } catch (\Throwable) {
            return null;
        }

        return $process->isSuccessful() ? trim($process->getOutput()) : null;
    }
}
