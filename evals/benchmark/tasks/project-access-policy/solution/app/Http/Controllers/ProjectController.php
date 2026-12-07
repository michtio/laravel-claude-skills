<?php

namespace App\Http\Controllers;

use App\Models\Project;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Gate;

/**
 * Projects, for their owner.
 */
class ProjectController extends Controller
{
    /**
     * Show one project; ProjectPolicy::view decides.
     */
    public function show(Project $project): JsonResponse
    {
        Gate::authorize('view', $project);

        return response()->json(['id' => $project->id, 'name' => $project->name]);
    }
}
