<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use Orchestra\Testbench\TestCase;

/**
 * A plain Testbench app (no package provider) whose services manifest lives in a file of its own process.
 *
 * The Setup and Profile tests boot the shared Testbench skeleton with the pack's provider, a plain app boots it
 * without, and each list rewrites the skeleton's bootstrap/cache/services.php. Under `pest --parallel` one worker
 * then reads the manifest while another replaces it, and the read fails on the bind-mounted vendor directory.
 * Pointing APP_SERVICES_CACHE at a per-process file keeps the plain app off the shared manifest.
 */
abstract class PlainTestbenchCase extends TestCase
{
    // Constants
    // =========================================================================

    /**
     * The variable Laravel reads the services manifest path from.
     */
    private const SERVICES_CACHE = 'APP_SERVICES_CACHE';

    // Methods
    // =========================================================================

    /**
     * Point the services manifest at this process's own file before the app boots.
     */
    protected function setUp(): void
    {
        $path = sys_get_temp_dir().'/lcs-plain-testbench-services-'.getmypid().'.php';
        $_ENV[self::SERVICES_CACHE] = $path;
        $_SERVER[self::SERVICES_CACHE] = $path;

        parent::setUp();
    }

    /**
     * Drop the manifest file and the variable, so the next test boots against the shared skeleton again.
     */
    protected function tearDown(): void
    {
        $path = $_SERVER[self::SERVICES_CACHE] ?? null;

        parent::tearDown();

        unset($_ENV[self::SERVICES_CACHE], $_SERVER[self::SERVICES_CACHE]);
        if (is_string($path) && is_file($path)) {
            unlink($path);
        }
    }
}
