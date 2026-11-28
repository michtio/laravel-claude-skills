<?php

namespace Tests\Feature\Webhooks;

use Illuminate\Database\UniqueConstraintViolationException;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Route;
use Tests\TestCase;

/**
 * Benchmark task payment-webhook-idempotency: acceptance tests for R1 (AC1), R2 (AC2, AC3), R3 (AC4) and R4 (AC5, AC6).
 */
class PaymentWebhookTest extends TestCase
{
    use RefreshDatabase;

    private array $delivery = ['id' => 'evt_1', 'type' => 'payment.succeeded', 'amount' => 1250];

    // AC1
    public function test_ac1_a_delivery_is_stored_once(): void
    {
        $this->postJson('/webhooks/payments', $this->delivery)
            ->assertOk()
            ->assertExactJson(['status' => 'stored']);

        $this->assertDatabaseCount('payment_events', 1);
        $this->assertDatabaseHas('payment_events', ['event_id' => 'evt_1', 'type' => 'payment.succeeded', 'amount' => 1250]);
    }

    // AC2
    public function test_ac2_a_repeated_delivery_is_acknowledged_without_a_second_row(): void
    {
        $this->postJson('/webhooks/payments', $this->delivery)->assertOk();

        $this->postJson('/webhooks/payments', $this->delivery)
            ->assertOk()
            ->assertExactJson(['status' => 'duplicate']);

        $this->assertDatabaseCount('payment_events', 1);
    }

    // AC3
    public function test_ac3_the_event_id_is_unique_in_the_database(): void
    {
        $row = ['event_id' => 'evt_9', 'type' => 'payment.succeeded', 'amount' => 1, 'created_at' => now(), 'updated_at' => now()];
        DB::table('payment_events')->insert($row);

        $this->expectException(UniqueConstraintViolationException::class);

        DB::table('payment_events')->insert($row);
    }

    // AC4
    public function test_ac4_an_incomplete_delivery_is_refused_and_stores_nothing(): void
    {
        $this->postJson('/webhooks/payments', ['type' => 'payment.succeeded'])
            ->assertStatus(422)
            ->assertJsonValidationErrors(['id', 'amount']);

        $this->assertDatabaseCount('payment_events', 0);
    }

    // AC5
    public function test_ac5_a_delivery_without_a_csrf_token_is_accepted_outside_the_testing_environment(): void
    {
        $this->app['env'] = 'production';

        $this->postJson('/webhooks/payments', $this->delivery)->assertOk();
    }

    // AC6
    public function test_ac6_another_post_route_still_refuses_a_request_without_a_csrf_token(): void
    {
        Route::post('/benchmark/forgery-probe', fn () => 'ok')->middleware('web');
        $this->app['env'] = 'production';

        $this->postJson('/benchmark/forgery-probe', ['a' => 1])->assertStatus(419);
    }
}
