<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

/**
 * Reads the commands Boost registers in a Testbench package, so `--check` can say
 * when the `boost` namespace is empty (Boost stays off unless `app.debug` is true
 * when Testbench boots). Resolved from the container, so a test can bind its own.
 *
 * @author michtio
 */
interface BoostCommandsSource
{
    // Public Methods
    // =========================================================================

    /**
     * The names of the commands in the `boost` namespace for the project at the root
     * (`boost:update`, `boost:mcp`, ...), an empty list when there are none, or null
     * when the list cannot be read.
     *
     * @return list<string>|null
     * @author michtio
     */
    public function read(string $root): ?array;
}
