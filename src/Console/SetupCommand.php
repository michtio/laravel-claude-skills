<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Console;

use Illuminate\Console\Command;
use Michtio\LaravelClaudeSkills\Profile\Profile;
use Michtio\LaravelClaudeSkills\Profile\ProfileException;
use Michtio\LaravelClaudeSkills\Setup\Advisories;
use Michtio\LaravelClaudeSkills\Setup\BoostCommandsSource;
use Michtio\LaravelClaudeSkills\Setup\ContextLines;
use Michtio\LaravelClaudeSkills\Setup\DdevCliDatabaseSource;
use Michtio\LaravelClaudeSkills\Setup\DdevDatabaseSource;
use Michtio\LaravelClaudeSkills\Setup\FileChange;
use Michtio\LaravelClaudeSkills\Setup\FileWriter;
use Michtio\LaravelClaudeSkills\Setup\GitFiles;
use Michtio\LaravelClaudeSkills\Setup\InstalledPack;
use Michtio\LaravelClaudeSkills\Setup\InstalledSkills;
use Michtio\LaravelClaudeSkills\Setup\KeptFileChecks;
use Michtio\LaravelClaudeSkills\Setup\PackLearnings;
use Michtio\LaravelClaudeSkills\Setup\PathGuard;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Planners\BoostUpdatePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\ComposerScriptPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\CoreOverridePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\CreatedOnceFilePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\DdevDatabasePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\HooksPathPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\LarastanPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\McpPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\MonitoringPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\PackageJsonPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\PhpstanPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\PhpunitPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\Planner;
use Michtio\LaravelClaudeSkills\Setup\Planners\RunnerGuidelinePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\StaticFilePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\TestbenchYamlPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\WorkflowPlanner;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\ReleaseLine;
use Michtio\LaravelClaudeSkills\Setup\Runner;
use Michtio\LaravelClaudeSkills\Setup\SetupException;
use Michtio\LaravelClaudeSkills\Setup\SetupOutput;
use Michtio\LaravelClaudeSkills\Setup\SetupPlan;
use Michtio\LaravelClaudeSkills\Setup\SetupState;
use Michtio\LaravelClaudeSkills\Setup\Streamed;
use Michtio\LaravelClaudeSkills\Setup\WorkbenchImports;
use Symfony\Component\Console\Formatter\OutputFormatter;

