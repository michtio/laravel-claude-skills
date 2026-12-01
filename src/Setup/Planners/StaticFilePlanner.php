<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Closure;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;

/**
 * A file the setup owns entirely, with fixed or per-project content (hook
 * scripts, the gitleaks config, the .gitignore files of a package skeleton), written only for the
 * projects the condition accepts.
 *
 * A file planned with $keepExisting (the commit hook and the gitleaks config, R86) is
 * created when it is missing and never rewritten once it exists, whatever it holds,
 * the setup's own earlier version included; only a lost executable bit is restored.
 * Its record is the fingerprint of the setup's content, whatever the file holds, so
 * a later edit never shows up as a change or a hand edit. KeptFileChecks judges what
 * such a file holds.
 *
 * @author michtio
 */
final class StaticFilePlanner implements Planner
{
    // Public Methods
    // =========================================================================

    /**
     * Describe one owned file.
     *
     * @param string $path Path relative to the project root.
     * @param string|(Closure(Project): string) $content The file's content, or a closure that gives it per project.
     * @param bool $executable Whether the file must carry the executable bits.
     * @param (Closure(Project): bool)|null $condition Which projects get the file; all when null.
     * @param bool $keepExisting Whether an existing file is kept as it is (created only when missing).
     * @author michtio
     */
    public function __construct(
        private readonly string $path,
        private readonly string|Closure $content,
        private readonly bool $executable = false,
        private readonly ?Closure $condition = null,
        private readonly bool $keepExisting = false,
    ) {
    }

    /**
     * Plan the file, or its absence for a project the condition rejects.
     *
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        $wanted = $this->condition === null || ($this->condition)($project);

        $content = $this->content instanceof Closure ? ($this->content)($project) : $this->content;
        $planned = PlannedFile::whole($project->root, $this->path, $wanted ? $content : null, $this->executable);

        if (! $this->keepExisting || ! $wanted || $planned->current === null) {
            return $planned;
        }

        return new PlannedFile(
            $this->path,
            $planned->current,
            $planned->current,
            $planned->desiredFingerprint,
            $planned->desiredFingerprint,
            executable: $this->executable,
            currentExecutable: $planned->currentExecutable,
        );
    }
}
