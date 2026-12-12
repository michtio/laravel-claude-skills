<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Michtio\LaravelClaudeSkills\Setup\Planners\ActionPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\Planner;

/**
 * The full plan of one setup run: every file change, hand edits marked, and the
 * state file that records what the run writes.
 *
 * For each planned file:
 * - wanted content equals the current content (line endings normalised): no change;
 * - otherwise a change, marked "edited by hand" when the file's owned part
 *   differs from the fingerprint the setup recorded last (or, for a file the
 *   setup has no record of, when the planner says an unrecorded file counts);
 *   a recorded file that is missing is noted as "deleted since the last run";
 * - a file the setup no longer writes is deleted only when it still matches the
 *   recorded fingerprint; a hand-edited one is left in place and forgotten.
 *
 * The record of a file the setup no longer writes and the person deleted (a
 * takeover: phpstan.neon.dist created, phpstan.neon deleted) is kept while
 * nothing else changes, so `--check` exits 0; the next real change drops it.
 * Proven by tests/Profile/S9d1OutputTest.php ("exits 0 on --check after the takeover").
 *
 * The state file change is shown with the others and computed again at apply
 * time from the files actually written (stateAfter()), so an aborted run never
 * records a file it did not write.
 *
 * A `--yes` run, and on a rerun a yes at the prompt too, takes withoutReplacing(): a
 * change that replaces a file of the project's (one marked edited by hand) is held back
 * unless `--restore` or `--restore-all` names its path, or, on a first install only,
 * `--replace`. On a first install a file it merges into (the
 * PHPUnit file) gets its merge with the project's own values kept, and merges that
 * replace nothing (composer.json `scripts.test`, missing pins) apply.
 *
 * On a rerun (R133: the manifest exists, or an install made before it, which a file
 * named `claude-skills` the setup writes still shows) the project's deliberate changes
 * win: a recorded file the project deleted is the project's and is not created again,
 * a merged file (composer.json `scripts.test`) whose owned part differs from its record
 * is the project's, and without a manifest any file whose owned part differs from what
 * the setup would write is. Each is left as it is, its merge included, except a PHPUnit
 * file whose test database pin names the development database
 * (FileChange::$ownKeptRequired), which still gets its merge and says why (R86). The
 * no-manifest reading misses an install whose `claude-skills` files were all deleted or
 * skipped: neither the profile nor Boost's `.claude/skills/` copies prove an earlier
 * run, since both may exist before the first one.

 * Paths the profile's `laravel.setup_skip` names are never planned, written or recorded.
 *
 * Extra steps from the profile are planned when the state has no record of a step
 * with the same name and command; they run last and are recorded once they ran.
 * The records of steps no longer in the profile are dropped when the state is
 * written anyway, never as a change of their own, so removing a step plans nothing.
 *
 * @author michtio
 */
final class SetupPlan
{
    // Public Methods
    // =========================================================================

    /**
     * Hold the resolved changes.
     *
     * @param list<FileChange> $changes File changes, the state file change (if any) last.
     * @param list<string> $notices Lines shown before the diffs that change nothing on disk.
     * @param array<string, string> $settled Path => fingerprint for owned files that need no change.
     * @param array<string, string> $previous Path => fingerprint the state recorded before this run.
     * @param list<PlannedAction> $actions Changes that are not file writes, run after the files.
     * @param list<array{name: string, command: string}> $steps Extra steps to run, last, in profile order.
     * @param list<array{name: string, command: string}> $keptSteps Step records the state keeps.
     * @param list<array{name: string, command: string}> $profileSteps Every step of the profile, for the record order.
     * @param bool $keepStepOrder Whether the kept records stay exactly as recorded (nothing else changes).
     * @param bool $rerun Whether the setup ran here before (R133): the project's changes are then left, at the prompt and under `--yes`.
     * @param list<string> $owned The paths the setup writes or recorded in this project, for the `--restore` lines.
     * @author michtio
     */
    public function __construct(
        public readonly array $changes,
        public readonly array $notices = [],
        public readonly array $settled = [],
        public readonly array $previous = [],
        public readonly array $actions = [],
        public readonly array $steps = [],
        private readonly array $keptSteps = [],
        private readonly array $profileSteps = [],
        private readonly bool $keepStepOrder = true,
        public readonly bool $rerun = false,
        public readonly array $owned = [],
    ) {
    }