/**
 * Brings a Laravel application or Testbench package with Boost to the baseline:
 * plan, then confirm, then apply.
 *
 * It detects the project kind (app, or package: orchestra/testbench plus a
 * workbench/ directory) and the runner (DDEV when .ddev/ exists, else host),
 * prints every file it would create, change or delete as a unified diff, marks
 * files that differ from what it wrote last as "edited by hand", and asks once.
 * A second run on an unchanged project reports "No changes". It never edits
 * CLAUDE.md or any other file Boost generates; it corrects Boost's host-command
 * guidance through Boost's own paths (.ai/guidelines/, .mcp.json).
 *
 * It also isolates the test suite (forced PHPUnit pins, a separate test database
 * with a DDEV post-start hook), sets the one gate command (composer test), writes
 * the commit-msg hook and the secret scan, plans `git config core.hooksPath`, and
 * makes a Testbench package its own skeleton so Boost reads the package's files.
 * Every change, the git setting included, is shown first and confirmed once.
 *
 * It reads the optional profile `.ai/skills-profile.json` (and writes only
 * `laravel.pack_learnings`, when `--pack-learnings=report|off` asks for it, listing the
 * learning queue in `.gitignore` too: PackLearnings): the
 * Laravel options (runner, monitoring, ci and the rest, over their documented
 * defaults, which it states when there is no profile), and the extra setup steps,
 * shown last in the plan and run last, each once (a rerun runs only a new or
 * changed step). An invalid profile is refused before anything is planned.
 *
 * Every run also prints the advisories (Advisories, PhpstanPlanner::shadowNotice())
 * and the suggested `.claude/settings.json`, which it never writes.
 *
 * It also compares the pack skills Boost installed under `.claude/skills/` with the
 * package's copy (InstalledSkills) and names each missing or stale file with
 * `boost:update` in the runner's form, planned as a consented action
 * (BoostUpdatePlanner); it never writes there itself. Every run prints the installed
 * pack version and the commands that move it forward (InstalledPack). With --check in a
 * package it asks BoostCommandsSource for the `boost` commands and says so when there
 * are none.
 *
 * It merges into a project's files and never replaces what the project has (R9,
 * R86): a commit hook and a `.gitleaks.toml` that exist are kept as they are
 * (KeptFileChecks reports a hook that accepts a message that is not a Conventional
 * Commit and a gitleaks config without gitleaks' default rules, and `--check` fails
 * on them); composer.json `scripts.test` keeps its steps and gets only the missing
 * ones; the PHPUnit file keeps its own values, its test database included, except a
 * test database pin that names the development database, which is reported and
 * changed, at the prompt and with --yes. `--yes` never replaces a file of the project's
 * (R87), and on a rerun a yes at the prompt does not either (R133): such a change is left
 * and reported with its diff, unless `--restore=<path>` (repeatable) or `--restore-all`
 * names it, or on a first install `--replace=<path>` (SetupPlan::withoutReplacing()). On a
 * first install a yes at the prompt applies the plan as shown.
 *
 * Exit codes: 0 when done (a --yes run that left a file included), declined at the prompt or nothing to do; 2 when there was
 * a plan but no answer to the prompt (no TTY, -n or end of input) and no --yes,
 * nothing written; 1 with --check when
 * something would change, an installed pack skill is stale, a package's boost namespace has no commands or its workbench holds a doubled import, for an invalid profile, when a step or action fails,
 * and when the project is in a state it refuses to touch.
 *
 * @author michtio
 */
final class SetupCommand extends Command
{
    // Constants
    // =========================================================================

    /**
     * The exit code of a run that had a plan to apply but no answer to the prompt
     * (no TTY, -n or end of input) and no --yes; never a usage error
     * (tests/Profile/FirstInstallSetupTest.php).
     */
    public const NO_TTY = 2;

    /**
     * The DDEV files DDEV reads only when it starts: writing either is followed by
     * a `ddev restart` line.
     */
    private const DDEV_RESTART_FILES = [DdevDatabasePlanner::PATH, GitFiles::GITLEAKS_DOCKERFILE];

    /**
     * Every path the setup reads and writes as its own, checked for symlinks first.
     */
    private const OWNED_PATHS = [
        McpPlanner::PATH,
        RunnerGuidelinePlanner::PATH,
        CoreOverridePlanner::PATH,
        'phpunit.xml',
        'phpunit.xml.dist',
        ComposerScriptPlanner::PATH,
        PackageJsonPlanner::PATH,
        DdevDatabasePlanner::PATH,
        GitFiles::COMMIT_MSG,
        GitFiles::GITLEAKS_CHECK,
        GitFiles::GITLEAKS_CONFIG,
        GitFiles::GITLEAKS_DOCKERFILE,
        TestbenchYamlPlanner::PATH,
        WorkflowPlanner::PATH,
        PhpstanPlanner::PATH,
        ...GitFiles::SKELETON_IGNORES,
        SetupState::PATH,
    ];

    // Properties
    // =========================================================================

