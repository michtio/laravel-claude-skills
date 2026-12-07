<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use stdClass;

/**
 * Reads and writes the JSON files the setup edits in part (.mcp.json, composer.json)
 * without disturbing the rest: objects stay objects (so `{}` survives a rewrite),
 * key order is kept, and output keeps the file's indentation, line ending (LF or
 * CRLF) and UTF-8 byte order mark, with slashes and Unicode unescaped, as Composer
 * and Boost write them.
 *
 * @author michtio
 */
final class JsonFile
{
    // Constants
    // =========================================================================

    /**
     * The UTF-8 byte order mark.
     */
    private const BOM = "\xEF\xBB\xBF";

    // Public Methods
    // =========================================================================

    /**
     * Decode a JSON object into stdClass objects; empty or absent content is an empty object.
     *
     * @throws SetupException When the content is not valid JSON or not an object.
     * @author michtio
     */
    public static function decode(string $path, ?string $content): stdClass
    {
        if ($content === null || trim($content) === '') {
            return new stdClass();
        }

        $data = json_decode(self::withoutBom($content));

        if (json_last_error() !== JSON_ERROR_NONE) {
            throw new SetupException($path.' is not valid JSON ('.json_last_error_msg().'). Fix it by hand and run the setup again; nothing was written.');
        }

        if (! $data instanceof stdClass) {
            throw new SetupException($path.' is not a JSON object. Fix it by hand and run the setup again; nothing was written.');
        }

        return $data;
    }

    /**
     * Encode an object, pretty printed in the indentation of the existing content (four spaces by
     * default), with its line ending (CRLF stays CRLF, else LF) and its byte order mark, if any.
     *
     * @author michtio
     */
    public static function encode(stdClass $data, ?string $existing): string
    {
        $indent = self::indentation($existing);
        $json = (string) json_encode($data, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);

        if ($indent !== '    ') {
            $json = (string) preg_replace_callback(
                '/^(?: {4})+/m',
                static fn (array $match): string => str_repeat($indent, intdiv(strlen($match[0]), 4)),
                $json,
            );
        }

        $json .= "\n";

        if ($existing !== null && str_contains($existing, "\r\n")) {
            $json = str_replace("\n", "\r\n", $json);
        }

        return ($existing !== null && str_starts_with($existing, self::BOM) ? self::BOM : '').$json;
    }

    /**
     * The content without a leading UTF-8 byte order mark, which `json_decode` rejects.
     *
     * @author michtio
     */
    public static function withoutBom(string $content): string
    {
        return str_starts_with($content, self::BOM) ? substr($content, strlen(self::BOM)) : $content;
    }

    /**
     * A decoded value as plain arrays, for comparisons and fingerprints.
     *
     * @author michtio
     */
    public static function toArray(mixed $value): mixed
    {
        return json_decode((string) json_encode($value), true);
    }

    /**
     * Fingerprint of a JSON value.
     *
     * @author michtio
     */
    public static function fingerprint(mixed $value): string
    {
        return SetupState::fingerprint((string) json_encode($value, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
    }

    // Private Methods
    // =========================================================================

    /**
     * The indentation unit of existing JSON (its first indented line), four spaces by default.
     *
     * @author michtio
     */
    private static function indentation(?string $content): string
    {
        if ($content !== null && preg_match('/^([ \t]+)"/m', str_replace("\r\n", "\n", $content), $match) === 1) {
            return $match[1];
        }

        return '    ';
    }
}
