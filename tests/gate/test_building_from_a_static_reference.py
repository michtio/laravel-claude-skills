"""The gated-build skill carries a reference that maps a prototype extraction onto a Laravel app, with a copy-in marker
helper that renders nothing in production.

R124 (AC229). The helper itself (R125, AC230) is gated by tests/Context/StaticReferenceMarkerHelperTest.php.
Contract: tests/S13/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) of
resources/boost/skills/laravel-gated-build/references/building-from-a-static-reference.md carries it by its operative
words; the wording around them is free:
- screens and their states, components and their variants (each component route);
- the project's own stack: Blade, Livewire or Inertia with Vue;
- data shapes (record and field markers) to migrations, models and factories; the prototype's samples as synthetic seeds;
- texts to translation files per language; tokens to the Tailwind theme per theme;
- prototype-only content read as notes and never built;
- the copy-in helper, with exactly one PHP block;
- neutral wording: no em dash, no vendor or extraction-tool term, and the deny-list check passes.

Run: python3 -m unittest discover -s tests/gate -p 'test_building_from_a_static_reference.py'
"""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, SKILLS, line_in, read  # noqa: E402

REFERENCE = SKILLS / "laravel-gated-build/references/building-from-a-static-reference.md"
SKILL = SKILLS / "laravel-gated-build/SKILL.md"

# Generic terms the neutral reference never carries: a browser driver, the extraction script and its parity check, its
# design file. Team, client and tool names are caught by the git-ignored deny list where it exists.
FORBIDDEN_TERMS = re.compile(r"playwright|scripts/extract|check-tokens|\.DESIGN\.md", re.I)
EM_DASH = "—"


def reference(test: unittest.TestCase) -> str:
    text = read(REFERENCE)
    test.assertTrue(text, "laravel-gated-build/references/building-from-a-static-reference.md is missing")
    return text


class TheReferenceIsRouted(unittest.TestCase):
    """R124, AC229."""

    def test_the_reference_file_exists(self):
        self.assertTrue(REFERENCE.is_file(), "laravel-gated-build/references/building-from-a-static-reference.md is missing")

    def test_the_gated_build_skill_routes_to_it_from_a_line(self):
        line_in(self, read(SKILL), r"references/building-from-a-static-reference\.md",
                label="a SKILL.md line naming references/building-from-a-static-reference.md")


class TheExtractionMapsOntoTheStack(unittest.TestCase):
    """R124, AC229: every extraction part has its route."""

    def test_screens_and_their_states_are_mapped_to_routes(self):
        line_in(self, reference(self), r"\bscreens?\b", r"\bstates?\b", r"\broutes?\b",
                label="screens and their states mapped to routes")

    def test_components_and_their_variants_are_mapped_to_blade_livewire_or_inertia(self):
        line_in(self, reference(self), r"\bcomponents?\b", r"\bvariants?\b", r"\bBlade\b", r"\bLivewire\b",
                r"\bInertia\b", label="components with their variants mapped to Blade, Livewire or Inertia")

    def test_the_route_follows_what_the_project_uses_with_vue_under_inertia(self):
        line_in(self, reference(self), r"as the project uses|the project's own|the project already uses", r"\bBlade\b",
                r"\bLivewire\b", r"\bInertia\b", r"\bVue\b",
                label="the component route is the one the project uses (Blade, Livewire, or Inertia with Vue)")

    def test_data_shapes_from_record_and_field_markers_become_migrations_models_and_factories(self):
        line_in(self, reference(self), r"data-record", r"data-field", r"\bmigrations?\b", r"\bmodels?\b", r"\bfactor(y|ies)\b",
                label="data shapes (record and field markers) to migrations, models and factories")

    def test_the_prototypes_samples_become_synthetic_seed_data(self):
        line_in(self, reference(self), r"\bsynthetic\b", r"\bseed\w*", r"\bsamples?\b",
                label="the prototype's sample data as synthetic seed data")

    def test_texts_go_to_translation_files_per_language(self):
        line_in(self, reference(self), r"\btexts?\b", r"\btranslation files?\b", r"\blanguages?\b",
                label="texts to translation files, per language")

    def test_tokens_go_to_the_tailwind_theme_per_theme(self):
        line_in(self, reference(self), r"\btokens?\b", r"\bTailwind\b", r"\btheme\b", r"\bper theme\b",
                label="tokens to the Tailwind theme, per theme")

    def test_prototype_only_content_is_read_as_notes_and_never_built(self):
        line_in(self, reference(self), r"prototype-only", r"\bnotes?\b", r"\b(never|not) built\b|never build",
                label="prototype-only content read as notes and never built")


class TheMarkerHelper(unittest.TestCase):
    """R125 text side (AC230 renders it in the Pest gate)."""

    def test_the_helper_is_copied_into_the_app_and_renders_nothing_in_production(self):
        line_in(self, reference(self), r"data-component", r"data-variant", r"\bcopy\w*", r"\bdev dependenc\w+",
                r"\bproduction\b", label="the copy-in helper, the pack being a dev dependency, nothing in production")

    def test_the_reference_carries_exactly_one_php_code_block(self):
        blocks = re.findall(r"^```php[ \t]*\n.*?^```[ \t]*$", reference(self), re.S | re.M)
        self.assertEqual(len(blocks), 1, "the reference must carry exactly one fenced php block (the helper)")


class NeutralWording(unittest.TestCase):
    """R124, AC229: the neutral-wording check."""

    def test_the_reference_has_no_em_dash_and_names_no_vendor_or_extraction_tool(self):
        text = reference(self)
        self.assertNotIn(EM_DASH, text, "the reference carries an em dash")
        hit = FORBIDDEN_TERMS.search(text)
        self.assertIsNone(hit, f"the reference names a vendor or extraction-tool term: {hit.group(0) if hit else ''}")

    def test_the_deny_list_check_passes_with_the_reference_in_the_tree(self):
        self.assertTrue(REFERENCE.is_file(), "laravel-gated-build/references/building-from-a-static-reference.md is missing")
        run = subprocess.run([sys.executable, "scripts/check_deny_list.py"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
