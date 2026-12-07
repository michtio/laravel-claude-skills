<?php

namespace App\Http\Controllers;

use App\Models\PaymentEvent;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

/**
 * Stores payment provider deliveries once: a retry of the same event is acknowledged, never stored again.
 */
class PaymentWebhookController extends Controller
{
    /**
     * createOrFirst inserts first and falls back to the existing row on the unique event_id violation,
     * so two concurrent deliveries of one event cannot both insert.
     */
    public function __invoke(Request $request): JsonResponse
    {
        $data = $request->validate([
            'id' => ['required', 'string', 'max:255'],
            'type' => ['required', 'string', 'max:255'],
            'amount' => ['required', 'integer'],
        ]);

        $event = PaymentEvent::createOrFirst(
            ['event_id' => $data['id']],
            ['type' => $data['type'], 'amount' => $data['amount']],
        );

        return response()->json(['status' => $event->wasRecentlyCreated ? 'stored' : 'duplicate']);
    }
}