    /**
     * Build the plan for a project from its planners and recorded state.
     *
     * @param list<Planner> $planners
     * @param list<ActionPlanner> $actionPlanners
     * @param list<array{name: string, command: string}> $profileSteps The profile's extra steps, in order.
     * @param list<string> $skip The paths of `laravel.setup_skip`: never planned, written or recorded.
     * @throws SetupException When a planner refuses the project's current state.
     * @author michtio
     */
    public static function build(Project $project, array $planners, array $actionPlanners = [], array $profileSteps = [], array $skip = []): self
    {
        $state = SetupState::load($project->root);
        $settled = [];
        $stale = [];
        $changes = [];
        $notices = [];
        $files = [];

        $planned = [];
        $owned = [];

        foreach ($planners as $planner) {
            $file = $planner->plan($project);
            $planned[] = $file->path;

            if (in_array($file->path, $skip, true)) {
                continue;
            }

            $files[] = $file;

            if ($file->desired !== null || $state->recorded($file->path) !== null) {
                $owned[] = $file->path;
            }
        }

        // A mistyped skip would let the file it meant be written: name every entry that matches no path the setup writes.
        foreach (array_diff($skip, $planned, PackLearnings::PATHS) as $path) {
            $notices[] = 'laravel.setup_skip names '.$path.', which the setup does not write in this project: check the path.';
        }

        $manifest = PlannedFile::read($project->root, SetupState::PATH) !== null;
        $beforeManifest = ! $manifest && self::installedBefore($files);
        $rerun = $manifest || $beforeManifest;

        foreach ($files as $file) {
            $previous = $state->recorded($file->path);
            $handEdited = self::isHandEdited($file, $previous, $beforeManifest);

            if ($file->desired === null) {
                // A file the person deleted (a takeover through its .dist) keeps its record until a real change.
                if ($file->current === null && $previous !== null) {
                    $stale[$file->path] = $previous;
                }

                if ($file->current === null || $previous === null) {
                    continue;
                }

                if ($handEdited) {
                    $notices[] = 'edited by hand: '.$file->path.' (no longer written by the setup; left in place)';

                    continue;
                }

                $changes[] = new FileChange($file->path, $file->current, null);

                continue;
            }

            if ($file->current !== null && self::normalise($file->current) === self::normalise($file->desired)) {
                if ($file->executable && ! $file->currentExecutable) {
                    $changes[] = new FileChange($file->path, $file->current, $file->current, false, ['the executable bit is missing: '.$file->path.' (restored on apply)'], $file->desiredFingerprint, true);

                    continue;
                }

                $settled[$file->path] = (string) $file->desiredFingerprint;

                continue;
            }

            // A recorded file the project deleted is its choice (R133): only --restore brings it back.
            if ($file->current === null && $previous !== null) {
                $changes[] = new FileChange($file->path, null, $file->desired, true, ['deleted since the last run: '.$file->path.' (the project\'s choice: the setup leaves it deleted, at the prompt and under --yes; --restore='.$file->path.' creates it again)'], $file->desiredFingerprint, $file->executable);

                continue;
            }

            $notes = match (true) {
                $handEdited && $previous !== null => $file->replaceNote === null
                    ? ['it differs from what the setup wrote last; applying replaces the edit']
                    : ['it differs from what the setup wrote last; applying replaces the edit', $file->replaceNote],
                $handEdited => ['the setup has no record of writing it; applying replaces its content'],
                $file->current !== null && $file->foreignNote !== null => [$file->path.': '.$file->foreignNote],
                default => [],
            };
            $changes[] = new FileChange($file->path, $file->current, $file->desired, $handEdited, $notes, $file->desiredFingerprint, $file->executable, $handEdited ? $file->ownKept : null, $file->ownKeptRequired);
        }

        $pending = array_values(array_filter(
            $profileSteps,
            static fn (array $step): bool => ! $state->ran($step['name'], $step['command']),
        ));
        $keepStepOrder = $pending === [] && $changes === [];

        // Dropping only a stale record is no change of its own: --check stays clean after a takeover.
        if ($keepStepOrder) {
            $settled += $stale;
        }
        $kept = $keepStepOrder ? $state->steps : array_values(array_filter(
            $state->steps,
            static fn (array $record): bool => in_array($record, $profileSteps, true),
        ));

        $recorded = array_diff_key($state->files, array_flip($skip));
        $plan = new self($changes, $notices, $settled, $recorded, [], $pending, $kept, $profileSteps, $keepStepOrder, $rerun, $owned);
        $stateFile = $plan->stateAfter(array_map(static fn (FileChange $change): string => $change->path, $changes), $pending);
        $currentState = PlannedFile::read($project->root, SetupState::PATH);

        if ($currentState === null || self::normalise($currentState) !== self::normalise($stateFile)) {
            $changes[] = new FileChange(SetupState::PATH, $currentState, $stateFile);
        }

        $actions = [];

        foreach ($actionPlanners as $actionPlanner) {
            [$action, $lines] = $actionPlanner->plan($project);
            array_push($notices, ...$lines);

            if ($action !== null) {
                $actions[] = $action;
            }
        }

        return new self($changes, $notices, $settled, $recorded, $actions, $pending, $kept, $profileSteps, $keepStepOrder, $rerun, $owned);
    }