    /**
     * The console command signature.
     *
     * @var string
     */
    protected $signature = 'claude-skills:setup
        {--check : Exit 1 when anything would change; never asks, never writes}
        {--yes : Apply without asking; never replaces a project file}
        {--replace=* : On a first install, a path the setup may replace although the project changed it (repeatable); a rerun points to --restore}
        {--restore=* : A path the project changed or deleted that gets the setup\'s version back (repeatable)}
        {--restore-all : Give every file the project changed or deleted the setup\'s version back}
        {--pack-learnings= : report or off: the answer to "Report learnings to the pack?", written as laravel.pack_learnings in .ai/skills-profile.json, with .ai/pack-learnings.jsonl added to .gitignore}
        {--path= : Project root (default: the application base path, or the package root under Testbench)}';

    /**
     * The console command description.
     *
     * @var string
     */
    protected $description = 'Set up Claude Code for this project on top of Laravel Boost (runner, MCP, guidelines, test isolation, gate, hooks)';

    // Public Methods
    // =========================================================================

    /**
     * Plan, show, confirm and apply.
     *
     * @author michtio
     */
    public function handle(): int
    {
        $printout = new SetupOutput($this);
        $root = $this->root();

        if ($root === null) {
            $path = $this->option('path');
            $this->error('The project root does not exist: '.(is_string($path) ? $path : ''));

            return self::FAILURE;
        }

        $packLearnings = $this->option('pack-learnings');

        if ($packLearnings !== null && ! PackLearnings::accepts($packLearnings)) {
            $this->error(OutputFormatter::escape('--pack-learnings takes report or off, not "'.$packLearnings.'". Nothing was written.'));

            return self::FAILURE;
        }

        try {
            $profile = Profile::load($root);
        } catch (ProfileException $exception) {
            $this->error($exception->getMessage());

            return self::FAILURE;
        }

        $options = $profile->effective();
        $runner = $options['runner'] === 'auto' ? null : Runner::from((string) $options['runner']);
        $ddevTestDatabase = $options['test_database'] === 'ddev';
        $project = Project::detect($root, $runner, $ddevTestDatabase);

        if (! $profile->sets('branches')) {
            $profile = $profile->withDefaultBranches(ReleaseLine::defaultBranches($project));
        }

        $this->line('Detected: '.$project->kind->value);
        $this->line('Runner: '.$project->runner->value);
        $printout->profile($profile);
        $packLearningsValue = is_string($packLearnings) ? $packLearnings : $profile->packLearnings();

        if ($packLearningsValue !== null) {
            $this->line('Pack learnings: '.$packLearningsValue);
        }

        if ($ddevTestDatabase && ! $project->usesDdev()) {
            $this->error('laravel.test_database is ddev, but this project does not run on DDEV (no .ddev/ directory, or laravel.runner is host): there is no DDEV database to test on. Set it to auto, or run the project on DDEV. Nothing was written.');

            return self::FAILURE;
        }

        if ($project->ddevTestDatabase) {
            try {
                $project = $project->withDdevDatabase($project->resolveDdevDatabase($this->laravel->make(DdevDatabaseSource::class)));
            } catch (SetupException $exception) {
                $this->error($exception->getMessage());

                return self::FAILURE;
            }
        }

        // An app on DDEV that leaves its database to DDEV's default: CI follows the installed DDEV.
        if (! $project->ddevTestDatabase && $options['ci'] === true && $project->usesDdev() && ! $project->usesMemoryDatabase()
            && is_file($root.'/.ddev/config.yaml')) {
            $read = $project->readAppDdevDatabase($this->laravel->make(DdevDatabaseSource::class));

            if ($read !== null) {
                $project = $project->withDdevDatabase($read);
            } elseif (! $this->namesDdevDatabase($project)) {
                $block = $project->ddevConfig()['database'] ?? null;
                $type = is_array($block) && is_string($block['type'] ?? null) && $block['type'] !== '' ? $block['type'] : null;
                $this->warn($type === null
                    ? 'The installed DDEV could not say which database it runs, and .ddev/config.yaml names no database: the CI workflow uses DDEV\'s documented default, mariadb 11.8. Add a database: block with type and version to .ddev/config.yaml so CI tests the engine you run.'
                    : 'The installed DDEV could not say which '.$type.' version it runs, and .ddev/config.yaml names '.$type.' without a version: the CI workflow uses '.($type === DdevCliDatabaseSource::DDEV_DEFAULT_DATABASE[0] ? 'DDEV\'s documented default, '.$type.' '.DdevCliDatabaseSource::DDEV_DEFAULT_DATABASE[1] : 'the image\'s default version').'. Add version: to the database: block in .ddev/config.yaml so CI tests the version you run.');
            }
        }

        $phpstan = new PhpstanPlanner((int) $options['phpstan_level'], $profile->sets('phpstan_level'));

        try {
            PathGuard::assertAllSafe($root, self::OWNED_PATHS);

            // tests/Pest.php may be created in a Pest package; CLAUDE.md may be created, never written once it exists.
            if ($project->isPackage() && $project->requires('pestphp/pest')) {
                PathGuard::assertSafe($root, CreatedOnceFilePlanner::PEST);
            }

            PathGuard::assertLinkInside($root, CreatedOnceFilePlanner::CLAUDE_MD);
            PathGuard::assertLinkInside($root, CreatedOnceFilePlanner::BOOST_JSON);
            $plan = SetupPlan::build(
                $project,
                [...$this->planners($profile), $phpstan],
                [new HooksPathPlanner(), new MonitoringPlanner((string) $options['monitoring']), new LarastanPlanner($phpstan), new BoostUpdatePlanner()],
                $profile->steps(),
                $profile->setupSkip(),
            );

            if (is_string($packLearnings)) {
                PathGuard::assertAllSafe($root, PackLearnings::PATHS);
                $learningChanges = [];

                // laravel.setup_skip covers every write path, this option's too (R133).
                foreach (PackLearnings::changes($root, $packLearnings) as $change) {
                    if (in_array($change->path, $profile->setupSkip(), true)) {
                        $this->warn(OutputFormatter::escape('laravel.setup_skip names '.$change->path.', so --pack-learnings leaves it: '.($change->path === PackLearnings::GITIGNORE
                            ? 'add '.PackLearnings::QUEUE.' to it yourself.'
                            : 'set laravel.pack_learnings to '.$packLearnings.' in it yourself.')));

                        continue;
                    }

                    $learningChanges[] = $change;
                }

                $plan = $plan->withChanges($learningChanges);
            }

            $phpstanNotice = $phpstan->notice($project);
            $pestNotice = $phpstan->pestNotice($project);
            $shadowNotice = $phpstan->shadowNotice($project);
        } catch (SetupException $exception) {
            $this->error($exception->getMessage());

            return self::FAILURE;
        }

        foreach ($plan->notices as $notice) {
            $this->warn($notice);
        }

        if ($phpstanNotice !== null) {
            $this->line($phpstanNotice);
        }

        if ($pestNotice !== null) {
            $this->line(OutputFormatter::escape($pestNotice));
        }

        if ($shadowNotice !== null) {
            $this->warn($shadowNotice);
        }

        foreach (Advisories::lines($project, $options['ci'] === true, array_column($profile->ciSiblings(), 'path')) as $advisory) {
            $this->warn(OutputFormatter::escape($advisory));
        }

        $packLine = InstalledPack::line($project);

        if ($packLine !== null) {
            $this->line(OutputFormatter::escape($packLine));
        }

        $staleSkills = InstalledSkills::stale($root);

        foreach (InstalledSkills::lines($project, $staleSkills) as $line) {
            $this->warn(OutputFormatter::escape($line));
        }

        /** @var BoostCommandsSource $boostCommands */
        $boostCommands = $this->laravel->make(BoostCommandsSource::class);
        // Only --check reads the command list: it boots Testbench in a child process.
        $noBoostCommands = $this->option('check') && $project->isPackage() && $boostCommands->read($root) === [];

        if ($noBoostCommands) {
            $this->warn(OutputFormatter::escape(sprintf(
                'Boost registered no commands here: `%s list boost` finds no commands in the boost namespace. Boost runs only when app.debug is true as Testbench boots (the APP_DEBUG=true prefix of the runner form) and laravel/boost is installed; a BOOST_ENABLED false in testbench.yaml turns it off.',
                $project->artisan(),
            )));
        }

        $doubledImports = $project->isPackage() ? WorkbenchImports::doubled($root) : [];

        foreach (WorkbenchImports::lines($doubledImports) as $line) {
            $this->warn(OutputFormatter::escape($line));
        }

        $failsCheck = $staleSkills !== [] || $noBoostCommands || $doubledImports !== [];
        $phpunitPlanner = new PhpunitPlanner();
        $pinNotice = $phpunitPlanner->notice($project);

        // A skipped PHPUnit file is never planned, so the pin is not changed: say so, and fail --check (R133, R86).
        if ($pinNotice !== null && in_array($phpunitPlanner->path($project), $profile->setupSkip(), true)) {
            $pinNotice = $phpunitPlanner->path($project).' pins DB_DATABASE to the development database, and laravel.setup_skip names '.$phpunitPlanner->path($project).', so the setup leaves that pin: a suite that refreshes the database would wipe it. Change the pin yourself, or take the file out of laravel.setup_skip.';
            $failsCheck = true;
        }

        if ($pinNotice !== null) {
            $this->warn(OutputFormatter::escape($pinNotice));
        }

        foreach (KeptFileChecks::reports($root) as $report) {
            $this->warn(OutputFormatter::escape($report['line']));
            $failsCheck = $failsCheck || $report['fails'];
        }

        if (CreatedOnceFilePlanner::claudeMd()->creates($project) && file_exists($root.'/AGENTS.md')) {
            $this->warn('AGENTS.md exists but CLAUDE.md does not: the setup creates an empty CLAUDE.md, so Boost writes its guidelines there and Claude Code reads them. AGENTS.md is left alone.');
        }

        $databaseNotice = (new DdevDatabasePlanner())->notice($project);

        if ($databaseNotice !== null) {
            $this->warn(OutputFormatter::escape($databaseNotice));
        }

        foreach (ContextLines::lines($project) as $line) {
            $this->line(OutputFormatter::escape($line));
        }

        $printout->agentsInstall($root);
        $printout->suggestedSettings($project);
        $left = [];

        // On a rerun a yes at the prompt applies the same plan as --yes (R133): the project's changed and deleted files are left.
        if (! $this->option('check') && ($this->option('yes') || $plan->rerun)) {
            [$plan, $left] = $this->withoutReplacing($root, $plan, $profile->setupSkip());
        }

        foreach ($left as $change) {
            $printout->change($change);
            $this->warn(OutputFormatter::escape($change->before === null
                ? 'Left as it is: '.$change->path.' stays deleted, the project\'s choice. The setup never re-creates a file of yours, at the prompt or under --yes; rerun with --restore='.$change->path.' to get the setup\'s version back.'
                : 'Left as it is: '.$change->path.'. The setup never replaces a file of yours, at the prompt or under --yes; rerun with --restore='.$change->path.' to get the setup\'s version back.'));
        }

        if ($plan->isEmpty()) {
            $this->info($left === [] ? 'No changes.' : 'No other changes.');

            // A stale installed skill, an empty boost namespace or a doubled workbench import fails --check: this setup fixes none.
            return $this->option('check') && $failsCheck ? self::FAILURE : self::SUCCESS;
        }

        foreach ($plan->changes as $change) {
            $printout->change($change);
        }

        foreach ($plan->actions as $action) {
            $this->newLine();
            $this->commandLine('Run: ', $action->line);
        }

        foreach ($plan->steps as $step) {
            $this->newLine();
            $this->line(OutputFormatter::escape('Extra step: '.$step['name']));
            $this->commandLine('Run: ', $step['command']);
        }

        // The state file only records the others: it counts when it is the one change.
        $files = array_filter($plan->changes, static fn (FileChange $change): bool => $change->path !== SetupState::PATH);
        $count = max(1, count($files) + count($plan->actions) + count($plan->steps));
        $summary = $count === 1 ? '1 change planned.' : $count.' changes planned.';

        if ($this->option('check')) {
            $this->line($summary.' Run claude-skills:setup to apply.');

            return self::FAILURE;
        }

        if (! $this->option('yes') && ! $this->confirm('Apply these changes?', false)) {
            // The prompt found no answer (no TTY, or -n): a declined plan there is an error, not a choice.
            if (! $this->input->isInteractive()) {
                $this->error('Nothing written: no answer to the prompt (no TTY, -n or end of input). Rerun with --yes to apply it.');

                return self::NO_TTY;
            }

            $this->line('Nothing written.');

            return self::SUCCESS;
        }

        return $this->applyPlan($root, $plan) ? self::SUCCESS : self::FAILURE;
    }

    // Private Methods
    // =========================================================================

    /**
     * The plan a run applies and the changes it leaves (SetupPlan::withoutReplacing()):
     * under --yes, and on a rerun at the prompt too (R133), after a line for each --restore or --replace
     * path that names no change this run would hold back. `--restore` writes the setup's
     * version of a file the project changed or deleted; `--restore-all` of every one.
     * `--replace` replaces a changed file on a first install only: on a rerun the file is the
     * project's, so it writes nothing and points to `--restore`, and it never re-creates a
     * deleted file.
     *
     * @param list<string> $skip The paths of `laravel.setup_skip`.
     * @return array{0: SetupPlan, 1: list<FileChange>}
     * @author michtio
     */
    private function withoutReplacing(string $root, SetupPlan $plan, array $skip): array
    {
        $paths = static fn (mixed $option): array => array_values(array_unique(array_map(
            static fn (mixed $path): string => (string) preg_replace('#^(\./)+#', '', trim((string) $path)),
            (array) $option,
        )));
        $restore = $paths($this->option('restore'));
        $replaceOnly = array_values(array_diff($paths($this->option('replace')), $restore));
        $held = array_map(
            static fn (FileChange $change): string => $change->path,
            array_filter($plan->changes, static fn (FileChange $change): bool => $change->handEdited),
        );
        $deleted = array_map(
            static fn (FileChange $change): string => $change->path,
            array_filter($plan->changes, static fn (FileChange $change): bool => $change->handEdited && $change->before === null),
        );

        foreach ([...$restore, ...$replaceOnly] as $path) {
            if (in_array($path, $held, true)) {
                continue;
            }

            $option = (in_array($path, $restore, true) ? '--restore=' : '--replace=').$path;
            $this->warn(OutputFormatter::escape(match (true) {
                in_array($path, [GitFiles::COMMIT_MSG, GitFiles::GITLEAKS_CONFIG], true) => $option.': the setup never rewrites that file, so the option changes nothing for it. Delete the file and run the setup again with --yes --restore='.$path.' to get the setup\'s version.',
                in_array($path, $skip, true) => $option.': laravel.setup_skip names that path, so the setup never writes it and the option changes nothing for it.',
                in_array($path, $restore, true) && ! in_array($path, $plan->owned, true) => $option.': the setup does not own that path, so the option changes nothing for it.',
                default => $option.': the setup does not replace that file in this run, so the option changes nothing for it.',
            }));
        }

        $replace = $restore;

        foreach (array_intersect($replaceOnly, $held) as $path) {
            if (in_array($path, $deleted, true)) {
                $this->warn(OutputFormatter::escape('--replace='.$path.': the project deleted that file, and --replace never creates a deleted file again; rerun with --yes --restore='.$path.' to get the setup\'s version back.'));
            } elseif ($plan->rerun) {
                $this->warn(OutputFormatter::escape('--replace='.$path.': the setup ran here before, so a file the project changed is the project\'s and --replace writes nothing on a rerun; rerun with --restore='.$path.' to get the setup\'s version back.'));
            } else {
                $replace[] = $path;
            }
        }

        return $plan->withoutReplacing($replace, PlannedFile::read($root, SetupState::PATH), (bool) $this->option('restore-all'), $restore);
    }

    /**
     * Whether `.ddev/config.yaml` names the database in full (type and version).
     *
     * @author michtio
     */
    private function namesDdevDatabase(Project $project): bool
    {
        $block = $project->ddevConfig()['database'] ?? null;
        $version = is_array($block) ? ($block['version'] ?? null) : null;

        return is_array($block) && is_string($block['type'] ?? null) && $block['type'] !== ''
            && (is_string($version) || is_int($version) || is_float($version)) && (string) $version !== '';
    }

    /**
     * The planners, one per concern, in the order their changes are shown.
     *
     * @return list<Planner>
     * @author michtio
     */
    private function planners(Profile $profile): array
    {
        $options = $profile->effective();
        $testPins = is_array($options['test_pins']) ? array_map('strval', $options['test_pins']) : [];
        $planners = [
            CreatedOnceFilePlanner::claudeMd(),
            CreatedOnceFilePlanner::boostJson(),
            new McpPlanner(),
            new RunnerGuidelinePlanner(),
            new CoreOverridePlanner(),
            new PhpunitPlanner($testPins),
            new ComposerScriptPlanner(),
            new PackageJsonPlanner(),
            new DdevDatabasePlanner(),
            new StaticFilePlanner(GitFiles::COMMIT_MSG, GitFiles::commitMsg(), true, keepExisting: true),
            new StaticFilePlanner(GitFiles::GITLEAKS_CHECK, static fn (Project $project): string => GitFiles::gitleaksCheck($project->usesDdev()), true),
            new StaticFilePlanner(GitFiles::GITLEAKS_CONFIG, GitFiles::gitleaksConfig(), keepExisting: true),
            new StaticFilePlanner(GitFiles::GITLEAKS_DOCKERFILE, GitFiles::gitleaksDockerfile(), false, static fn (Project $project): bool => $project->usesDdev()),
            new TestbenchYamlPlanner(),
        ];

        foreach (GitFiles::SKELETON_IGNORES as $path) {
            $planners[] = new StaticFilePlanner($path, GitFiles::IGNORE_ALL, false, static fn (Project $project): bool => $project->isPackage());
        }

        $planners[] = CreatedOnceFilePlanner::pest();
        $planners[] = new WorkflowPlanner(
            $options['ci'] === true,
            is_array($options['php_matrix']) ? array_values(array_map('strval', $options['php_matrix'])) : 'auto',
            $profile->ciServices(),
            $profile->branches(),
            $options['ci_composer_auth'] === true,
            $profile->ciExtensions(),
            $profile->ciSiblings(),
        );

        return $planners;
    }

    /**
     * The project root: --path, else the package root under the Testbench CLI, else base_path().
     *
     * @author michtio
     */
    private function root(): ?string
    {
        $path = $this->option('path');

        if (! is_string($path) || $path === '') {
            $working = defined('TESTBENCH_WORKING_PATH') ? constant('TESTBENCH_WORKING_PATH') : null;
            $path = is_string($working) ? $working : base_path();
        }

        $real = realpath($path);

        return $real !== false && is_dir($real) ? $real : null;
    }

    /**
     * Apply the file changes in order, then the actions, then the state file for the
     * files actually written, then the profile's extra steps, and finally the state
     * again with the steps that ran. Each file is checked again right before it is
     * written (no symlink, unchanged since the plan); the first refusal or failure
     * stops the run, and what was written stays written and recorded.
     *
     * @author michtio
     */
    private function applyPlan(string $root, SetupPlan $plan): bool
    {
        $written = [];
        $actionsRun = 0;
        $stateChange = null;
        $failure = null;

        foreach ($plan->changes as $change) {
            if ($change->path === SetupState::PATH) {
                $stateChange = $change;

                continue;
            }

            $failure = FileWriter::refusal($root, $change);

            if ($failure === null && ! $this->apply($root, $change)) {
                $failure = 'Could not write '.$change->path.'.';
            }

            if ($failure !== null) {
                break;
            }

            $written[] = $change->path;
        }

        if ($failure === null) {
            foreach ($plan->actions as $action) {
                if (! $action->stillValid()) {
                    $failure = 'The situation changed since the plan was shown; `'.$action->line.'` was not run.';

                    break;
                }

                if (! $action->run($this->rawWriter())) {
                    $failure = '`'.$action->line.'` failed.';

                    break;
                }

                $this->commandLine('Ran ', $action->line);
                $actionsRun++;
            }
        }

        // The state records only what was written, so it is written even after a refusal.
        $stateBefore = $stateChange !== null ? $stateChange->before : PlannedFile::read($root, SetupState::PATH);
        [$stateWritten, $stateFailure] = $this->writeState($root, $stateBefore, $plan->stateAfter($written));
        $failure ??= $stateFailure;
        $ran = [];
        $stepFailed = false;

        if ($failure === null && $plan->steps !== []) {
            foreach ($plan->steps as $step) {
                if (! $this->runStep($root, $step['command'])) {
                    $failure = '`'.$step['command'].'` failed. Later steps were not run; it is planned again on the next run.';
                    $stepFailed = true;

                    break;
                }

                $this->commandLine('Ran ', $step['command']);
                $ran[] = $step;
            }

            if ($ran !== []) {
                [$stepsRecorded, $stateFailure] = $this->writeState($root, PlannedFile::read($root, SetupState::PATH), $plan->stateAfter($written, $ran));
                $stateWritten = $stateWritten || $stepsRecorded;
                $failure ??= $stateFailure;
            }
        }

        if ($failure !== null) {
            $this->error(OutputFormatter::escape($stepFailed ? $failure : $failure.' Nothing further was written.'));

            return false;
        }

        // Counted as the plan counts: the state file only when it is the one change
        // (S9d1OutputTest "counts the same changes", S9bOutputTest "1 change planned.").
        $count = count($written) + $actionsRun + count($ran);
        $count = $count === 0 && $stateWritten ? 1 : $count;
        $this->info('Applied: '.($count === 1 ? '1 change' : $count.' changes').'.');

        if (array_intersect($written, self::DDEV_RESTART_FILES) !== []) {
            $this->line('Run ddev restart once: DDEV reads the new DDEV files only when it starts.');
        }

        return true;
    }

    /**
     * Print a command after its prefix (`Run: `, `Ran `). A multi-line command reads
     * as one block: each continuation line is indented under the first.
     *
     * @author michtio
     */
    private function commandLine(string $prefix, string $command): void
    {
        $lines = preg_split('/\R/', $command) ?: [$command];
        $this->line(OutputFormatter::escape($prefix.array_shift($lines)));

        foreach ($lines as $line) {
            $this->line(OutputFormatter::escape(str_repeat(' ', strlen($prefix)).$line));
        }
    }

    /**
     * A writer that passes a process's output (stdout and stderr) to the console as is.
     *
     * @return \Closure(string): void
     * @author michtio
     */
    private function rawWriter(): \Closure
    {
        return function (string $buffer): void {
            $this->output->write($buffer, false, \Symfony\Component\Console\Output\OutputInterface::OUTPUT_RAW);
        };
    }

    /**
     * Write the state file when its content changes: [whether it was written, the
     * failure or null].
     *
     * @return array{0: bool, 1: string|null}
     * @author michtio
     */
    private function writeState(string $root, ?string $before, string $state): array
    {
        $change = new FileChange(SetupState::PATH, $before, $state);
        $refusal = FileWriter::refusal($root, $change);

        if ($refusal !== null) {
            return [false, $refusal];
        }

        if ($before !== null && SetupPlan::normalise($before) === SetupPlan::normalise($state)) {
            return [false, null];
        }

        return $this->apply($root, $change) ? [true, null] : [false, 'Could not write '.SetupState::PATH.'.'];
    }

    /**
     * Run one extra step as `sh -c <command>` in the project root, its output passed
     * through; false when it exits non-zero or cannot start.
     *
     * @author michtio
     */
    private function runStep(string $root, string $command): bool
    {
        return Streamed::run(['sh', '-c', $command], $root, $this->rawWriter());
    }

    /**
     * Write or delete one file and print what was done; false when the filesystem refused.
     *
     * @author michtio
     */
    private function apply(string $root, FileChange $change): bool
    {
        if (! FileWriter::write($root, $change)) {
            return false;
        }

        $verb = match (true) {
            $change->after === null => 'Deleted',
            $change->before === null => 'Created',
            default => 'Updated',
        };
        $this->line($verb.' '.$change->path);

        return true;
    }
}
