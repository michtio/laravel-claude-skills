<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

/**
 * Where a project's PHPUnit file is, and the `<env>` and `<server>` elements its
 * `<php>` block holds: read by the PHPUnit planner, which merges its pins into the
 * file, and by the project, which keeps the test database the file pins itself.
 *
 * @author michtio
 */
final class PhpunitFile
{
    // Constants
    // =========================================================================

    /**
     * The PHPUnit files PHPUnit reads, in the order it looks for them.
     */
    public const CANDIDATES = ['phpunit.xml', 'phpunit.xml.dist'];

    // Public Methods
    // =========================================================================

    /**
     * The PHPUnit file of the project, relative to its root: phpunit.xml if it exists,
     * else phpunit.xml.dist if it exists, else the one the setup creates
     * (phpunit.xml for an app, phpunit.xml.dist for a package).
     *
     * @author michtio
     */
    public static function path(Project $project): string
    {
        foreach (self::CANDIDATES as $candidate) {
            if (is_file($project->root.'/'.$candidate)) {
                return $candidate;
            }
        }

        return $project->isPackage() ? 'phpunit.xml.dist' : 'phpunit.xml';
    }

    /**
     * The `<env>` and `<server>` elements inside `<php>`, "tag:NAME" => [value, force];
     * the first of a name wins. Elements inside XML comments do not count.
     *
     * @return array<string, array{0: string, 1: string|null}>
     * @throws SetupException When the content is not well-formed XML.
     * @author michtio
     */
    public static function elements(string $path, string $content): array
    {
        $previous = libxml_use_internal_errors(true);
        $document = simplexml_load_string($content);
        $errors = libxml_get_errors();
        libxml_clear_errors();
        libxml_use_internal_errors($previous);

        if ($document === false) {
            $message = $errors === [] ? 'not well-formed' : trim($errors[0]->message);

            throw new SetupException($path.' is not valid XML ('.$message.'). Fix it by hand and run the setup again; nothing was written.');
        }

        $present = [];

        foreach (['env', 'server'] as $tag) {
            foreach ($document->php->{$tag} ?? [] as $element) {
                $key = $tag.':'.(string) $element['name'];

                if ($key !== $tag.':' && ! isset($present[$key])) {
                    $present[$key] = [(string) $element['value'], isset($element['force']) ? (string) $element['force'] : null];
                }
            }
        }

        return $present;
    }

    /**
     * The elements of the project's PHPUnit file, or none when it does not exist or is
     * not well-formed (the PHPUnit planner refuses that file on its own).
     *
     * @return array<string, array{0: string, 1: string|null}>
     * @author michtio
     */
    public static function read(Project $project): array
    {
        $path = self::path($project);
        $content = PlannedFile::read($project->root, $path);

        if ($content === null) {
            return [];
        }

        try {
            return self::elements($path, $content);
        } catch (SetupException) {
            return [];
        }
    }
}
