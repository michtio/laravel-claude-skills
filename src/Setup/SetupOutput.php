<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Illuminate\Console\Command;
use Michtio\LaravelClaudeSkills\Profile\Profile;
use Symfony\Component\Console\Formatter\OutputFormatter;

/**
 * What the setup command prints besides its plan and apply lines: the effective
 * profile options, the agents install commands, the suggested `.claude/settings.json`
 * and each planned change with its colored diff. Printed text only: it writes no file.
 *
 * @author michtio
 */
final class SetupOutput
{
    // Constants
    // =========================================================================

    /**
     * The GitHub repository of the plugin marketplace that ships the agents.
     */
    private const MARKETPLACE = 'michtio/laravel-claude-skills';

    /**
     * The agents plugin, as `<plugin>@<marketplace>` in Claude Code's enabledPlugins.
     */
    private const PLUGIN = 'laravel-claude-skills@laravel-claude-skills';

    // Public Methods
    // =========================================================================

    /**
     * Print through the setup command, in its styles.
     *
     * @author michtio
     */
    public function __construct(
        private readonly Command $command,
    ) {
    }

    /**
     * State where the options come from and list every effective option with its
     * source, `(profile)` or `(default)`, on every run. Unknown keys under `laravel`
     * are named, so a typo is not silent.
     *
     * @author michtio
     */
    public function profile(Profile $profile): void
    {
        if ($profile->exists()) {
            $this->command->line('Profile: '.Profile::PATH);
        } else {
            $this->command->line('No profile found at '.Profile::PATH.'; using the defaults:');
        }

        foreach ($profile->effective() as $key => $value) {
            $source = $profile->sets($key) ? 'profile' : 'default';
            $this->command->line(OutputFormatter::escape('  '.$key.': '.self::optionValue($key, $value).' ('.$source.')'));
        }

        // Read beside effective(), whose key list is a contract: printed after it.
        $extensions = $profile->ciExtensions();
        $source = $profile->sets('ci_extensions') ? 'profile' : 'default';
        $this->command->line(OutputFormatter::escape('  ci_extensions: '.($extensions === [] ? 'none' : implode(', ', $extensions)).' ('.$source.')'));
        $siblings = array_map(static fn (array $sibling): string => $sibling['repository'].' at '.$sibling['path'], $profile->ciSiblings());
        $source = $profile->sets('ci_siblings') ? 'profile' : 'default';
        $this->command->line(OutputFormatter::escape('  ci_siblings: '.($siblings === [] ? 'none' : implode(', ', $siblings)).' ('.$source.')'));
        $budget = $profile->suiteBudget();
        $source = $profile->sets('suite_budget') ? 'profile' : 'default';
        $this->command->line(OutputFormatter::escape('  suite_budget: '.$budget['tests'].' tests, '.$budget['seconds'].' seconds ('.$source.')'));
        $skip = $profile->setupSkip();
        $source = $profile->sets('setup_skip') ? 'profile' : 'default';
        $this->command->line(OutputFormatter::escape('  setup_skip: '.($skip === [] ? 'none' : implode(', ', $skip)).' ('.$source.')'));

        foreach ($profile->unknownLaravelKeys() as $key) {
            $this->command->warn(OutputFormatter::escape('Ignoring unknown profile key: laravel.'.$key));
        }
    }

    /**
     * Print the two Claude Code commands that install this pack's agents, unless the
     * project's `.claude/settings.json` already enables the plugin. Printed text only:
     * the setup never writes Claude Code's settings.
     *
     * @author michtio
     */
    public function agentsInstall(string $root): void
    {
        $settings = PlannedFile::read($root, '.claude/settings.json');
        $decoded = $settings === null ? null : json_decode($settings, true);
        $enabled = is_array($decoded) && is_array($decoded['enabledPlugins'] ?? null)
            ? ($decoded['enabledPlugins'][self::PLUGIN] ?? null)
            : null;

        if ($enabled === true) {
            return;
        }

        $this->command->line('The agents (builder, gate writer, reviewers) ship as a Claude Code plugin. In Claude Code, run:');
        $this->command->line('  /plugin marketplace add '.self::MARKETPLACE);
        $this->command->line('  /plugin install '.self::PLUGIN);
    }

