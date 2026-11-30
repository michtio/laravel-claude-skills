"""Five pitfalls from two packages' S4, S5 and S15b rounds.

A "once per request" cache kept in a property of an action a controller receives through its constructor outlived the
request: the route keeps its controller instance, so a second request in the same app (a test, Octane) reused the
first one's cached answer. A per-engine configuration with forced `<env>` DB pins ran green against DDEV's own MySQL:
the DDEV web container exports `DB_HOST`, `DB_PORT`, `DB_USERNAME` and `DB_PASSWORD`, Laravel's env repository reads
`$_SERVER` first, and only a server-side counter (`Com_insert`, 0) showed it; a config pointing at a nonexistent host
passed too. A lookup that must not trust a read replica was fixed by an opt-in `useWritePdo()` on the one deciding
query, so every other caller keeps the replica; the snapshot-PDO replica double made it deterministic. A dependency's
provider registered `Route::bind('passkey', ...)` app-wide, so a route parameter of that name resolved another
member's model and answered 404 for an unknown id. laravel/passkeys ships no test helpers or fixtures and Testbench
discovers no package, so the consumer's set-up registers its provider and `passkeys.user_handle_secret`.

Requirement R69 (AC134 to AC138); R1 and R2 for each item. Gaps rows 436, 442, 443, 445 and 446.
Contract: tests/S12o/CONTRACT.md, section 2.

Each pitfall counts when the first line over the laravel-pitfalls references in file order naming its leading
patterns carries it; the reference keeps its Gap line and its section of the git-ignored
internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists). The security items (AC134,
AC136, AC137) pin their decision as phrases: the condition, the default branch and the refusal (`never`).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_request_caches_engine_proofs_write_pdo_and_route_bindings.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402


class PerRequestCachesLiveOnTheRequest(unittest.TestCase):
    """R69, AC134 (row 436): a per-request cache lives on the request or a scoped binding, never a controller property."""

    def test_a_per_request_cache_never_lives_in_a_property_the_routes_controller_keeps(self):
        line = pitfall(self, 436, r"per-request", r"\bcontroller",
                       label="a per-request cache in a property of a controller (or of what its constructor receives) "
                             "outlives the request: keep it on $request->attributes or in a scoped binding")
        self.assertRegex(line, r"\$request->attributes", "the request's attributes bag holds the cache")
        self.assertRegex(line, r"(?i)\bscoped\b", "or a scoped binding")
        self.assertRegex(line, r"(?i)\bconstructor\b|\binjected\b", "what a controller receives through its constructor")
        self.assertRegex(line, r"(?i)\broute\b[^.;]{0,60}\bkeeps\b[^.;]{0,40}\binstance\b",
                         "why: the route keeps its controller instance")
        self.assertRegex(line, r"Octane", "the long-lived worker where it bites outside tests")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal: never in such a property")
        self.assertRegex(line, r"(?i)\bsecond request\b", "the red test: a second request in the same app")


class PerEngineRunsProveTheirEngine(unittest.TestCase):
    """R69, AC135 (row 442): a per-engine run counts only after it proves it reached its engine."""

    def test_a_per_engine_run_proves_its_engine_before_its_result_counts(self):
        line = pitfall(self, 442, r"nonexistent", r"\bhost\b",
                       label="a per-engine run proves it reached its engine: the four DDEV DB variables as <server> "
                             "entries, then a nonexistent-host copy must fail or a server-side counter must move")
        self.assertRegex(line, r"DDEV", "the DDEV web container exports the DB variables")
        self.assertRegex(line, r"\$_SERVER", "why: Laravel's env repository reads $_SERVER first")
        self.assertRegex(line, r"DB_HOST", "DB_HOST is one of the exported variables")
        self.assertRegex(line, r"DB_USERNAME|DB_PASSWORD", "and the credentials")
        self.assertRegex(line, r"<server", "pinned as <server> entries too")
        self.assertRegex(line, r"(?i)\bfails?\b", "the nonexistent-host copy must fail")
        self.assertRegex(line, r"(?i)\bcounter\b|Com_insert", "or a server-side counter must move")
        self.assertRegex(line, r"(?i)\bbefore\b[^.;]{0,40}\bcounts?\b|\bproves nothing\b",
                         "the result counts only after the proof")


class TheDecidingQueryReadsThePrimary(unittest.TestCase):
    """R69, AC136 (row 443): an opt-in useWritePdo() on the deciding query, never a transaction or sticky."""

    def test_only_the_deciding_query_opts_into_the_write_pdo(self):
        line = pitfall(self, 443, r"useWritePdo\(\)", r"opt-in",
                       label="a shared lookup that decides an outcome after a write elsewhere: an opt-in useWritePdo() "
                             "on the deciding query, never a transaction around it or sticky")
        self.assertRegex(line, r"(?i)\bdeciding\b", "the condition: the one query that decides")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal of the broad fixes")
        self.assertRegex(line, r"(?i)\btransaction\b", "a transaction around the lookup is not the fix")
        self.assertRegex(line, r"\bsticky\b", "nor sticky on the connection")
        self.assertRegex(line, r"(?i)\b(every|all) other callers?\b|\bother callers\b",
                         "the default branch: every other caller keeps reading the replica")
        self.assertRegex(line, r"(?i)\breplica\b", "the replica the other callers keep")
        self.assertRegex(line, r"(?i)\bsnapshot\b|setReadPdo\(\)", "the snapshot-PDO replica double")
        self.assertRegex(line, r"(?i)\bred\b", "is its red test")


class RouteParameterNamesADependencyBinds(unittest.TestCase):
    """R69, AC137 (row 445): never reuse a route parameter name a dependency binds when the id must be scoped."""

    def test_a_route_parameter_name_is_checked_against_the_providers_bindings(self):
        line = pitfall(self, 445, r"Route::bind\(", r"\bparameter",
                       label="a dependency's provider binds a route parameter name app-wide: grep the providers for "
                             "Route::bind( and Route::model( before naming one, never reuse a bound name")
        self.assertRegex(line, r"Route::model", "Route::model binds a name the same way")
        self.assertRegex(line, r"(?i)\bproviders?\b", "registered by the dependency's provider")
        self.assertRegex(line, r"(?i)\bgrep\b", "grep the installed packages' providers first")
        self.assertRegex(line, r"(?i)\b(every|all) routes?\b|\bapp-wide\b|\bglobally\b",
                         "the binding applies to every route of the app")
        self.assertRegex(line, r"404", "the symptom: 404 for an unknown id")
        self.assertRegex(line, r"(?i)\bscoped\b|\bsame for any\b|\banswered (the )?same\b",
                         "the condition: the id must be scoped, or answered the same for any value")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal: never reuse such a name")


class PasskeysGatesBringTheirOwnSetUp(unittest.TestCase):
    """R69, AC138 (row 446): laravel/passkeys ships no fixtures; a consumer's gate registers its provider in set-up."""

    def test_a_passkeys_consumer_registers_the_provider_and_secret_in_set_up(self):
        line = pitfall(self, 446, r"passkeys", r"\bfixtures\b|\btest helpers\b",
                       label="laravel/passkeys ships no test helpers or fixtures and Testbench discovers no package: "
                             "register PasskeysServiceProvider and set passkeys.user_handle_secret in set-up")
        self.assertRegex(line, r"(?i)\bdist\b", "nothing in its dist")
        self.assertRegex(line, r"Testbench", "Testbench")
        self.assertRegex(line, r"(?i)\bdiscover", "discovers no package")
        self.assertRegex(line, r"PasskeysServiceProvider", "the provider the set-up registers")
        self.assertRegex(line, r"user_handle_secret", "the config value it requires")
        self.assertRegex(line, r"(?i)\bset-?up\b|setUp|beforeEach", "in the test set-up")


if __name__ == "__main__":
    unittest.main()
