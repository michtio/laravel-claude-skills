"""Six pitfalls from two packages' S5, S13 and S20 rounds.

A gate test's `Event::fake([Lockout::class])`, made after ten throttled requests, saw no Lockout: the route keeps its
controller, so an action injected through the controller's constructor kept the real Dispatcher of the first request;
injecting the actions into the controller methods fixed it. A package's member-only routes could not use
`auth:<guard>` without reading the guard at route registration, and `route('login')` does not exist when the package's
views are off; throwing `AuthenticationException` with the guards and a `redirectTo` of the package's own sign-in
route (only when that route exists) gives JSON 401 and a browser redirect with `url.intended` kept. An HTTP racer
that prints only status and body cannot say which mailed credential still works; on the sync queue a
`NotificationSending` listener in the racer reports each one, tried oldest first. A dependency reported a security
fact only on the event it fires inside the call; a capture armed per call and cleared before it, keyed on kind and
origin, read it, and answers the safe way when nothing was captured. Its first form, a `#[Scoped]` class fed by a
class-string listener, split under Octane: the worker clones the app per request, the action resolved the clone and the
shared dispatcher the base app, so the first sign-in in a worker never saw its report; one instance bound at boot and
listened to as that object fixed it, with a frame per watch against a nested consume. The same review found a locked
re-read that never compared the proved address. A revert-to-prove of
a claim-by-UPDATE stayed green on MySQL: MySQL and MariaDB count changed rows, so the second claim writing the same
step affected 0 rows and the affected-row check still refused it; only PostgreSQL (matched rows) went red. A trace-leak
test restored `zend.exception_ignore_args` and `zend.exception_string_param_max_len` before rendering the trace, which
PHP limits only when `getTraceAsString()` runs, so it passed with `#[\\SensitiveParameter]` removed.

Requirement R74 (AC148 to AC153, AC160, AC162); R1 and R2 for each item. Gaps rows 449, 450, 455, 456, 457, 458,
460 and 461.
Contract: tests/S12p/CONTRACT.md, section 2.

Each pitfall counts when the first line over the laravel-pitfalls references in file order naming its leading
patterns carries it; the reference keeps its Gap line and its section of the git-ignored
internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists). The security items (AC149,
AC151, AC153, AC160) pin their decision as phrases: the condition, the default branch and the refusal.

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_method_injection_package_auth_racers_event_facts_and_traces.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402


class ActionsAreInjectedIntoControllerMethods(unittest.TestCase):
    """R74, AC148 (row 449): actions go into the controller methods, never the constructor, so a mid-test fake reaches them."""

    def test_a_fake_made_mid_test_reaches_an_action_injected_into_the_method(self):
        line = pitfall(self, 449, r"Event::fake", r"\bconstructor\b",
                       label="a fake or swap made mid-test (Event::fake()) never reaches an action injected through a "
                             "controller's constructor: inject actions into the controller methods, never the constructor")
        self.assertRegex(line, r"(?i)\binject\w*\b[^.;]{0,60}\bmethods?\b", "actions are injected into the methods")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,40}\bconstructor\b", "the refusal: never the constructor")
        self.assertRegex(line, r"(?i)\bswaps?\b", "a swap made mid-test misses it the same way")
        self.assertRegex(line, r"(?i)\bresolv", "each request resolves them with the container's current bindings")
        self.assertRegex(line, r"Octane", "the long-lived worker where it bites outside tests")


class PackageAuthThrowsAuthenticationException(unittest.TestCase):
    """R74, AC149 (row 450): a package's member-only action throws AuthenticationException, never relying on `login`."""

    def test_a_package_reads_the_guard_at_request_time_and_never_assumes_a_login_route(self):
        line = pitfall(self, 450, r"AuthenticationException", r"redirectTo",
                       label="a package's member-only route throws AuthenticationException with its guards and a "
                             "redirectTo of its own sign-in route only when that route exists, never route('login')")
        self.assertRegex(line, r"(?i)\bguards?\b", "the guards the exception carries")
        self.assertRegex(line, r"auth:", "the auth:<guard> middleware it replaces")
        self.assertRegex(line, r"(?i)\bregistration\b", "auth:<guard> would read the guard at route registration")
        self.assertRegex(line, r"(?i)\brequest time\b", "the action reads it at request time")
        self.assertRegex(line, r"route\('login'\)|\blogin\b[^.;]{0,20}\broute\b",
                         "the app's login route may not exist")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal: never rely on the app's login route")
        self.assertRegex(line, r"\b401\b", "the default branch: JSON 401")
        self.assertRegex(line, r"url\.intended", "a browser redirect keeps url.intended")
        self.assertRegex(line, r"(?i)\bonly when\b[^.;]{0,60}\b(exists|registered)\b|Route::has\(",
                         "the condition: redirect to the package's own sign-in route only when it exists")


