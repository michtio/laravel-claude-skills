"""Gate writer rules from two packages' S15b and S5 gates.

A gate for a new nullable column whose name the builder chooses found it as every column beyond a pinned base list
and simulated a pre-migration row by nulling it, so no guessed name became the contract. The slice's new migration
broke two locked tests the plan never named (one booted only the create-table migration, one pinned the exact list of
migrations); only the full-suite throwaway run found them. Reading a property the slice adds with `property_exists()`
plus direct access trips PHPStan (`function.impossibleType` before, always true after); `get_object_vars()` gives the
same red line and is clean on both sides. The round-1 gate applied the lagging-replica recipe to one criterion only;
another value read after a write elsewhere (the member's current address) had the same shape and the deep review,
not the gate, caught it. A WebAuthn gate found no upstream fixtures in vendor and had to register the dependency's
provider itself, since Testbench discovers no package.

Requirement R70 (AC139 to AC143). Gaps rows 438, 439, 441, 444 and 446.
Contract: tests/S12o/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words. AC142 and
AC143 read the lines AC47 and row 88's pin already take (same leading patterns), so the rule extends that line and
never becomes a second copy.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_schema_additions_object_reads_replicas_and_fixtures.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class SchemaAdditionsBeyondABaseList(unittest.TestCase):
    """R70, AC139 (row 438): a column the spec leaves unnamed is found beyond a pinned base list, never guessed."""

    def test_an_unnamed_new_column_is_found_beyond_a_pinned_base_column_list(self):
        line = line_in(self, writer(self), r"getColumnListing", r"\bbase\b",
                       label="a schema addition whose name the spec leaves open is found as the columns beyond a pinned "
                             "base list (getColumnListing), never a guessed name")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,30}\bguess", "never a guessed column name")
        self.assertRegex(line, r"(?i)\bexactly one\b", "exactly one new column")
        self.assertRegex(line, r"(?i)\bnull", "a pre-migration row simulated by nulling the new column")
        self.assertRegex(line, r"(?i)\bbefore the migration\b|\bpre-migration\b", "a row from before the migration")
        self.assertRegex(line, r"(?i)\bheader\b", "the header notes a later unrelated column would be nulled too")


class MigrationSlicesAmendLockedMigrationTests(unittest.TestCase):
    """R70, AC140 (row 439): a slice adding a migration greps the locked tests that boot or list migrations."""

    def test_a_migration_slice_greps_locked_tests_for_single_migration_boots_and_exact_lists(self):
        line = line_in(self, writer(self), r"->up\(\)", r"\bmigration",
                       label="a slice that adds a migration greps the locked tests for ->up() on one migration file and "
                             "exact lists of migration names, and names each amendment in the same gate round")
        self.assertRegex(line, r"(?i)\badds a migration\b", "the trigger: a slice that adds a migration")
        self.assertRegex(line, r"(?i)\blocked\b", "the locked tests")
        self.assertRegex(line, r"(?i)\bexact lists?\b", "exact lists of migration names")
        self.assertRegex(line, r"(?i)\bamendment", "the amendment each needs")
        self.assertRegex(line, r"(?i)\bsame gate round\b", "named in the same gate round")


class PropertiesTheSliceAddsReadThroughGetObjectVars(unittest.TestCase):
    """R70, AC141 (row 441): a property the slice adds is read through get_object_vars(), never property_exists()."""

    def test_a_not_yet_existing_property_is_read_through_get_object_vars(self):
        line = line_in(self, writer(self), r"get_object_vars", r"property_exists",
                       label="read a public property the slice adds through get_object_vars(), never property_exists() "
                             "plus direct access, which PHPStan flags before and after the build")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,20}property_exists", "never property_exists() plus direct access")
        self.assertRegex(line, r"PHPStan", "PHPStan flags the property_exists form")
        self.assertRegex(line, r"impossibleType", "as function.impossibleType")
        self.assertRegex(line, r"(?i)\bbefore\b", "before the build")
        self.assertRegex(line, r"(?i)\bafter\b", "and after it")
        self.assertRegex(line, r"(?i)\bred\b", "the same red line")


class LaggingReplicaOverEveryDerivedValue(unittest.TestCase):
    """R70, AC142 (row 444): the lagging-replica recipe runs over every value the slice derives from a changed row."""

    def test_the_lagging_replica_line_covers_every_value_read_after_another_write(self):
        line = line_in(self, writer(self), r"read.after.write", r"replica", r"setReadPdo\(\)", r"\btesting\b",
                       label="a read-after-write criterion on a connection with a read replica gets the lagging-replica "
                             "recipe of the testing reference (setReadPdo())")
        self.assertRegex(line, r"(?i)\bevery value\b", "over every value the slice computes")
        self.assertRegex(line, r"(?i)\banother write\b", "from a row another write may have changed")
        self.assertRegex(line, r"(?i)\bnot only\b", "not only the one the criterion names")


class ProtocolFixturesFromVendorFirst(unittest.TestCase):
    """R70, AC143 (row 446): protocol fixtures come from vendor first; a dependency's provider is registered in set-up."""

    def test_the_protocol_fixture_line_checks_vendor_and_registers_the_provider(self):
        line = line_in(self, writer(self), r"fixtures?", r"synthetic", r"(key material|private key|keys?\b)",
                       label="protocol fixtures: synthetic with real byte layouts, keys generated at run time or kept "
                             "under tests/Fixtures/")
        self.assertRegex(line, r"vendor/", "check vendor/ first")
        self.assertRegex(line, r"(?i)\bships\b|\bupstream\b", "for fixtures the protocol package ships")
        self.assertRegex(line, r"tests/Support", "else one synthetic authenticator under tests/Support/")
        self.assertRegex(line, r"Testbench", "Testbench")
        self.assertRegex(line, r"(?i)\bdiscover", "discovers no package")
        self.assertRegex(line, r"(?i)\bregisters?\b", "so the gate registers")
        self.assertRegex(line, r"(?i)\bprovider\b", "the dependency's provider")


if __name__ == "__main__":
    unittest.main()
