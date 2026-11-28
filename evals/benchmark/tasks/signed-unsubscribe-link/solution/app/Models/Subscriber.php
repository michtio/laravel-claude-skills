<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Fillable;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Support\Facades\URL;

/**
 * A newsletter subscriber.
 *
 * @property \Illuminate\Support\Carbon|null $unsubscribed_at
 */
#[Fillable(['email'])]
class Subscriber extends Model
{
    /**
     * A signed link that unsubscribes this subscriber, valid for 7 days.
     */
    public function unsubscribeUrl(): string
    {
        return URL::temporarySignedRoute('newsletter.unsubscribe', now()->addDays(7), ['subscriber' => $this]);
    }

    /**
     * @return array<string, string>
     */
    protected function casts(): array
    {
        return [
            'unsubscribed_at' => 'datetime',
        ];
    }
}
