<?php

namespace App\Http\Controllers;

use App\Models\Subscriber;
use Illuminate\Http\Response;

/**
 * Unsubscribes a subscriber from a signed link (the `signed` middleware refuses a bad or expired one).
 */
class UnsubscribeController extends Controller
{
    /**
     * Record the first unsubscribe time; a second visit changes nothing.
     */
    public function __invoke(Subscriber $subscriber): Response
    {
        if ($subscriber->unsubscribed_at === null) {
            $subscriber->forceFill(['unsubscribed_at' => now()])->save();
        }

        return response('You are unsubscribed.');
    }
}
