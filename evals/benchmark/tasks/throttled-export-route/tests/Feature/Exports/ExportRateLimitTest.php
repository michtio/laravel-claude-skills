<?php

namespace Tests\Feature\Exports;

use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\Facades\Route;
use Tests\TestCase;

/**
 * Benchmark task throttled-export-route: acceptance tests for R1 (AC1 to AC4) and R2 (AC5).
 */
class ExportRateLimitTest extends TestCase
{
    private function export(string $ip)
    {
        return $this->withServerVariables(['REMOTE_ADDR' => $ip])->getJson('/exports/report');
    }

    // AC1
    public function test_ac1_three_requests_within_a_minute_are_answered(): void
    {
        foreach (range(1, 3) as $attempt) {
            $this->export('10.0.0.1')->assertOk()->assertExactJson(['status' => 'queued']);
        }
    }

    // AC2
    public function test_ac2_the_fourth_request_within_a_minute_is_refused_with_retry_after(): void
    {
        foreach (range(1, 3) as $attempt) {
            $this->export('10.0.0.1')->assertOk();
        }

        $this->export('10.0.0.1')->assertStatus(429)->assertHeader('Retry-After');
    }

    // AC3
    public function test_ac3_another_ip_address_has_its_own_budget(): void
    {
        foreach (range(1, 3) as $attempt) {
            $this->export('10.0.0.1')->assertOk();
        }
        $this->export('10.0.0.1')->assertStatus(429);

        $this->export('10.0.0.2')->assertOk();
    }

    // AC4
    public function test_ac4_the_budget_returns_after_a_minute(): void
    {
        $this->freezeTime();
        foreach (range(1, 3) as $attempt) {
            $this->export('10.0.0.1')->assertOk();
        }
        $this->export('10.0.0.1')->assertStatus(429);

        $this->travel(61)->seconds();

        $this->export('10.0.0.1')->assertOk();
    }

    // AC5
    public function test_ac5_the_route_uses_the_limiter_registered_by_name(): void
    {
        $this->assertNotNull(RateLimiter::limiter('exports'));

        $route = Route::getRoutes()->getByName('exports.report');
        $this->assertNotNull($route, 'no route named exports.report');
        $this->assertContains('throttle:exports', $route->gatherMiddleware());
    }
}
