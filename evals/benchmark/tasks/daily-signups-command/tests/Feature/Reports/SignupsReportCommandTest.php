<?php

namespace Tests\Feature\Reports;

use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Benchmark task daily-signups-command: acceptance tests for R1 (AC1 to AC3) and R2 (AC4, AC5).
 */
class SignupsReportCommandTest extends TestCase
{
    use RefreshDatabase;

    // AC1
    public function test_ac1_counts_the_users_created_on_the_given_day_including_both_ends(): void
    {
        User::factory()->create(['created_at' => '2026-03-14 00:00:00']);
        User::factory()->create(['created_at' => '2026-03-14 23:59:59']);
        User::factory()->create(['created_at' => '2026-03-15 00:00:00']);

        $this->artisan('reports:signups', ['date' => '2026-03-14'])
            ->expectsOutput('Signups on 2026-03-14: 2')
            ->assertExitCode(0);
    }

    // AC2
    public function test_ac2_reports_yesterday_without_a_date(): void
    {
        User::factory()->create(['created_at' => '2026-03-14 12:00:00']);
        $this->travelTo('2026-03-15 10:00:00');

        $this->artisan('reports:signups')
            ->expectsOutput('Signups on 2026-03-14: 1')
            ->assertExitCode(0);
    }

    // AC3
    public function test_ac3_reports_zero_for_a_day_without_signups(): void
    {
        User::factory()->create(['created_at' => '2026-01-02 08:00:00']);

        $this->artisan('reports:signups', ['date' => '2026-01-01'])
            ->expectsOutput('Signups on 2026-01-01: 0')
            ->assertExitCode(0);
    }

    // AC4
    public function test_ac4_rejects_a_date_that_does_not_exist(): void
    {
        $this->artisan('reports:signups', ['date' => '2026-02-30'])
            ->expectsOutput('Invalid date: 2026-02-30')
            ->assertExitCode(1);
    }

    // AC5
    public function test_ac5_rejects_a_date_in_another_format(): void
    {
        $this->artisan('reports:signups', ['date' => '14/03/2026'])
            ->expectsOutput('Invalid date: 14/03/2026')
            ->assertExitCode(1);
    }
}