class RacersReportWhatTheyMailed(unittest.TestCase):
    """R74, AC150 (row 455): a race on issued credentials has the racer report what it mailed and consumes oldest first."""

    def test_a_credential_race_reports_the_mailed_credentials_and_tries_them_oldest_first(self):
        line = pitfall(self, 455, r"NotificationSending", r"\bracers?\b",
                       label="a race on issued credentials: the racer reports what it mailed through a "
                             "NotificationSending listener, and the credentials are consumed oldest first")
        self.assertRegex(line, r"(?i)\bsync\b", "on the sync queue the mail jobs run inside the racer process")
        self.assertRegex(line, r"(?i)\breports?\b", "the racer reports what it mailed")
        self.assertRegex(line, r"(?i)\b(credentials?|tokens?|codes?)\b", "the issued credentials")
        self.assertRegex(line, r"(?i)\boldest first\b", "consume oldest first")
        self.assertRegex(line, r"(?i)\bnewest\b", "consuming the newest first")
        self.assertRegex(line, r"(?i)\bburns?\b|\bhides?\b", "burns older live tokens and hides a double-live bug")


class EventOnlyFactsCapturedByAnArmedListener(unittest.TestCase):
    """R74, AC151 (rows 456 and 460): a security fact reported only on an event is captured per call by one instance
    bound at boot and listened to as that object, never a scoped service, and fails closed."""

    def test_an_event_only_fact_is_captured_by_a_boot_bound_armed_listener_and_fails_closed(self):
        line = pitfall(self, 456, r"\barmed\b", r"\blistener\b",
                       label="a security fact a dependency reports only on an event: one capture instance bound at boot "
                             "and listened to as that object, armed per call with a frame, keyed on kind and origin, "
                             "never scoped, the safe answer when nothing (or more than one report) came")
        self.assertRegex(line, r"(?i)\bonly\b[^.;]{0,50}\bevents?\b", "the condition: the fact comes only on an event")
        self.assertRegex(line, r"(?i)\binstance\b[^.;]{0,40}\bboot\b|\bboot\b[^.;]{0,40}\binstance\b",
                         "one instance bound at boot")
        self.assertRegex(line, r"(?i)\bobject\b", "listened to as that object")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,60}\bscoped\b|\bnever\b[^.;]{0,60}#\[Scoped\]",
                         "the refusal: never a scoped service (it splits under Octane)")
        self.assertRegex(line, r"(?i)\bclear", "cleared before the call")
        self.assertRegex(line, r"(?i)\bkinds?\b", "keyed on kind")
        self.assertRegex(line, r"(?i)\borigins?\b", "and origin")
        self.assertRegex(line, r"(?i)\b(stack|frames?)\b", "a frame per watch, so a nested consume cannot overwrite it")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,40}\bclosure\b", "the refusal: never a closure listener per call")
        self.assertRegex(line, r"(?i)\blast event\b", "never the last event seen")
        self.assertRegex(line, r"Event::fake\(", "an app test's Event::fake() silences it")
        self.assertRegex(line, r"(?i)\bmore than one\b", "more than one report fails closed too")
        self.assertRegex(line, r"(?i)\bsafe answer\b|\bfails? closed\b",
                         "the default branch: the safe answer when nothing was captured")


class ProvedValuesRecheckedInsideTheLock(unittest.TestCase):
    """R74, AC160 (row 460): a locked re-read compares the proved value, not only the flag."""

    def test_a_locked_reread_compares_the_value_a_dependency_proved(self):
        line = pitfall(self, 460, r"\binside the lock\b", r"\bprov(ed|es|en)\b",
                       label="a locked re-read after a dependency's proof compares the proved value (the address) "
                             "inside the lock, not only the flag")
        self.assertRegex(line, r"(?i)\baddress\b", "the proved value, such as the address")
        self.assertRegex(line, r"(?i)\bcompar", "the re-read compares it")
        self.assertRegex(line, r"(?i)\bnot (just|only)\b[^.;]{0,30}\bflag\b", "not only the flag")
        self.assertRegex(line, r"(?i)\bchang", "the condition: a change between the proof and the lock")
        self.assertRegex(line, r"(?i)\bnever\b|\brefus", "the refusal: a changed value is never verified")


