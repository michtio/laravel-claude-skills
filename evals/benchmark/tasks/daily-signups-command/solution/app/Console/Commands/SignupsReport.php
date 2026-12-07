<?php

namespace App\Console\Commands;

use App\Models\User;
use Illuminate\Console\Command;
use Illuminate\Support\Carbon;

/**
 * Prints how many users signed up on one calendar day (yesterday by default).
 */
class SignupsReport extends Command
{
    /**
     * @var string
     */
    protected $signature = 'reports:signups {date? : The day to report, as Y-m-d (default: yesterday)}';

    /**
     * @var string
     */
    protected $description = 'Report the number of users created on one day';

    /**
     * Count the users created between the start and the end of the day.
     */
    public function handle(): int
    {
        $value = $this->argument('date');
        $day = $value === null ? Carbon::yesterday() : $this->parse((string) $value);

        if ($day === null) {
            $this->error("Invalid date: {$value}");

            return self::FAILURE;
        }

        $count = User::query()
            ->whereBetween('created_at', [$day->copy()->startOfDay(), $day->copy()->endOfDay()])
            ->count();

        $this->line("Signups on {$day->toDateString()}: {$count}");

        return self::SUCCESS;
    }

    /**
     * A strict Y-m-d date, or null: 2026-02-30 does not roll over into March.
     */
    private function parse(string $value): ?Carbon
    {
        if (! preg_match('/^\d{4}-\d{2}-\d{2}$/', $value)) {
            return null;
        }

        $day = Carbon::createFromFormat('!Y-m-d', $value);

        return $day !== null && $day->format('Y-m-d') === $value ? $day : null;
    }
}
