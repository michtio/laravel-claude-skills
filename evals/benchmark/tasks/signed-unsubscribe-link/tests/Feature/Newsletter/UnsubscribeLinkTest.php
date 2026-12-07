<?php

namespace Tests\Feature\Newsletter;

use App\Models\Subscriber;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Benchmark task signed-unsubscribe-link: acceptance tests for R1 (AC1), R2 (AC2 to AC5) and R3 (AC6).
 */
class UnsubscribeLinkTest extends TestCase
{
    use RefreshDatabase;

    // AC1
    public function test_ac1_a_subscriber_is_stored_with_a_null_unsubscribed_at(): void
    {
        Subscriber::create(['email' => 'ada@example.com']);

        $this->assertDatabaseHas('subscribers', ['email' => 'ada@example.com', 'unsubscribed_at' => null]);
    }

    // AC2
    public function test_ac2_a_valid_link_unsubscribes_the_subscriber(): void
    {
        $this->travelTo('2026-03-10 09:00:00');
        $subscriber = Subscriber::create(['email' => 'ada@example.com']);

        $this->get($subscriber->unsubscribeUrl())->assertOk();

        $this->assertSame('2026-03-10 09:00:00', $subscriber->fresh()->unsubscribed_at->format('Y-m-d H:i:s'));
    }

    // AC3
    public function test_ac3_an_altered_signature_is_refused(): void
    {
        $subscriber = Subscriber::create(['email' => 'ada@example.com']);
        $url = $subscriber->unsubscribeUrl();
        $this->assertMatchesRegularExpression('/[?&]signature=([0-9a-f]+)/', $url);
        $altered = preg_replace_callback('/([?&]signature=)([0-9a-f])/', fn ($m) => $m[1].($m[2] === 'a' ? 'b' : 'a'), $url);

        $this->get($altered)->assertForbidden();

        $this->assertNull($subscriber->fresh()->unsubscribed_at);
    }

    // AC4
    public function test_ac4_a_link_without_a_signature_is_refused(): void
    {
        $subscriber = Subscriber::create(['email' => 'ada@example.com']);

        $this->get("/newsletter/unsubscribe/{$subscriber->id}")->assertForbidden();

        $this->assertNull($subscriber->fresh()->unsubscribed_at);
    }

    // AC5
    public function test_ac5_a_link_works_for_seven_days_and_is_refused_after(): void
    {
        $this->travelTo('2026-03-01 09:00:00');
        $ada = Subscriber::create(['email' => 'ada@example.com']);
        $bob = Subscriber::create(['email' => 'bob@example.com']);
        $adaUrl = $ada->unsubscribeUrl();
        $bobUrl = $bob->unsubscribeUrl();

        $this->travelTo('2026-03-07 09:00:00');
        $this->get($adaUrl)->assertOk();

        $this->travelTo('2026-03-09 09:00:00');
        $this->get($bobUrl)->assertForbidden();

        $this->assertNull($bob->fresh()->unsubscribed_at);
    }

    // AC6
    public function test_ac6_a_second_visit_keeps_the_first_unsubscribe_time(): void
    {
        $this->travelTo('2026-03-01 09:00:00');
        $subscriber = Subscriber::create(['email' => 'ada@example.com']);
        $this->get($subscriber->unsubscribeUrl())->assertOk();
        $this->travelTo('2026-03-05 09:00:00');

        $this->get($subscriber->fresh()->unsubscribeUrl())->assertOk();

        $this->assertSame('2026-03-01', $subscriber->fresh()->unsubscribed_at->toDateString());
    }
}