    /**
     * The plan a run applies (`--yes`, or on a rerun a yes at the prompt), and the changes it leaves: each change that
     * replaces, or re-creates, a file of the project's (edited by hand or deleted) and
     * whose path $replace does not name is held back ($all names every path). On a first
     * install a file the setup merges into gets its merge with the project's own values
     * instead (FileChange::$ownKept), recorded as it was before so it stays the project's;
     * on a rerun only a merge the project's safety needs does (FileChange::$ownKeptRequired).
     * Any other is left out, its earlier record kept, and returned so the run can report
     * it. The state file change is computed again for the changes that remain.
     *
     * @param list<string> $replace The paths `--restore` names, and on a first install `--replace`: a file the project changed is written.
     * @param string|null $currentState The state file as it is now, null when it does not exist.
     * @param bool $all Whether `--restore-all` names every path.
     * @param list<string> $restore The paths `--restore` names: only these (or $all) re-create a file the project deleted.
     * @return array{0: self, 1: list<FileChange>}
     * @author michtio
     */
    public function withoutReplacing(array $replace, ?string $currentState, bool $all = false, array $restore = []): array
    {
        $changes = [];
        $left = [];
        $settled = $this->settled;

        foreach ($this->changes as $change) {
            if ($change->path === SetupState::PATH) {
                continue;
            }

            $named = in_array($change->path, $change->before === null ? $restore : $replace, true);

            if (! $change->handEdited || $all || $named) {
                $changes[] = $change;

                continue;
            }

            if ($change->ownKept !== null && $change->before !== null && (! $this->rerun || $change->ownKeptRequired) && self::normalise($change->ownKept) !== self::normalise($change->before)) {
                $changes[] = new FileChange(
                    $change->path,
                    $change->before,
                    $change->ownKept,
                    false,
                    [$this->rerun
                        ? $change->path.': the project changed it since the setup wrote it, but its test database pin names the development database, which a test run wipes, so the setup changes that pin (R86) and keeps your other values; rerun with --restore='.$change->path.' to write the setup\'s version.'
                        : $change->path.': the setup keeps the values you set and adds only what is missing; rerun with --restore='.$change->path.' to write the setup\'s values.'],
                    $this->previous[$change->path] ?? null,
                    $change->executable,
                );

                continue;
            }

            $left[] = $change;

            if (isset($this->previous[$change->path])) {
                $settled[$change->path] = $this->previous[$change->path];
            } elseif ($this->rerun && $change->before !== null) {
                // Never absorbed as the setup's own on a later run (R133).
                $settled[$change->path] = SetupState::PROJECT;
            }
        }

        $plan = new self($changes, $this->notices, $settled, $this->previous, $this->actions, $this->steps, $this->keptSteps, $this->profileSteps, $this->keepStepOrder, $this->rerun, $this->owned);
        $state = $plan->stateAfter(array_map(static fn (FileChange $change): string => $change->path, $changes), $this->steps);

        if ($currentState === null || self::normalise($currentState) !== self::normalise($state)) {
            $changes[] = new FileChange(SetupState::PATH, $currentState, $state);
        }

        return [new self($changes, $this->notices, $settled, $this->previous, $this->actions, $this->steps, $this->keptSteps, $this->profileSteps, $this->keepStepOrder, $this->rerun, $this->owned), $left];
    }