class ScopedServicesSplitUnderOctane(unittest.TestCase):
    """R74, AC162 (rows 460 and 461): a scoped service fed by a class-string listener splits under Octane."""

    def test_listener_fed_state_is_one_boot_bound_instance_and_tested_with_a_clone(self):
        line = pitfall(self, 461, r"CurrentApplication", r"class-string",
                       label="under Octane a scoped service fed by a class-string listener splits: the action resolves "
                             "the per-request clone, the shared dispatcher the base app; bind one instance at boot")
        self.assertRegex(line, r"Octane", "Octane's worker")
        self.assertRegex(line, r"(?i)\bclones?\b", "clones the app per request")
        self.assertRegex(line, r"(?i)\bdispatcher\b", "the shared dispatcher")
        self.assertRegex(line, r"(?i)\bbase app", "resolves the listener from the base app")
        self.assertRegex(line, r"(?i)\bfacades?\b", "CurrentApplication::set() rebinds app, Container and facades only")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,60}\bscoped\b", "the refusal: never pair it with a scoped service")
        self.assertRegex(line, r"(?i)\binstance\b[^.;]{0,40}\bboot\b|\bboot\b[^.;]{0,40}\binstance\b",
                         "one instance bound at boot")
        self.assertRegex(line, r"(?i)\bwithout installing\b|\bwithout Octane\b", "a clone-and-rebind test needs no Octane")


class ClaimRevertsProvenOnMatchedRows(unittest.TestCase):
    """R74, AC152 (row 457): a claim-by-UPDATE writing the same value is revert-proven on PostgreSQL."""

    def test_a_claim_revert_runs_where_rows_are_counted_as_matched(self):
        line = pitfall(self, 457, r"\brevert", r"matched rows",
                       label="a claim-by-UPDATE whose second write writes the same value: revert on PostgreSQL "
                             "(matched rows), or revert the condition and the affected-row check together")
        self.assertRegex(line, r"PostgreSQL", "PostgreSQL counts matched rows")
        self.assertRegex(line, r"MySQL|MariaDB", "MySQL and MariaDB count changed rows")
        self.assertRegex(line, r"(?i)\bchanged rows\b", "changed rows")
        self.assertRegex(line, r"(?i)\bsame (value|step)\b", "the second write writes the same value")
        self.assertRegex(line, r"(?i)affected.row", "the affected-row check")
        self.assertRegex(line, r"(?i)\btogether\b|\bboth\b", "reverted together with the condition")
        self.assertRegex(line, r"(?i)\bnever\b", "never rely on the changed-rows count")


class TraceLeakTestsRenderUnderTheSettings(unittest.TestCase):
    """R74, AC153 (row 458): a trace-leak test renders the trace while the settings are in force, proven by a mutation."""

    def test_a_trace_leak_test_renders_while_the_settings_hold_and_is_proven_red(self):
        line = pitfall(self, 458, r"exception_ignore_args|exception_string_param_max_len", r"\btraces?\b",
                       label="a trace-leak test renders the trace and runs the report while the zend.exception_* "
                             "settings are in force, restores them in afterEach, and is proven red with a leaking mutation")
        self.assertRegex(line, r"getTraceAsString\(\)", "PHP applies the limit when getTraceAsString() runs")
        self.assertRegex(line, r"(?i)\bin force\b|\bwhile\b", "the condition: render while the settings are in force")
        self.assertRegex(line, r"afterEach", "the default branch: restore in afterEach")
        self.assertRegex(line, r"(?i)\brestor", "the restore")
        self.assertRegex(line, r"SensitiveParameter", "the attribute the test guards")
        self.assertRegex(line, r"(?i)\bmutation\b", "proven with a mutation that leaks")
        self.assertRegex(line, r"(?i)\bred\b", "which turns the test red")
        self.assertRegex(line, r"(?i)\bnever\b|\bnot\b", "the refusal: never restore before rendering")


if __name__ == "__main__":
    unittest.main()
