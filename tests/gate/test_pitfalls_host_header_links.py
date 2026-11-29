"""Pitfall from a package's review round: `route()` and `url()` in a request build on the request's host (and on
`X-Forwarded-Host` behind `trustProxies(at: '*')`), so a magic link, reset or verification link mailed from a request
with a forged host points at that host. Laravel's TrustHosts middleware is opt-in (`$middleware->trustHosts()`) and
sets no trusted hosts while unit tests run, so a test of the host check switches it on and resets Symfony's static
trusted hosts and proxies afterwards.

Requirement R49 (AC90, AC91); R1 and R2 for the items (a Gap line, a source row). Gaps row 407.
Contract: tests/S12k/CONTRACT.md, section 4.

The pitfall counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words (the
first such line over the references in file order, testing.md included); the testing half when one line of
testing.md does. Each file keeps its Gap line and its section of the git-ignored internal-docs/pitfall-sources.md
cites the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_host_header_links.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note, pitfall  # noqa: E402


class LinksBuiltInARequestUseItsHost(unittest.TestCase):
    """R49, AC90 (row 407): a mailed link built with route() in a request carries the request's (forgeable) host."""

    def test_a_mailed_link_is_built_on_the_app_url_unless_the_host_is_trusted(self):
        line = pitfall(self, 407, r"\bHost\b", r"route\(\)", r"(APP_URL|forceRootUrl|app\.url)",
                       label="route() and url() in a request build on the request's host, so a mailed magic, reset "
                             "or verification link follows a forged Host; build it on APP_URL unless the host is trusted")
        self.assertRegex(line, r"X-Forwarded-Host", "behind trusted proxies the forwarded host is used")
        self.assertRegex(line, r"trustProxies", "trustProxies(at: '*') makes X-Forwarded-Host count")
        self.assertRegex(line, r"(?i)\b(magic link|reset|verification)", "the links at risk are named")
        self.assertRegex(line, r"(?i)\bmail", "the link leaves in a mail")
        self.assertRegex(line, r"(getTrustedHosts\(\)|trusted host)", "or the host matches the trusted hosts")


class TrustHostsIsANoOpInUnitTests(unittest.TestCase):
    """R49, AC91 (row 407): TrustHosts is opt-in and sets nothing under runningUnitTests()."""

    def test_a_trusted_host_test_switches_trust_hosts_on_and_resets_the_static_state(self):
        line = note(self, r"TrustHosts", r"runningUnitTests\(\)", r"setTrustedHosts", row=407,
                    label="TrustHosts is opt-in and sets no trusted hosts while unit tests run; a test switches it "
                          "on and resets Request::setTrustedHosts() and the trusted proxies afterwards")
        self.assertRegex(line, r"trustHosts\(\)", "the middleware is opt-in through $middleware->trustHosts()")
        self.assertRegex(line, r"(?i)(subclass|override|shouldSpecifyTrustedHosts)", "the test switches it on")
        self.assertRegex(line, r"(?i)\b(reset|afterEach|after each|finally)\b", "and resets the static state")
        self.assertRegex(line, r"(?i)\bprox(y|ies)\b", "the trusted proxies are static too")


if __name__ == "__main__":
    unittest.main()