    /**
     * This plan with extra file changes shown and applied before the state file change.
     * They carry no fingerprint, so the state never records them: they are merges into
     * files the project owns (PackLearnings), planned only by the run that asks for them.
     *
     * @param list<FileChange> $extra
     * @author michtio
     */
    public function withChanges(array $extra): self
    {
        if ($extra === []) {
            return $this;
        }

        $files = array_values(array_filter($this->changes, static fn (FileChange $change): bool => $change->path !== SetupState::PATH));
        $state = array_values(array_filter($this->changes, static fn (FileChange $change): bool => $change->path === SetupState::PATH));

        return new self([...$files, ...$extra, ...$state], $this->notices, $this->settled, $this->previous, $this->actions, $this->steps, $this->keptSteps, $this->profileSteps, $this->keepStepOrder, $this->rerun, $this->owned);
    }

    /**
     * Whether the plan changes anything on disk.
     *
     * @author michtio
     */
    public function isEmpty(): bool
    {
        return $this->changes === [] && $this->actions === [] && $this->steps === [];
    }

    /**
     * The state file content after writing the given changed paths: settled files
     * and written files with their new fingerprints, files the run did not get to
     * with what was recorded before, deleted files dropped.
     *
     * @param list<string> $written Paths of the file changes actually applied.
     * @param list<array{name: string, command: string}> $ranSteps Extra steps that ran in this run.
     * @author michtio
     */
    public function stateAfter(array $written, array $ranSteps = []): string
    {
        $files = $this->settled;

        foreach ($this->changes as $change) {
            if ($change->path === SetupState::PATH) {
                continue;
            }

            if (in_array($change->path, $written, true)) {
                if ($change->after !== null && $change->fingerprint !== null) {
                    $files[$change->path] = $change->fingerprint;
                }

                continue;
            }

            if (isset($this->previous[$change->path])) {
                $files[$change->path] = $this->previous[$change->path];
            }
        }

        return (new SetupState($files, $this->stepRecords($ranSteps)))->render();
    }

    /**
     * Content with line endings normalised to LF, for comparisons.
     *
     * @author michtio
     */
    public static function normalise(string $content): string
    {
        return str_replace("\r\n", "\n", $content);
    }

    // Private Methods
    // =========================================================================

    /**
     * The step records after this run: the kept records and the steps that ran,
     * in profile order (or, when nothing else changes, exactly as recorded).
     *
     * @param list<array{name: string, command: string}> $ranSteps
     * @return list<array{name: string, command: string}>
     * @author michtio
     */
    private function stepRecords(array $ranSteps): array
    {
        if ($this->keepStepOrder) {
            $records = $this->keptSteps;

            foreach ($ranSteps as $step) {
                if (! in_array($step, $records, true)) {
                    $records[] = $step;
                }
            }

            return $records;
        }

        $records = [];

        foreach ($this->profileSteps as $step) {
            if ((in_array($step, $this->keptSteps, true) || in_array($step, $ranSteps, true)) && ! in_array($step, $records, true)) {
                $records[] = $step;
            }
        }

        return $records;
    }

    /**
     * Whether the setup ran here before the manifest existed (R133): the manifest is
     * missing, yet a file the setup writes under a `claude-skills` name is there. No
     * project has such a file of its own, so a first install never reads as a rerun.
     *
     * @param list<PlannedFile> $files
     * @author michtio
     */
    private static function installedBefore(array $files): bool
    {
        foreach ($files as $file) {
            if ($file->current !== null && str_contains(basename($file->path), 'claude-skills')) {
                return true;
            }
        }

        return false;
    }

    /**
     * Whether a planned file's owned part was changed by someone other than the setup:
     * it differs from the recorded fingerprint, or, on an install made before the
     * manifest ($beforeManifest), from what the setup would write. A merged file
     * (composer.json `scripts.test`) counts only against a record or on such an install,
     * so a first install still merges into it.
     *
     * @author michtio
     */
    private static function isHandEdited(PlannedFile $file, ?string $previous, bool $beforeManifest = false): bool
    {
        if ($file->current === null || $file->currentFingerprint === null || $file->foreignNote !== null) {
            return false;
        }

        if ($previous !== null) {
            return $file->currentFingerprint !== $previous;
        }

        if ($beforeManifest && $file->desired !== null) {
            return $file->currentFingerprint !== $file->desiredFingerprint;
        }

        if ($file->merged) {
            return false;
        }

        if ($file->unrecordedEdit !== null) {
            return $file->unrecordedEdit;
        }

        return $file->unrecordedIsHandEdit
            && $file->desired !== null
            && $file->currentFingerprint !== $file->desiredFingerprint;
    }
}
