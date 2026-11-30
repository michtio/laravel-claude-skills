<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Closure;
use Michtio\LaravelClaudeSkills\Setup\InstalledSkills;
use Michtio\LaravelClaudeSkills\Setup\PlannedAction;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\Streamed;

/**
 * Plans Boost's own `boost:update`, in the runner's form, when a pack skill Boost
 * installed under `.claude/skills/` is missing a file or holds a stale one
 * (InstalledSkills): one action however many files or skills differ, shown as its
 * `Run:` line and run only on a yes or `--yes`. The setup still never writes the
 * installed files itself (R4); Boost's command does. Nothing is planned when every
 * installed pack skill is current, or when Boost installed none of them.
 * Proven by tests/Profile/SetupBoostUpdateActionTest.php.
 *
 * @author michtio
 */
final class BoostUpdatePlanner implements ActionPlanner
{
    // Constants
    // =========================================================================

    /**
     * Boost's command that rewrites the skills it installed.
     */
    public const COMMAND = 'boost:update';

    // Public Methods
    // =========================================================================

    /**
     * Plan Boost's update when an installed pack skill is stale, or nothing.
     *
     * @return array{0: PlannedAction|null, 1: list<string>}
     * @author michtio
     */
    public function plan(Project $project): array
    {
        if (InstalledSkills::stale($project->root) === []) {
            return [null, []];
        }

        // Every runner form is plain words (`php artisan`, `ddev exec env APP_DEBUG=true php vendor/bin/testbench`).
        $command = [...explode(' ', $project->artisan()), self::COMMAND];

        return [new PlannedAction(
            implode(' ', $command),
            // The installed skills are read again: Boost may have refreshed them since the plan was shown.
            static fn (): bool => InstalledSkills::stale($project->root) !== [],
            static fn (Closure $output): bool => Streamed::run($command, $project->root, $output),
        ), []];
    }
}
