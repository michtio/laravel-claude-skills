<?php

namespace Tests\Feature\Projects;

use App\Models\Project;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Gate;
use Tests\TestCase;

/**
 * Benchmark task project-access-policy: acceptance tests for R1 (AC1) and R2 (AC2 to AC6).
 */
class ProjectAccessTest extends TestCase
{
    use RefreshDatabase;

    private function project(User $owner): Project
    {
        return Project::create(['user_id' => $owner->id, 'name' => 'Apollo']);
    }

    // AC1
    public function test_ac1_a_project_belongs_to_its_owner(): void
    {
        $ada = User::factory()->create();

        $project = $this->project($ada);

        $this->assertTrue($project->owner->is($ada));
    }

    // AC2
    public function test_ac2_the_owner_reads_the_project(): void
    {
        $ada = User::factory()->create();
        $project = $this->project($ada);

        $this->actingAs($ada)->getJson("/projects/{$project->id}")
            ->assertOk()
            ->assertExactJson(['id' => $project->id, 'name' => 'Apollo']);
    }

    // AC3
    public function test_ac3_another_user_is_forbidden(): void
    {
        $project = $this->project(User::factory()->create());

        $this->actingAs(User::factory()->create())->getJson("/projects/{$project->id}")->assertForbidden();
    }

    // AC4
    public function test_ac4_a_guest_is_unauthenticated(): void
    {
        $project = $this->project(User::factory()->create());

        $this->getJson("/projects/{$project->id}")->assertUnauthorized();
    }

    // AC5
    public function test_ac5_an_unknown_project_is_not_found(): void
    {
        $this->actingAs(User::factory()->create())->getJson('/projects/999')->assertNotFound();
    }

    // AC6
    public function test_ac6_the_view_ability_allows_only_the_owner(): void
    {
        $ada = User::factory()->create();
        $bob = User::factory()->create();
        $project = $this->project($ada);

        $this->assertFalse(Gate::forUser($bob)->allows('view', $project));
        $this->assertTrue(Gate::forUser($ada)->allows('view', $project));
    }
}
