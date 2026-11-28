<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Fillable;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\MassPrunable;
use Illuminate\Database\Eloquent\Model;

/**
 * One login, with the IP address it came from. Kept for 90 days, then pruned (personal data).
 */
#[Fillable(['user_id', 'ip_address'])]
class LoginRecord extends Model
{
    use MassPrunable;

    /**
     * The records model:prune deletes: older than 90 days, in one query per chunk, no model events.
     *
     * @return Builder<static>
     */
    public function prunable(): Builder
    {
        return static::query()->where('created_at', '<', now()->subDays(90));
    }
}
