"""The learning queue's scrub of provider keys, Windows, UNC and IPv6 forms, and the confirmed post: the preview's
digest must come back with `--yes --confirm`, no digest while a `<fill in: ...>` placeholder remains, filled text
scrubbed, and only a pack name in the `Skill or agent` field.

Each case was red with its fix reverted. No network: `gh` is the gate's logging stub.

Run: python3 -m unittest discover -s evals/selftests (scripts/check.sh runs it)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "gate"))

from ll3_support import GhStub, Project, output  # noqa: E402

FILLS = ["*:Pack version=1.2.3", "*:Laravel version=12.1.0", "*:Boost version=1.4.0",
         "*:What was expected=the rule to be applied", "*:Evidence=https://laravel.com/docs/12.x/queues"]


def fill_args() -> list:
    args = []
    for item in FILLS:
        args += ["--fill", item]
    return args


class ScrubRemovesKeysPathsAndAddresses(unittest.TestCase):
    # Each fixture is joined at run time, so no key-shaped literal sits in the source for a secret scanner.
    TOKENS = {
        "stripe live": "sk_" + "live_" + "abcdefghijklmnop1234",
        "stripe test": "sk_" + "test_" + "abcdefghijklmnop1234",
        "publishable": "pk_" + "live_" + "abcdefghijklmnopqr",
        "webhook": "whsec" + "_abcdefghijklmnopqrstuvwx",
        "gitlab": "glpat" + "-abcdefghij0123456789",
        "npm": "npm" + "_abcdefghijklmnopqrstuvwxyz0123456789",
        "github classic": "ghp" + "_abcdefghijklmnopqrstuvwxyz0123",
        "github oauth": "gho" + "_abcdefghijklmnopqrstuvwxyz0123",
        "github fine-grained": "github" + "_pat_11ABCDEFG0123456789_abcdefghijklmnop",
        "slack": "xoxb" + "-1234567890-abcdefghij",
        "aws": "AKIA" + "ABCDEFGHIJKLMNOP",
        "lowercase key": "abcdefghijklmnopqrstuvwxyz" + "0123456789",
        "prefixed hex": "key" + "-0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d",
        "bearer": "Bearer " + "abcdefghijklmnop123",
        "jwt": "eyJ" + "hbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijk",
    }
    ADDRESSES = {
        "windows forward slashes": ("in C:/Users/jane/acme/app.php it broke", ["jane", "acme"]),
        "unc": ("in \\\\fileserver\\share\\acme\\f.txt it broke", ["fileserver", "acme"]),
        "unc forward slashes": ("in //fileserver/share/acme/f.txt it broke", ["fileserver", "acme"]),
        "ipv6 full": ("host 2001:0db8:85a3:0000:0000:8a2e:0370:7334 answered", ["2001:0db8", "7334"]),
        "ipv6 compressed": ("host 2001:db8::1 answered", ["2001:db8"]),
        "ipv6 link-local": ("host fe80::1%eth0 answered", ["fe80", "eth0"]),
        "ipv6 loopback in brackets": ("host [::1]:8080 answered", ["::1"]),
        "ipv4-mapped": ("host ::ffff:10.0.0.1 answered", ["10.0.0.1", "ffff"]),
    }

    def test_each_token_shape_is_replaced(self):
        for name, token in self.TOKENS.items():
            with self.subTest(name), Project("report") as project:
                project.add(f"the run printed {token} in a log")
                queue = project.queue_text()
                self.assertTrue(queue.strip(), name)
                self.assertNotIn(token.split()[-1], queue, name)

    def test_each_path_and_address_is_replaced(self):
        for name, (text, needles) in self.ADDRESSES.items():
            with self.subTest(name), Project("report") as project:
                project.add(text)
                queue = project.queue_text()
                self.assertTrue(queue.strip(), name)
                for needle in needles:
                    self.assertNotIn(needle, queue, name)

    def test_static_calls_times_and_pack_test_names_survive(self):
        kept = ["Bad::add", "Foo::bar()", "12:30:45",
                "test_pitfalls_secondary_index_locks_ipv6_buckets_and_store_doubles.py"]
        with Project("report") as project:
            project.add("the calls " + " and ".join(kept) + " were cited")
            queue = project.queue_text()
            for item in kept:
                self.assertIn(item, queue)


class ConfirmedPost(unittest.TestCase):
    def setUp(self):
        self.project = Project("report")
        self.gh = GhStub()
        self.addCleanup(self.project.cleanup)
        self.addCleanup(self.gh.cleanup)
        self.project.add("The gate writer missed the lock rule on batches", agent="laravel-gate-writer")
        self.ids = [e["id"] for e in self.project.entries()]

    def post(self, *args):
        return self.project.learnings("post", *args, env=self.gh.env())

    def digest(self, *args) -> str:
        proc = self.post(*args)
        self.assertEqual(proc.returncode, 2, output(proc))
        match = re.search(r"^Digest: ([0-9a-f]{16})$", proc.stdout, re.M)
        self.assertIsNotNone(match, output(proc))
        return match.group(1)

    def test_the_preview_digest_posts_the_shown_text(self):
        digest = self.digest(*fill_args())
        proc = self.post("--yes", "--confirm", digest, *fill_args())
        self.assertEqual(proc.returncode, 0, output(proc))
        created = self.gh.posts("create")
        self.assertEqual(len(created), 1, self.gh.calls())
        self.assertIn("the rule to be applied", created[0]["body"])
        self.assertNotIn("<fill in:", created[0]["body"])
        self.assertEqual(self.project.entries(), [])

    def test_a_wrong_digest_posts_nothing(self):
        proc = self.post("--yes", "--confirm", "0123456789abcdef", *fill_args())
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())
        self.assertEqual([e["id"] for e in self.project.entries()], self.ids)

    def test_a_digest_from_before_the_queue_changed_posts_nothing(self):
        digest = self.digest(*fill_args())
        self.project.add("A second learning queued after the preview")
        proc = self.post("--yes", "--confirm", digest, *fill_args())
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())

    def test_a_changed_fill_changes_the_digest(self):
        digest = self.digest(*fill_args())
        changed = fill_args()[:-1] + ["*:Evidence=https://laravel.com/docs/12.x/events"]
        proc = self.post("--yes", "--confirm", digest, *changed)
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())

    def test_confirm_without_yes_posts_nothing(self):
        proc = self.post("--confirm", "0123456789abcdef", *fill_args())
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())

    def test_the_preview_names_remaining_placeholders(self):
        proc = self.post()
        self.assertEqual(proc.returncode, 2, output(proc))
        self.assertIn("Placeholders remain", proc.stdout)
        self.assertIn("What was expected", proc.stdout.split("Placeholders remain", 1)[1])
        self.assertRegex(proc.stdout, r"(?m)^Digest: [0-9a-f]{16}$")

    def test_yes_without_confirm_posts_nothing(self):
        proc = self.post("--yes")
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assertIn("--confirm", output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())

    def test_a_wrong_digest_posts_nothing(self):
        proc = self.post("--yes", "--confirm", "0123456789abcdef")
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assertIn("not the digest", output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())

    def test_filled_text_is_scrubbed(self):
        args = fill_args()[:-1] + ["*:Evidence=seen in /Users/jane/acme/app.php with " + "sk_" + "live_abcdefghijklmnop1234"]
        proc = self.post(*args)
        self.assertEqual(proc.returncode, 2, output(proc))
        self.assertNotIn("jane", proc.stdout)
        self.assertNotIn("sk_" + "live_abcdefghijklmnop1234", proc.stdout)

    def test_a_fill_for_an_unknown_field_or_id_posts_nothing(self):
        for item in ("*:Skill or agent=acme-bot", "deadbeef:Evidence=x"):
            with self.subTest(item):
                proc = self.post("--yes", "--fill", item)
                self.assertEqual(proc.returncode, 1, output(proc))
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())


class SkillOrAgentIsAPackName(unittest.TestCase):
    def body(self, agent) -> str:
        with Project("report") as project:
            (project.dir / ".ai/pack-learnings.jsonl").write_text(
                json.dumps({"id": "abc12345", "text": "a learning", "agent": agent}) + "\n", encoding="utf-8")
            proc = project.learnings("post")
            self.assertEqual(proc.returncode, 2, output(proc))
            return re.search(r"(?ms)^### Skill or agent\n\n(.*?)\n", proc.stdout).group(1)

    def test_a_hand_edited_agent_becomes_other(self):
        self.assertEqual(self.body("acme-client-bot jane@acme.test"), "other")

    def test_a_pack_agent_and_its_plugin_name_are_kept(self):
        self.assertEqual(self.body("laravel-builder"), "laravel-builder")
        self.assertEqual(self.body("laravel-claude-skills:laravel-reviewer"), "laravel-reviewer")


if __name__ == "__main__":
    unittest.main()