    /**
     * Print the Claude Code permissions suggested for the project's
     * `.claude/settings.json`, on every run: the gate command as one exact rule
     * (`Bash(composer test)`, `Bash(ddev composer test)` on DDEV), and the agents
     * plugin. No wildcard rule: `ddev exec` runs its arguments through the
     * container's `bash -c`, which expands `$(...)` even inside single quotes, and
     * on the host `pest -c <file>` skips the pins and `pint *` can rewrite locked
     * gate files. Printed text only: the setup never writes Claude Code's settings.
     * Proven by tests/Profile/S9d1OutputTest.php ("prints suggested .claude/settings.json
     * permissions", "never writes .claude/settings.json").
     *
     * @author michtio
     */
    public function suggestedSettings(Project $project): void
    {
        $settings = [
            'permissions' => [
                'allow' => ['Bash('.$project->composer().' test)'],
            ],
            'extraKnownMarketplaces' => [
                'laravel-claude-skills' => ['source' => ['source' => 'github', 'repo' => self::MARKETPLACE]],
            ],
            'enabledPlugins' => [self::PLUGIN => true],
        ];

        $this->command->line('Suggested for .claude/settings.json (the setup never writes it; merge what you want):');

        foreach (explode("\n", (string) json_encode($settings, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)) as $line) {
            $this->command->line(OutputFormatter::escape($line));
        }
    }

    /**
     * Print one change: the hand-edit warning and notes, then its diff.
     *
     * @author michtio
     */
    public function change(FileChange $change): void
    {
        $this->command->newLine();

        // A deleted file says so in its note; "edited by hand" is for a file that is there.
        if ($change->handEdited && $change->before !== null) {
            $this->command->warn('edited by hand: '.$change->path);
        }

        foreach ($change->notes as $note) {
            $this->command->line(OutputFormatter::escape($note));
        }

        foreach (UnifiedDiff::render($change->path, $change->before, $change->after) as $line) {
            $this->command->getOutput()->writeln(self::styled($line));
        }
    }

    // Private Methods
    // =========================================================================

    /**
     * An option's value as printed: booleans as true/false, a PHP matrix list joined
     * by commas, the test pins as NAME=value (or `none`), the CI services joined by
     * commas (or `none`).
     *
     * @author michtio
     */
    private static function optionValue(string $key, mixed $value): string
    {
        if ($key === 'ci_services' && $value === []) {
            return 'none';
        }

        if ($key === 'test_pins') {
            if (! is_array($value) || $value === []) {
                return 'none';
            }

            return implode(', ', array_map(
                static fn (string|int $name, mixed $pin): string => $name.'='.(is_scalar($pin) ? (string) $pin : ''),
                array_keys($value),
                $value,
            ));
        }

        return match (true) {
            is_bool($value) => $value ? 'true' : 'false',
            is_array($value) => implode(', ', array_map(static fn (mixed $item): string => is_scalar($item) ? (string) $item : '', $value)),
            is_scalar($value) => (string) $value,
            default => '',
        };
    }

    /**
     * Escape a diff line for the console and color it by its first character.
     *
     * @author michtio
     */
    private static function styled(string $line): string
    {
        $escaped = OutputFormatter::escape($line);

        return match (true) {
            str_starts_with($line, '+++'), str_starts_with($line, '---') => '<options=bold>'.$escaped.'</>',
            str_starts_with($line, '@@') => '<fg=cyan>'.$escaped.'</>',
            str_starts_with($line, '+') => '<fg=green>'.$escaped.'</>',
            str_starts_with($line, '-') => '<fg=red>'.$escaped.'</>',
            default => $escaped,
        };
    }
}
