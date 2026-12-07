<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Michtio\LaravelClaudeSkills\Setup\JsonFile;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\SetupState;
use stdClass;

/**
 * Gives a `package.json` that lists Vitest and has no `test` script the script
 * `"test": "vitest run"`, so the front-end gate step `npm run test` (R92) has
 * something to run. `vitest run` is the one-shot form: the bare `vitest` command
 * starts watch mode and never exits in CI.
 *
 * A merge, never a replace: the script is added at the end of `scripts`, every other
 * key and its order stay, the file's indentation is kept, and a `package.json` that
 * has a `test` script (whatever it runs), lists no Vitest, or does not exist is left
 * as it is. The file is never hand-edited from the setup's point of view, since
 * nothing of the project's is replaced. Once the setup has added the script the file
 * stays recorded in the state, so the next run settles on it instead of planning to
 * delete it.
 *
 * @author michtio
 */
final class PackageJsonPlanner implements Planner
{
    // Constants
    // =========================================================================

    /**
     * Path of the npm manifest.
     */
    public const PATH = 'package.json';

    /**
     * The `test` script the setup adds.
     */
    public const TEST_SCRIPT = 'vitest run';

    // Public Methods
    // =========================================================================

    /**
     * Plan package.json with the `test` script, or leave it as it is.
     *
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        $current = PlannedFile::read($project->root, self::PATH);

        if ($current === null) {
            return new PlannedFile(self::PATH, null, null, null, null);
        }

        $desired = $project->usesVitest() && ! $project->hasNpmTestScript() ? $this->withTestScript($current) : null;
        $recorded = SetupState::load($project->root)->recorded(self::PATH) !== null;

        // Not ours to touch: with no record the file is not planned; with one it is settled as it is.
        if ($desired === null && ! $recorded) {
            return new PlannedFile(self::PATH, $current, null, null, null);
        }

        $script = $project->packageJson()['scripts']['test'] ?? null;

        return new PlannedFile(
            self::PATH,
            $current,
            $desired ?? $current,
            $script === null ? null : JsonFile::fingerprint($script),
            JsonFile::fingerprint($desired === null ? $script : self::TEST_SCRIPT),
            merged: true,
        );
    }

    // Private Methods
    // =========================================================================

    /**
     * The file's content with the `test` script added at the end of `scripts`, or null
     * when `scripts` is something other than an object (the file is then left alone).
     *
     * @author michtio
     */
    private function withTestScript(string $current): ?string
    {
        $package = JsonFile::decode(self::PATH, $current);
        $scripts = $package->scripts ?? null;

        if ($scripts === null || $scripts === []) {
            $scripts = new stdClass();
        }

        if (! $scripts instanceof stdClass) {
            return null;
        }

        $scripts->test = self::TEST_SCRIPT;
        $package->scripts = $scripts;

        return JsonFile::encode($package, $current);
    }
}
