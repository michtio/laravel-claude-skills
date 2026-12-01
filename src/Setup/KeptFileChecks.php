<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Symfony\Component\Process\Process;

/**
 * Judges the project files the setup keeps as they are and never rewrites
 * (`.githooks/commit-msg` and `.gitleaks.toml`, R86). Each report is a line, and
 * `--check` fails on every report but a hook that could not be judged.
 *
 * - The commit hook: a hook that differs from the setup's own is run once, the way
 *   git runs it (the message file as its one argument, from the project root, through
 *   its shebang when it is executable, else through `sh`), on the message
 *   `fixed stuff`. Exit 0 means it accepts a message that is not a Conventional
 *   Commit. A hook that cannot be started or runs past the time limit is reported as
 *   not judged, which never fails `--check`. The setup's own hook, the current one
 *   or one an earlier version wrote (its second line is the setup's header), is not
 *   judged: it rejects AI attribution, not the message format.
 * - The gitleaks config: a file that does not extend gitleaks' default rules
 *   (`[extend]` with `useDefault = true`, the dotted `extend.useDefault = true` or the
 *   inline `extend = { useDefault = true }`) scans only its own rules. Read as text,
 *   comment lines skipped; a key spelled in another TOML form (a quoted key) reads as
 *   missing, a documented false positive.
 *
 * Proven by tests/Profile/SetupCheckStricterFilesTest.php (the hook) and
 * tests/Profile/KeptFileChecksTest.php (the gitleaks config, a hook that cannot run).
 *
 * @author michtio
 */
final class KeptFileChecks
{
    // Constants
    // =========================================================================

    /**
     * The message a hook that enforces Conventional Commits rejects.
     */
    public const PROBE_MESSAGE = 'fixed stuff';

    /**
     * Seconds a project's hook may run on the probe message.
     */
    private const HOOK_TIMEOUT = 10;

    // Public Methods
    // =========================================================================

    /**
     * The reports on the project's kept files, the hook first: each a line and whether
     * it fails `--check`.
     *
     * @return list<array{line: string, fails: bool}>
     * @author michtio
     */
    public static function reports(string $root): array
    {
        $reports = [];
        $hook = PlannedFile::read($root, GitFiles::COMMIT_MSG);

        if ($hook !== null && ! self::isSetupHook($hook)) {
            $accepts = self::accepts($root, GitFiles::COMMIT_MSG, self::PROBE_MESSAGE);

            if ($accepts === true) {
                $reports[] = ['line' => GitFiles::COMMIT_MSG.' accepts a commit message that is not a Conventional Commit ("'.self::PROBE_MESSAGE.'"). The setup keeps your hook as it is: make it reject such a message.', 'fails' => true];
            } elseif ($accepts === null) {
                $reports[] = ['line' => GitFiles::COMMIT_MSG.' could not be run on a test message, so the setup cannot tell whether it rejects a message that is not a Conventional Commit. The setup keeps your hook as it is.', 'fails' => false];
            }
        }

        $gitleaks = self::gitleaksConfig($root);

        if ($gitleaks !== null) {
            $reports[] = ['line' => $gitleaks, 'fails' => true];
        }

        return $reports;
    }

    /**
     * Whether a gitleaks config turns gitleaks' default rules on.
     *
     * @author michtio
     */
    public static function extendsDefaults(string $config): bool
    {
        $table = null;

        foreach (preg_split('/\R/', $config) ?: [] as $line) {
            $line = trim($line);

            if ($line === '' || str_starts_with($line, '#')) {
                continue;
            }

            if (preg_match('/^\[\[?\s*([^\]]+?)\s*\]\]?/', $line, $header) === 1) {
                $table = $header[1];

                continue;
            }

            if ($table === 'extend' && preg_match('/^useDefault\s*=\s*true\s*(#.*)?$/', $line) === 1) {
                return true;
            }

            if ($table === null && preg_match('/^extend\.useDefault\s*=\s*true\s*(#.*)?$|^extend\s*=\s*\{[^}]*\buseDefault\s*=\s*true\b[^}]*\}/', $line) === 1) {
                return true;
            }
        }

        return false;
    }

    // Private Methods
    // =========================================================================

    /**
     * Whether a commit hook is the setup's own: the current hook, or one an earlier
     * version of the setup wrote (a shebang line, then the setup's header).
     *
     * @author michtio
     */
    private static function isSetupHook(string $hook): bool
    {
        $hook = SetupPlan::normalise($hook);

        return $hook === SetupPlan::normalise(GitFiles::commitMsg())
            || preg_match('/\A#![^\n]*\n# Written by claude-skills:setup\./', $hook) === 1;
    }

    /**
     * Whether the hook exits 0 on a message file with the given first line; null when
     * it could not be started or ran past the time limit.
     *
     * @author michtio
     */
    private static function accepts(string $root, string $hook, string $message): ?bool
    {
        $file = tempnam(sys_get_temp_dir(), 'lcs-commit-msg-');

        if ($file === false) {
            return null;
        }

        try {
            file_put_contents($file, $message."\n");
            $path = $root.'/'.$hook;
            $command = is_executable($path) ? [$path, $file] : ['sh', $path, $file];
            $process = new Process($command, $root);
            $process->setTimeout(self::HOOK_TIMEOUT);
            $process->run();
            $code = $process->getExitCode();

            // 126 and 127: the shell could not run the hook or its interpreter.
            return $code === null || $code === 126 || $code === 127 ? null : $code === 0;
        } catch (\Throwable) {
            return null;
        } finally {
            @unlink($file);
        }
    }

    /**
     * A line when the project's `.gitleaks.toml` does not extend gitleaks' default
     * rules, else null (also when the file does not exist).
     *
     * @author michtio
     */
    private static function gitleaksConfig(string $root): ?string
    {
        $config = PlannedFile::read($root, GitFiles::GITLEAKS_CONFIG);

        if ($config === null || self::extendsDefaults($config)) {
            return null;
        }

        return GitFiles::GITLEAKS_CONFIG.' does not extend gitleaks\' default rules ([extend] useDefault = true), so the secret scan checks only your own rules. The setup keeps your file as it is: add the [extend] table to scan for the default secrets too.';
    }
}
