"""More inline-code forms the trust list refuses (R18, R27; S10b review round 3 ruling, fail closed).

Builder-added tests (G3), beside tests/gate/test_builder_trust_refusal_outcome.py: the long and encoded command
forms of pwsh (`-EncodedCommand`, `-CommandWithArgs`, any case), php's long `--run` and `--process-code`, ruby and
perl `-e`, node `--eval=`, and `env -S` (a string split into a command) are refused as `inline code`. Standard
library only.

    env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate -p 'test_builder_trust_inline_forms.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_builder_trust_refusal_outcome import OutcomeTest  # noqa: E402

MORE_INLINE = ("pwsh -EncodedCommand ZQBjAGgAbwA=", "pwsh -commandwithargs x", "pwsh -C x", "php --run x",
               "php --process-code x", "ruby -e x", "perl -E x", "node --eval=x", "env -S 'tool x'",
               "env --split-string=x")


class MoreInlineForms(OutcomeTest):
    def test_more_inline_forms_cannot_be_trusted(self):
        for command in MORE_INLINE:
            with self.subTest(command=command):
                box = self.fresh()
                self.assert_cannot_be_trusted(box, command, "inline code", self.env(box))


if __name__ == "__main__":
    unittest.main()
