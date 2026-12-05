"""The pitfalls say where a package's styles in a cascade layer stand against an app's CSS, and the recipe that fixes the
order.

R122 (AC227), row 574 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.

Four rules, each counted when ONE line (a paragraph or a bullet) of a laravel-pitfalls reference carries it by its
operative words. The reference that carries them keeps its Gap line (R1) and, where internal-docs/ exists, its
`## <reference>` section of internal-docs/pitfall-sources.md holds a line citing `skills-gaps row 574` (R2). The
operative words are layer terms, so the lines read in any reference that holds them.

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_cascade_layer_order.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402

ROW = 574


class APackageLayerAgainstAnAppsCss(unittest.TestCase):
    """R122, AC227 (row 574)."""

    def test_a_package_style_in_a_cascade_layer_loses_to_unlayered_app_css(self):
        pitfall(self, ROW, r"\b(cascade layers?|@layer)", r"\bunlayered\b", r"\bpackage", r"\b(loses?|lose to|beaten)\b",
                label="a package's styles in a cascade layer lose to unlayered app CSS")

    def test_a_package_layer_printed_later_beats_an_apps_layered_css_in_tailwind_v4(self):
        pitfall(self, ROW, r"\blayer", r"\bTailwind\b", r"\bv4\b", r"\blayered\b", r"\bpackage", r"\blater\b",
                r"\b(beats?|wins?|overrides?|overrid\w+)\b",
                label="a package's layer printed later beats an app's layered CSS (Tailwind v4)")

    def test_the_app_declares_the_layer_order_first_so_the_print_order_stops_deciding(self):
        pitfall(self, ROW, r"\bdeclar\w+", r"\blayer order\b|\border of (the )?layers\b", r"\bfirst\b", r"@layer",
                label="the app declares the layer order first (one @layer statement before any layered CSS)")

    def test_the_docs_claim_says_which_of_the_two_outcomes_applies(self):
        pitfall(self, ROW, r"\b(docs?|documentation|readme|claim)\b", r"\blayers?\b", r"\b(says?|states?|names?)\b",
                r"\bwhich\b", r"\bpackage",
                label="the docs claim about a package's styles says which outcome applies (it loses to unlayered app CSS, "
                      "beats layered app CSS, or wins only once the app declares the layer order first)")


if __name__ == "__main__":
    unittest.main()
