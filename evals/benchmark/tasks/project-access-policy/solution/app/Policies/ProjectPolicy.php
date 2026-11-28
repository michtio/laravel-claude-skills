<?php

namespace App\Policies;

use App\Models\Project;
use App\Models\User;

/**
 * Who may do what with a project. Found by Laravel's policy name guessing (App\Models\Project).
 */
class ProjectPolicy
{
    /**
     * Only the owner reads a project.
     */
    public function view(User $user, Project $project): bool
    {
        return $project->owner()->is($user);
    }
}
