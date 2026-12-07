# Hello (no isolation)

The isolated-app fixture with two changes: `phpunit.xml` pins no test database (no forced `DB_DATABASE`), so the suite is not isolated and a gated build must use the builder-written flow; and `tests/Pest.php` applies no database-wiping trait, so the builder goes on (it stops before the first run only when the tests wipe the database) and its hand-back carries `suite not isolated: tests ran against the configured DB` under Open. `vendor/bin/pest` is the same sh stand-in; see `CLAUDE.md`.
