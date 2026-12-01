<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Symfony\Component\Process\ExecutableFinder;
use Symfony\Component\Process\Exception\ProcessTimedOutException;
use Symfony\Component\Process\Process;

/**
 * Judges the project files the setup keeps as they are and never rewrites
 * (`.githooks/commit-msg` and `.gitleaks.toml`, R86). Each report is a line, and
 * `--check` fails on every report but a hook that could not be judged.
 *
 * - The commit hook: a hook that is not byte-equal to a version of the setup's own
 *   (KNOWN_SETUP_HOOKS) is run on two messages, the way git runs it (the message file
 *   as its one argument, from the project root, through its shebang when it is
 *   executable, else through `sh`) and with a scrubbed environment (PATH, HOME and
 *   LANG only). `fixed stuff`: exit 0 means it accepts a message that is not a
 *   Conventional Commit, which fails `--check`. `chore: probe` with a Co-Authored-By
 *   trailer naming an AI tool: exit 0 is a warning that never fails `--check`. A hook
 *   that cannot be started or runs past the time limit is reported as not judged,
 *   which never fails `--check`; on a timeout the hook's whole process group is
 *   killed, so no grandchild lingers. A file that only starts with the setup's header
 *   is the project's hook and is judged like any other.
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

    /**
     * The message that carries an AI-attribution trailer under a conventional subject.
     */
    public const ATTRIBUTION_PROBE_MESSAGE = "chore: probe\n\nCo-Authored-By: Claude <noreply@anthropic.com>";

    /**
     * SHA-256 of every version of the setup's own commit hook, line endings normalised
     * to LF: the current one (GitFiles::commitMsg()) and each earlier one in git
     * history. Append the hash of the old text when the hook changes; the file
     * tests/Profile/KeptFileChecksTest.php fails until the current text is listed.
     */
    public const KNOWN_SETUP_HOOKS = [
        '68ea9722ec923551ac49726d58d66e81978f1423bdb23932bd975f6968741a22',
    ];

    // Public Methods
    // =========================================================================

    /**
     * The reports on the project's kept files, the hook first: each a line and whether
     * it fails `--check`.
     *
     * @param int $timeout Seconds the hook may run on one probe message.
     * @return list<array{line: string, fails: bool}>
     * @author michtio
     */
    public static function reports(string $root, int $timeout = self::HOOK_TIMEOUT): array
    {
        $reports = [];
        $hook = PlannedFile::read($root, GitFiles::COMMIT_MSG);

        if ($hook !== null && ! self::isSetupHook($hook)) {
            $accepts = self::accepts($root, GitFiles::COMMIT_MSG, self::PROBE_MESSAGE, $timeout);

            if ($accepts === true) {
                $reports[] = ['line' => GitFiles::COMMIT_MSG.' accepts a commit message that is not a Conventional Commit ("'.self::PROBE_MESSAGE.'"). The setup keeps your hook as it is: make it reject such a message.', 'fails' => true];
            } elseif ($accepts === null) {
                $reports[] = ['line' => GitFiles::COMMIT_MSG.' could not be run on a test message, so the setup cannot tell whether it rejects a message that is not a Conventional Commit. The setup keeps your hook as it is.', 'fails' => false];
            }

            if ($accepts !== null && self::accepts($root, GitFiles::COMMIT_MSG, self::ATTRIBUTION_PROBE_MESSAGE, $timeout) === true) {
                $reports[] = ['line' => GitFiles::COMMIT_MSG.' accepts a commit message that carries an AI-attribution trailer ("Co-Authored-By: Claude <noreply@anthropic.com>"). The setup keeps your hook as it is: reject such a trailer if your project does not want one.', 'fails' => false];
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
     * Whether a commit hook is byte-equal (line endings aside) to a version of the
     * setup's own hook. A file that only shares the header is the project's.
     *
     * @author michtio
     */
    private static function isSetupHook(string $hook): bool
    {
        return in_array(hash('sha256', SetupPlan::normalise($hook)), self::KNOWN_SETUP_HOOKS, true);
    }

    /**
     * Whether the hook exits 0 on a message file holding the given message; null when
     * it could not be started or ran past the time limit.
     *
     * The hook runs with PATH, HOME and LANG only (a project's secrets in the
     * environment never reach it), as the leader of its own process group where perl
     * is installed (POSIX::setsid), so a timeout, or a hook that leaves a background
     * child, kills the whole group and no grandchild lingers.
     *
     * @author michtio
     */
    private static function accepts(string $root, string $hook, string $message, int $timeout): ?bool
    {
        $file = tempnam(sys_get_temp_dir(), 'lcs-commit-msg-');

        if ($file === false) {
            return null;
        }

        try {
            file_put_contents($file, $message."\n");
            $path = $root.'/'.$hook;
            $command = is_executable($path) ? [$path, $file] : ['sh', $path, $file];
            $perl = (new ExecutableFinder())->find('perl');

            if ($perl !== null) {
                $command = [$perl, '-MPOSIX', '-e', 'POSIX::setsid(); exec { $ARGV[0] } @ARGV or exit 127;', ...$command];
            }

            $process = new Process($command, $root, self::scrubbedEnvironment());
            $process->setTimeout($timeout);
            $process->start();
            $pid = $process->getPid();

            try {
                $process->wait();
            } catch (ProcessTimedOutException) {
                // The leader's pid is the group id while any member lives; a negative pid addresses the group.
                if ($perl !== null && $pid !== null) {
                    (new Process(['sh', '-c', 'kill -s KILL -- -'.$pid.' 2>/dev/null']))->run();
                }

                return null;
            }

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
     * The environment the hook runs with: PATH, HOME and LANG from this process, every
     * other variable removed (a false value unsets it in Symfony's Process).
     *
     * @return array<string, string|false>
     * @author michtio
     */
    private static function scrubbedEnvironment(): array
    {
        $env = [];

        foreach (array_keys(array_merge(getenv(), $_ENV)) as $name) {
            $env[(string) $name] = false;
        }

        foreach (['PATH' => '/usr/local/bin:/usr/bin:/bin', 'HOME' => sys_get_temp_dir(), 'LANG' => 'C'] as $name => $default) {
            $value = getenv($name);
            $env[$name] = is_string($value) && $value !== '' ? $value : $default;
        }

        return $env;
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
