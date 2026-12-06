"""The learning queue's scrub and writes beyond the locked shapes: DSNs and other URL schemes, quoted keys,
paths with spaces, IP addresses, scp-style remotes, spoofed documentation hosts, stdin input, the queue kept out
of git when the profile sets nothing, an unreadable profile treated as a refusal, and symlinked targets refused.

Each case was red against the first version of scripts/learnings.py. No network: nothing here posts.

Run: python3 -m unittest discover -s evals/selftests (scripts/check.sh runs it)
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "gate"))

from ll3_support import LEARNINGS, REPO, GhStub, Project, output, run  # noqa: E402


class ScrubLeavesNoHostPathOrSecret(unittest.TestCase):
    CASES = {
        "file URL": ("see file:///Users/alice/dev/acme/app.php now", ["alice", "acme"]),
        "redis DSN": ("cache at redis://:s3cr3t@cache-host:6379 failed", ["s3cr3t", "cache-host"]),
        "mysql DSN": ("db mysql://forge:Pa$$word@10.0.0.4:3306/acme_prod broke", ["forge", "Pa$$", "10.0.0.4", "acme_prod"]),
        "password with @": ("db mysql://root:p@ss!w0rd@db.acme.test/x broke", ["root", "p@ss", "acme"]),
        "quoted JSON key": ('payload {"password":"hunter2"} and "token": "abc123def" leaked', ["hunter2", "abc123def"]),
        "secret key": ("SECRET_KEY: abcdef99 was printed", ["abcdef99"]),
        "cookie header": ("Cookie: laravel_session=abcdef1234567890 was logged", ["abcdef1234567890"]),
        "home path with a space": ("in /Users/Alice Smith/dev/acme/app/Foo.php it broke", ["Alice", "Smith", "acme"]),
        "windows path with a space": ("in C:\\Users\\Alice Smith\\acme\\a.php it broke", ["Alice", "Smith", "acme"]),
        "more TLDs": ("hosts acme.info, acme.shop and shop.acme.me answered", ["acme"]),
        "IPv4": ("server 10.0.0.5 and 12.34.56.78:8080 answered", ["10.0.0.5", "12.34.56.78"]),
        "scp remote": ("cloned git@github.com:acme/secret-repo.git first", ["acme", "secret-repo"]),
        "spoofed host by query": ("see https://evil.example?x=.laravel.com/y for it", ["evil"]),
        "spoofed host by fragment": ("see https://evil.example#.laravel.com for it", ["evil"]),
        "spoofed host by userinfo": ("see https://laravel.com@evil.example/x for it", ["evil"]),
    }

    def test_each_shape_is_removed_before_it_is_queued(self):
        for name, (text, needles) in self.CASES.items():
            with self.subTest(name), Project("report") as project:
                project.add(text)
                queue = project.queue_text()
                self.assertTrue(queue.strip(), f"nothing queued for {name}")
                for needle in needles:
                    self.assertNotIn(needle, queue, name)

    def test_version_strings_config_keys_and_file_names_survive(self):
        with Project("report") as project:
            project.add("Laravel 12.34.1 with app.debug set, routes/web.php and composer.json read")
            queue = project.queue_text()
            for kept in ("12.34.1", "app.debug", "routes/web.php", "composer.json"):
                self.assertIn(kept, queue)


class TextFromStdin(unittest.TestCase):
    def test_a_dash_reads_the_learning_from_stdin_without_a_shell(self):
        with Project("report") as project:
            import subprocess
            proc = subprocess.run([sys.executable, str(LEARNINGS), "--project", str(project.dir), "add", "-",
                                   "--agent", "laravel-builder"], input='the rule $(touch x) and `y` and "z" held\n',
                                  capture_output=True, text=True, cwd=REPO, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual([e["text"] for e in project.entries()], ['the rule $(touch x) and `y` and "z" held'])


class QueueStaysOutOfGit(unittest.TestCase):
    def test_a_queue_created_without_a_setting_is_listed_in_gitignore(self):
        with Project(None) as project:
            project.add("a learning while the profile sets nothing")
            self.assertTrue(project.entries())
            ignore = (project.dir / ".gitignore").read_text(encoding="utf-8").splitlines()
            self.assertIn(".ai/pack-learnings.jsonl", ignore)

    def test_an_existing_gitignore_keeps_its_lines_and_gets_the_entry_once(self):
        with Project("report") as project:
            (project.dir / ".gitignore").write_text("/vendor\n.env", encoding="utf-8")
            project.add("first learning about A")
            project.add("second learning about B")
            self.assertEqual((project.dir / ".gitignore").read_text(encoding="utf-8").splitlines(),
                             ["/vendor", ".env", ".ai/pack-learnings.jsonl"])


class AnUnreadableProfileIsNoYes(unittest.TestCase):
    def test_add_queues_nothing_and_post_refuses_when_the_profile_is_not_json(self):
        with Project(None) as project:
            project.write_profile('{"version": 1, "laravel": {"pack_learnings": "off",}}')
            proc = project.learnings("add", "a learning that must not be queued")
            self.assertEqual(proc.returncode, 0, output(proc))
            self.assertEqual(project.entries(), [])
            (project.dir / ".ai/pack-learnings.jsonl").write_text(
                '{"id": "abc12345", "text": "queued earlier", "agent": null}\n', encoding="utf-8")
            gh = GhStub()
            self.addCleanup(gh.cleanup)
            proc = project.learnings("post", "--yes", env=gh.env())
            self.assertNotEqual(proc.returncode, 0, output(proc))
            self.assertEqual(gh.posts("create"), [])

    def test_post_scrubs_a_queue_line_written_by_hand_again(self):
        with Project("report") as project:
            (project.dir / ".ai/pack-learnings.jsonl").write_text(
                '{"id": "abc12345", "text": "edited by hand at /Users/jane/acme/x.php", "agent": null}\n', encoding="utf-8")
            proc = project.learnings("post")
            self.assertEqual(proc.returncode, 2, output(proc))
            self.assertNotIn("/Users/jane", proc.stdout)


class SymlinkedTargetsAreRefused(unittest.TestCase):
    def test_setting_refuses_a_symlinked_profile_and_leaves_its_target(self):
        with Project(None) as project, tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / "profile.json"
            target.write_text('{"version": 1}\n', encoding="utf-8")
            (project.dir / ".ai").mkdir()
            os.symlink(target, project.dir / ".ai/skills-profile.json")
            proc = project.learnings("setting", "off")
            self.assertNotEqual(proc.returncode, 0, output(proc))
            self.assertIn("symlink", output(proc))
            self.assertEqual(target.read_text(encoding="utf-8"), '{"version": 1}\n')
            self.assertTrue((project.dir / ".ai/skills-profile.json").is_symlink())

    def test_add_refuses_a_symlinked_ai_directory(self):
        with Project(None) as project, tempfile.TemporaryDirectory() as outside:
            os.symlink(outside, project.dir / ".ai")
            proc = project.learnings("add", "a learning about the rule")
            self.assertNotEqual(proc.returncode, 0, output(proc))
            self.assertEqual(os.listdir(outside), [])


if __name__ == "__main__":
    unittest.main()
