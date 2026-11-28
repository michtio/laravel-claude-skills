<?php

namespace Tests\Feature\Auth;

use App\Models\LoginRecord;
use App\Models\User;
use Illuminate\Console\Scheduling\Schedule;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Benchmark task prune-stale-login-records: acceptance tests for R1 (AC1), R2 (AC2, AC3) and R3 (AC4).
 */
class LoginRecordPruningTest extends TestCase
{
    use RefreshDatabase;

    private function record(User $user, int $daysAgo): LoginRecord
    {
        $record = LoginRecord::create(['user_id' => $user->id, 'ip_address' => '203.0.113.7']);
        $record->forceFill(['created_at' => now()->subDays($daysAgo)])->save();

        return $record;
    }

    // AC1
    public function test_ac1_a_login_is_recorded_with_its_ip_address(): void
    {
        $user = User::factory()->create();

        LoginRecord::create(['user_id' => $user->id, 'ip_address' => '203.0.113.7']);

        $this->assertDatabaseHas('login_records', ['user_id' => $user->id, 'ip_address' => '203.0.113.7']);
    }

    // AC2
    public function test_ac2_pruning_deletes_records_older_than_90_days_only(): void
    {
        $user = User::factory()->create();
        $old = $this->record($user, 91);
        $recent = $this->record($user, 89);

        $this->artisan('model:prune', ['--model' => [LoginRecord::class]])->assertExitCode(0);

        $this->assertModelMissing($old);
        $this->assertModelExists($recent);
    }

    // AC3
    public function test_ac3_a_pretend_run_deletes_nothing(): void
    {
        $old = $this->record(User::factory()->create(), 91);

        $this->artisan('model:prune', ['--model' => [LoginRecord::class], '--pretend' => true])
            ->expectsOutputToContain('LoginRecord')
            ->assertExitCode(0);

        $this->assertModelExists($old);
    }

    // AC4
    public function test_ac4_pruning_runs_daily_from_the_schedule(): void
    {
        $events = collect(app(Schedule::class)->events())->filter(
            fn ($event) => str_contains((string) $event->command, 'model:prune') && str_contains((string) $event->command, 'LoginRecord')
        );

        $this->assertCount(1, $events, 'one scheduled model:prune for LoginRecord');
        $this->assertSame('0 0 * * *', $events->first()->expression);
    }
}
