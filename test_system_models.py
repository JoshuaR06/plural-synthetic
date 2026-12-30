#!/usr/bin/env python3
"""Automated checks for generated PluralBridge canonical models and feed note references.

The canonical tests call generate_system_models and simplyplural_official in memory.
They compare the twelve exports with fixtures/pluralbridge-system-models and
with the matching files under sample-output. example-shape.json is not part
of that set. They do not run generate.py --out and they do not read feed output.

The feed note tests parse small in-memory feeds. They do not write files.
"""
import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import system_models
from generate import (
    dump, dump_system_model, generate_system_models, notes_file_manifest,
    pluralbridge_files, simplyplural_official, write_zip,
)

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures" / "pluralbridge-system-models"
SAMPLE_OUTPUT = ROOT / "sample-output" / "pluralbridge-system-models"
INHERIT_POLICY = system_models.inherit_policy()
OCCURRENCE_KEYS = {"memberId"}
VISIBILITY_INHERIT = {"visibilityMode": "inherit", "visibilityTypeId": None}
PERMISSION_INHERIT = {"permissionMode": "inherit", "permissionCode": None}


def _assert_no_embedded_policy(test, rec):
    for key in system_models.POLICY_KEYS + ("visibility", "permissions"):
        test.assertNotIn(key, rec)


def _assert_inherit_policy(test, rec):
    for key, value in INHERIT_POLICY.items():
        test.assertEqual(rec[key], value)
    test.assertNotIn("visibility", rec)
    test.assertNotIn("permissions", rec)


def _policy_record(account, collection, **owner):
    matches = [
        rec for rec in account[collection]
        if all(rec.get(key) == value for key, value in owner.items())
    ]
    if len(matches) != 1:
        raise AssertionError(f"{collection} owner {owner} matched {len(matches)} records")
    return matches[0]


def _combined_policy(account, **owner):
    vis = _policy_record(account, "visibilityPolicies", **owner)
    perm = _policy_record(account, "permissionPolicies", **owner)
    return {
        "visibilityMode": vis["visibilityMode"],
        "visibilityTypeId": vis["visibilityTypeId"],
        "permissionMode": perm["permissionMode"],
        "permissionCode": perm["permissionCode"],
    }


class SystemModelGenerationTests(unittest.TestCase):
    """The twelve assembled exports: schema, references, topology, and fixture bytes."""
    @classmethod
    def setUpClass(cls):
        cls.exports = generate_system_models()

    def test_all_twelve_filenames(self):
        self.assertEqual(list(self.exports), system_models.SYSTEM_MODEL_FILENAMES)
        self.assertEqual(len(self.exports), 12)

    def test_each_export_valid(self):
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                system_models.validate_export(obj, name)

    def test_hierarchical_envelope(self):
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                system_models.validate_schema(obj, name)
                account = obj["account"]
                self.assertIn("members", account)
                self.assertIn("anchors", account)
                self.assertIn("tree", account)
                self.assertIn("visibilityPolicies", account)
                self.assertIn("permissionPolicies", account)
                self.assertNotIn("accounts", obj)
                self.assertNotIn("systems", obj)
                for key in system_models.REMOVED_ACCOUNT_COLLECTIONS:
                    self.assertNotIn(key, account)
                if name.endswith("example-012-non-system-anchors.json"):
                    self.assertNotIn("notes", account)
                    self.assertNotIn("frontHistory", account)
                    self.assertIn("customFields", account)
                if name.endswith("example-011-top-level-place-containing-systems.json"):
                    self.assertEqual(system_models._anchors_of_type(obj, "group"), [])
                if name.endswith("example-010-top-level-group-containing-systems.json"):
                    self.assertEqual(system_models._anchors_of_type(obj, "place"), [])

    def test_unique_memberships(self):
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                system_models.validate_unique_memberships(obj, name)

    def test_graph_and_placement_examples(self):
        ex1 = self.exports["example-001-simple-single-system.json"]
        self.assertNotIn("relationships", ex1["account"])
        tree = system_models._tree_index(ex1)
        self.assertEqual(system_models._tree_member_ids(tree["system-001"]),
                         ["member-001", "member-002", "member-003"])
        self.assertEqual(system_models._tree_member_ids(tree["group-003"]), ["member-001"])
        self.assertEqual(system_models._tree_member_ids(tree["group-001"]),
                         ["member-001", "member-003"])

        ex3 = self.exports["example-003-parent-child-system.json"]
        self.assertNotIn("relationships", ex3["account"])
        tree3 = system_models._tree_index(ex3)
        self.assertEqual([node["anchorId"] for node in ex3["account"]["tree"]], ["system-001"])
        self.assertEqual(system_models._child_ids(tree3["system-001"]), ["group-001", "system-002"])
        self.assertEqual(system_models._tree_member_ids(tree3["system-002"]),
                         ["member-003", "member-004"])

        ex5 = self.exports["example-005-related-systems.json"]
        self.assertEqual(
            system_models._rel_labels(ex5),
            {
                ("system-001", "related", "system-002"),
                ("system-002", "related", "system-001"),
            },
        )

        ex6 = self.exports["example-006-subsystem.json"]
        self.assertEqual(ex6["pluralBridgeExport"]["exampleName"], "Nested Structure Model")
        self.assertEqual(len(system_models._anchors_of_type(ex6, "system")), 1)
        self.assertEqual(system_models._anchor_names(ex6, "place")["place-001"], "Morgan's Room")
        tree6 = system_models._tree_index(ex6)
        self.assertEqual(system_models._child_ids(tree6["system-001"]), ["group-001", "place-001"])
        self.assertNotIn("relationships", ex6["account"])

        ex7 = self.exports["example-007-evolving-uncertain-relationship.json"]
        self.assertEqual(
            system_models._rel_labels(ex7),
            {("system-002", "evolving", None), ("system-002", "unknown", None)},
        )

        ex8 = self.exports["example-008-archived-system.json"]
        self.assertEqual(system_models._rel_labels(ex8), {("system-002", "archived", None)})
        old = next(a for a in ex8["account"]["anchors"] if a["anchorId"] == "system-002")
        self.assertTrue(old["isArchived"])
        self.assertEqual(old["status"], "archived")
        current_members = [m for m in ex8["account"]["members"] if not m["isArchived"]]
        archived_members = [m for m in ex8["account"]["members"] if m["isArchived"]]
        self.assertEqual(len(current_members), 2)
        self.assertEqual(len(archived_members), 2)

        ex9 = self.exports["example-009-non-tree-graph.json"]
        self.assertEqual(
            system_models._rel_labels(ex9),
            {
                ("system-001", "related", "system-002"),
                ("system-002", "sibling", "system-003"),
                ("system-003", "associated", "system-001"),
            },
        )

        ex10 = self.exports["example-010-top-level-group-containing-systems.json"]
        tree10 = system_models._tree_index(ex10)
        self.assertEqual([node["anchorId"] for node in ex10["account"]["tree"]], ["group-001"])
        self.assertEqual(system_models._child_ids(tree10["group-001"]), ["system-001", "system-002"])
        self.assertNotIn("relationships", ex10["account"])

        ex11 = self.exports["example-011-top-level-place-containing-systems.json"]
        tree11 = system_models._tree_index(ex11)
        self.assertEqual(system_models._child_ids(tree11["system-002"]), ["place-002"])
        self.assertNotIn("place-002", system_models._child_ids(tree11["place-001"]))

    def test_member_wide_fronting_and_repeated_members(self):
        ex1 = self.exports["example-001-simple-single-system.json"]
        by_id = {m["memberId"]: m for m in ex1["account"]["members"]}
        self.assertTrue(by_id["member-001"]["fronting"])
        self.assertTrue(by_id["member-002"]["fronting"])
        self.assertFalse(by_id["member-003"]["fronting"])
        tree = system_models._tree_index(ex1)
        harbor_occ = tree["system-001"]["members"][0]
        ballet_occ = tree["group-003"]["members"][0]
        # The same shared memberId may appear on more than one tree node.
        self.assertEqual(harbor_occ["memberId"], "member-001")
        self.assertEqual(ballet_occ["memberId"], "member-001")
        system_models.validate_export(ex1, "repeated-member-occurrences")
        self.assertNotIn("fronting", harbor_occ)
        self.assertNotIn("fronting", ballet_occ)

        ex12 = self.exports["example-012-non-system-anchors.json"]
        self.assertTrue(all(m["fronting"] is False for m in ex12["account"]["members"]))
        self.assertNotIn("frontHistory", ex12["account"])

    def test_removed_collections_and_inherit_settings(self):
        """Independent checks against example-shape.json; fixture equality is not enough."""
        shape = json.loads((SAMPLE_OUTPUT / "example-shape.json").read_text(encoding="utf-8"))
        shape_note = shape["account"]["notes"][0]
        self.assertNotIn("visibility", shape_note)
        self.assertNotIn("permissions", shape_note)
        for key in system_models.POLICY_KEYS:
            self.assertNotIn(key, shape_note)
        shape_field = shape["account"]["customFields"][0]
        self.assertEqual(shape_field["customFieldTypeCode"], 5)
        self.assertEqual(shape_field["description"], "Host")
        self.assertEqual(shape_field["rank"], 1)
        self.assertNotIn("visibility", shape_field)
        self.assertNotIn("permissions", shape_field)
        explicit_occ = shape["account"]["tree"][0]["members"][0]
        _assert_no_embedded_policy(self, explicit_occ)
        explicit = _policy_record(
            shape["account"], "visibilityPolicies",
            policyScope="memberPlacement", anchorId="place-Hub", memberId="member-A")
        self.assertEqual(explicit["visibilityMode"], "explicit")
        self.assertEqual(explicit["visibilityTypeId"], 1)
        _assert_no_embedded_policy(self, shape["account"]["anchors"][0])
        _assert_inherit_policy(self, _combined_policy(
            shape["account"], policyScope="anchor", anchorId="place-Hub"))

        preserved = {
            "visibilityMode": "explicit",
            "visibilityTypeId": 1,
            "permissionMode": "explicit",
            "permissionCode": "viewer",
        }
        rec = dict(preserved)
        rec["other"] = 1
        system_models._ensure_policy(rec)
        self.assertEqual({key: rec[key] for key in system_models.POLICY_KEYS}, preserved)

        for name, obj in self.exports.items():
            with self.subTest(name=name):
                account = obj["account"]
                for key in system_models.REMOVED_ACCOUNT_COLLECTIONS:
                    self.assertNotIn(key, account)
                for key in system_models.POLICY_KEYS + ("visibility", "permissions"):
                    self.assertNotIn(key, account)
                for rec in account.get("notes") or []:
                    for key in system_models.POLICY_KEYS + ("visibility", "permissions"):
                        self.assertNotIn(key, rec)
                    self.assertNotIn("fronting", rec)
                for rec in account.get("customFields") or []:
                    self.assertIn(rec.get("customFieldTypeCode"), (5, 6))
                    self.assertNotIn("visibility", rec)
                    self.assertNotIn("permissions", rec)
                    self.assertNotIn("fieldType", rec)
                    self.assertNotIn("supportsMarkdown", rec)
                    for key in system_models.POLICY_KEYS:
                        self.assertNotIn(key, rec)
                for rec in account["anchors"]:
                    _assert_no_embedded_policy(self, rec)
                for rec in account.get("relationships") or []:
                    _assert_no_embedded_policy(self, rec)
                for rec in account["visibilityPolicies"]:
                    self.assertEqual(rec["visibilityMode"], "inherit")
                    self.assertIsNone(rec["visibilityTypeId"])
                    self.assertNotIn("permissionMode", rec)
                for rec in account["permissionPolicies"]:
                    self.assertEqual(rec["permissionMode"], "inherit")
                    self.assertIsNone(rec["permissionCode"])
                    self.assertNotIn("visibilityMode", rec)
                for node in system_models.walk_tree(account["tree"]):
                    for occ in node.get("members") or []:
                        _assert_no_embedded_policy(self, occ)
                        self.assertNotIn("fronting", occ)
                for member in account["members"]:
                    self.assertNotIn("visibility", member)
                    self.assertNotIn("permissions", member)
                    for key in system_models.POLICY_KEYS:
                        self.assertNotIn(key, member)
                    self.assertIsInstance(member["fronting"], bool)

    def test_non_system_anchor_example(self):
        obj = self.exports["example-012-non-system-anchors.json"]
        account = obj["account"]
        self.assertEqual(system_models._anchors_of_type(obj, "system"), [])
        for key in ("memberships", "relationships", "notes", "frontHistory",
                    "privacyBuckets", "visibilityScopes"):
            self.assertNotIn(key, account)
        self.assertIn("customFields", account)
        tree = system_models._tree_index(obj)
        self.assertEqual(system_models._child_ids(tree["place-001"]), ["group-001", "group-002"])
        self.assertEqual(system_models._child_ids(tree["group-002"]), ["place-002"])
        self.assertEqual(system_models._tree_member_ids(tree["group-001"]),
                         ["member-001", "member-002"])
        self.assertEqual(system_models._tree_member_ids(tree["place-002"]),
                         ["member-003", "member-004"])
        self.assertNotIn("frontHistory", account)
        self.assertEqual(obj["provenance"]["sourceGenerator"], "example-012-document-transcription")

    def test_rejects_structural_corruption(self):
        original = self.exports["example-012-non-system-anchors.json"]
        for case in ("invented-system", "flattened-place", "wrong-group", "duplicate-tree"):
            with self.subTest(case=case):
                obj = copy.deepcopy(original)
                if case == "invented-system":
                    obj["account"]["anchors"].append({
                        "anchorId": "system-001", "objectType": "system", "name": "Invented",
                    })
                elif case == "flattened-place":
                    hub = obj["account"]["tree"][0]
                    house = hub["children"][1]
                    waiting = house["children"].pop(0)
                    hub["children"].append(waiting)
                elif case == "wrong-group":
                    tree = system_models._tree_index(obj)
                    tree["group-002"]["members"] = [{
                        "memberId": "member-001",
                    }]
                else:
                    obj["account"]["tree"].append(dict(obj["account"]["tree"][0]))
                with self.assertRaises(AssertionError):
                    system_models.validate_export(obj)

        ex7 = copy.deepcopy(self.exports["example-007-evolving-uncertain-relationship.json"])
        ex7["account"]["relationships"][0]["sourceObjectId"] = "missing-anchor"
        with self.assertRaises(AssertionError):
            system_models.validate_export(ex7, "missing-relationship-source")

        missing_ref = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        missing_ref["account"]["tree"][0]["members"][0]["memberId"] = "member-999"
        with self.assertRaises(AssertionError):
            system_models.validate_export(missing_ref, "missing-tree-member")

        # Two anchors of different types must not share a name.
        dup_anchor_name = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        dup_anchor_name["account"]["anchors"].append({
            "anchorId": "group-dup",
            "objectType": "group",
            "name": "The Harbor",
        })
        with self.assertRaises(AssertionError):
            system_models.validate_export(dup_anchor_name, "duplicate-anchor-name")

        # noteId values must be unique; titles are not required to be unique.
        dup_note_id = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        dup_note_id["account"]["notes"].append(dict(dup_note_id["account"]["notes"][0]))
        with self.assertRaises(AssertionError):
            system_models.validate_export(dup_note_id, "duplicate-note-id")

        unresolved = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        unresolved["account"]["members"][0]["noteIds"] = ["note-missing"]
        with self.assertRaises(AssertionError) as unresolved_error:
            system_models.validate_export(unresolved, "unresolved-member-note")
        self.assertIn("note-missing", str(unresolved_error.exception))

        unowned = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        for member in unowned["account"]["members"]:
            member["noteIds"] = []
        with self.assertRaises(AssertionError) as unowned_error:
            system_models.validate_export(unowned, "note-without-member")
        self.assertIn("member noteIds", str(unowned_error.exception))

        shared = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        for member in shared["account"]["members"]:
            if member["memberId"] == "member-002":
                member["noteIds"] = list(member["noteIds"]) + ["note-001"]
        with self.assertRaises(AssertionError) as shared_error:
            system_models.validate_export(shared, "duplicate-member-note-pair")
        self.assertIn("more than one member owner", str(shared_error.exception))

        anchor_owned = copy.deepcopy(self.exports["example-001-simple-single-system.json"])
        anchor_owned["account"]["anchors"][0]["noteIds"] = ["note-001"]
        with self.assertRaises(AssertionError) as anchor_error:
            system_models.validate_export(anchor_owned, "anchor-note-owner")
        self.assertIn("must not own notes", str(anchor_error.exception))

    def test_approved_relationship_rows(self):
        """Independent checks for the approved relationship shape across the 12 examples."""
        ex7 = self.exports["example-007-evolving-uncertain-relationship.json"]
        labels7 = system_models._rel_labels(ex7)
        self.assertEqual(labels7, {("system-002", "evolving", None), ("system-002", "unknown", None)})
        self.assertEqual(len(ex7["account"]["relationships"]), 2)
        for rec in ex7["account"]["relationships"]:
            self.assertEqual(rec["customFieldTypeCode"], 1)
            self.assertEqual(rec["sourceObjectType"], "system")
            self.assertEqual(rec["sourceObjectId"], "system-002")
            self.assertIsNone(rec["targetObjectType"])
            self.assertIsNone(rec["targetObjectId"])
            self.assertEqual(list(rec), RELATIONSHIP_KEY_ORDER)
            _assert_no_embedded_policy(self, rec)

        ex8 = self.exports["example-008-archived-system.json"]
        labels8 = system_models._rel_labels(ex8)
        self.assertEqual(labels8, {("system-002", "archived", None)})
        self.assertEqual(len(ex8["account"]["relationships"]), 1)
        archived = ex8["account"]["relationships"][0]
        self.assertEqual(archived["customFieldTypeCode"], 1)
        self.assertEqual(archived["relationshipTypeCode"], "archived")
        self.assertEqual(archived["sourceObjectType"], "system")
        self.assertEqual(archived["sourceObjectId"], "system-002")
        self.assertIsNone(archived["targetObjectType"])
        self.assertIsNone(archived["targetObjectId"])
        self.assertEqual(list(archived), RELATIONSHIP_KEY_ORDER)
        archived_members = [
            m["memberId"] for m in ex8["account"]["members"] if m["isArchived"]
        ]
        self.assertEqual(archived_members, ["member-003", "member-004"])
        self.assertFalse(any(
            rec["sourceObjectType"] == "member" for rec in ex8["account"]["relationships"]))

        total = 0
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                system_models.validate_references(obj, name)
                system_models.validate_canonical_relationships(obj, name)
                rows = obj["account"].get("relationships") or []
                total += len(rows)
                for rec in rows:
                    self.assertEqual(list(rec), RELATIONSHIP_KEY_ORDER)
                    self.assertNotIn("fieldId", rec)
                    self.assertNotIn("sourceAnchorId", rec)
                    self.assertNotIn("targetAnchorId", rec)
                labels = [
                    f for f in obj["account"].get("customFields") or []
                    if "customFieldTypeCode" not in f
                ]
                self.assertEqual(labels, [])
        self.assertEqual(total, 10)

        for name, generated in self.exports.items():
            with self.subTest(match=name):
                fixture_text = (FIXTURES / name).read_text(encoding="utf-8")
                sample_text = (SAMPLE_OUTPUT / name).read_text(encoding="utf-8")
                generated_text = dump_system_model(generated)
                self.assertEqual(generated, json.loads(fixture_text))
                self.assertEqual(generated_text, fixture_text)
                self.assertEqual(generated_text, sample_text)

    def test_member_note_ownership(self):
        """Each canonical note has one member owner and no anchor owner."""
        expected = {
            "example-001-simple-single-system.json": {"note-001": "member-001"},
            "example-002-multiple-top-level-systems.json": {"note-001": "member-003"},
            "example-003-parent-child-system.json": {
                "note-001": "member-001", "note-002": "member-003"},
            "example-004-sibling-systems.json": {
                "note-001": "member-001", "note-002": "member-003"},
            "example-005-related-systems.json": {
                "note-001": "member-001", "note-002": "member-003"},
            "example-006-subsystem.json": {
                "note-001": "member-001", "note-002": "member-004"},
            "example-007-evolving-uncertain-relationship.json": {
                "note-001": "member-001", "note-002": "member-003"},
            "example-008-archived-system.json": {
                "note-001": "member-001", "note-002": "member-003"},
            "example-009-non-tree-graph.json": {
                "note-001": "member-001", "note-002": "member-003", "note-003": "member-004"},
            "example-010-top-level-group-containing-systems.json": {"note-001": "member-001"},
            "example-011-top-level-place-containing-systems.json": {"note-001": "member-001"},
            "example-012-non-system-anchors.json": {},
        }
        self.assertEqual(set(expected), set(self.exports))
        for name, wanted in expected.items():
            with self.subTest(name=name):
                account = self.exports[name]["account"]
                found = {}
                for member in account["members"]:
                    for note_id in member["noteIds"]:
                        self.assertNotIn(note_id, found)
                        found[note_id] = member["memberId"]
                self.assertEqual(found, wanted)
                note_ids = [note["noteId"] for note in account.get("notes") or []]
                self.assertEqual(set(found), set(note_ids))
                self.assertEqual(len(note_ids), len(set(note_ids)))
                for anchor in account["anchors"]:
                    self.assertNotIn("noteIds", anchor)
                for note in account.get("notes") or []:
                    self.assertNotIn("attached to", note["body"])
                    self.assertNotIn("systemId", note)

    def test_matches_canonical_fixtures(self):
        """Generated text equals the committed fixture and the sample-output copy."""
        for name, generated in self.exports.items():
            with self.subTest(name=name):
                fixture_text = (FIXTURES / name).read_text(encoding="utf-8")
                fixture = json.loads(fixture_text)
                self.assertEqual(generated, fixture)
                self.assertEqual(dump_system_model(generated), fixture_text)
                self.assertEqual(
                    system_models.structural_facts(generated),
                    system_models.structural_facts(fixture),
                )


# SHA-256 digests of the twelve models without customFields, relationships, or policy fields.
# Relationship rows are compared separately against BASELINE_RELATIONSHIP_ROWS.
# Second: the custom-field records that existed before ownership properties.
BASELINE_DIGESTS = {
    "example-001-simple-single-system.json": (
        "36917fba949c6877aa17b82ff733518637c04d66f7eb8f9523bf551197d8f22a",
        "b50d9d52cdc1c5f6bd6d4823ee13a52b0581ea67ec0ed024e3f655cd7589795d",
    ),
    "example-002-multiple-top-level-systems.json": (
        "b066a99f4c2476205c8cbafb10072034cdfe333af3cbd431afb1426843ff4195",
        "138cc31928ae89b424f9cd6666d73ec60813a48dfe06cb6c4a8cb4c4c074a55e",
    ),
    "example-003-parent-child-system.json": (
        "899adaa68853a0377e62b8cf08b635089f97baa600eaaed9be5755e99cc72e24",
        "df0a8c74277e19c986a444c2041b955b2b7d4eff84dcbe3a20b51544ff84b6f0",
    ),
    "example-004-sibling-systems.json": (
        "be13270050260e238dc0ef7212b4f71160bfbe2ab7ea21f9ce4bab2bdab9ef55",
        "7f0e42f62ae55f1ef5d9f29709e045070f0552e3a85bce0ba094475471defd97",
    ),
    "example-005-related-systems.json": (
        "7dede9d76c854ec438c38c406d9faba45e7ef54535d9de3e5d21e5e85c617db6",
        "a276847fe75d460d509496f91d9597fef261ddbe135ee21b7413d526f769278f",
    ),
    "example-006-subsystem.json": (
        "7ee689ce80f4501142d2633e36ed54bd5b09ebd61a3fc4cbade45489e9485a7c",
        "d4a5c50f90dc252910219e0ea266c4d554b5ea0ee0310ef1c1721e37e3013e7c",
    ),
    "example-007-evolving-uncertain-relationship.json": (
        "e98320ac7df236d3eaff5333029697facd2549fbd35e54d4f207d17239566787",
        "55fff691f9b618ff4341573ba547043063e31f20d08a03826842c9d148b3829d",
    ),
    "example-008-archived-system.json": (
        "aecb37167cbaef981e2dc3ff89b1f0839fb15a7a9b3bd03cdaa1ea4da353b78a",
        "3b0509899d0880ef60fcbdfa81d446c423e435de1e45008b4f2ba3430adf8c49",
    ),
    "example-009-non-tree-graph.json": (
        "e63e01f386e60e016a8b3cd2cb7cd208b7e20c64ad42c39994f67f693385aae3",
        "95d6294312ed3ae9e04e90e186e91dbed1ac7897666a2978386c7ec74582d1e5",
    ),
    "example-010-top-level-group-containing-systems.json": (
        "7da2d033c42892bf0e1f192b989f0f228c81932442eb890740d436e6115315d1",
        "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    ),
    "example-011-top-level-place-containing-systems.json": (
        "20a2ed2d53ffb48e63c13ba41e006e65e47a96af82fb713659ebddfeda801003",
        "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    ),
    "example-012-non-system-anchors.json": (
        "961c41abf928a2f8bed1224cf30af89c798215e5905686522e589f4ef96ad670",
        "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    ),
}

OWNERSHIP_KEYS = ("customFieldTypeCode", "objectType", "objectId")
OWNED_FIELD_KEY_ORDER = list(system_models.OWNED_FIELD_KEYS)
RELATIONSHIP_KEY_ORDER = list(system_models.RELATIONSHIP_KEYS)
EXAMPLE_001 = "example-001-simple-single-system.json"
EXAMPLE_004 = "example-004-sibling-systems.json"
EXAMPLE_012 = "example-012-non-system-anchors.json"

_SYSTEM_1 = ("custom-field-001", 6, "system", "system-001")
_SYSTEM_2 = ("custom-field-002", 6, "system", "system-002")
# exampleId -> [(fieldId, customFieldTypeCode, objectType, objectId)] in serialized order.
EXPECTED_FIELD_OWNERS = {
    "example-001": [
        _SYSTEM_1,
        ("custom-field-002", 5, "member", "member-001"),
        ("custom-field-003", 5, "member", "member-001"),
        ("custom-field-004", 5, "member", "member-001"),
    ],
    "example-002": [_SYSTEM_1, _SYSTEM_2],
    "example-003": [_SYSTEM_1],
    "example-004": [_SYSTEM_1],
    "example-005": [_SYSTEM_1, _SYSTEM_2],
    "example-006": [_SYSTEM_1],
    "example-007": [_SYSTEM_1],
    "example-008": [_SYSTEM_1],
    "example-009": [_SYSTEM_1],
    "example-010": [],
    "example-011": [],
    "example-012": [
        ("custom-field-001", 5, "member", "member-001"),
        ("custom-field-002", 6, "group", "group-001"),
        ("custom-field-003", 6, "place", "place-001"),
    ],
}
# Type 5 records after Stage 2. description is the stored value.
EXPECTED_MEMBER_FIELDS = {
    "example-001": [
        ("custom-field-002", "member-001", "Member Role", "Host", 1),
        ("custom-field-003", "member-001", "Member Role", None, 2),
        ("custom-field-004", "member-001", "Favorite color", "Blue", 3),
    ],
    "example-012": [
        ("custom-field-001", "member-001", "Member Role", "Navigator", 1),
    ],
}
# Independent Stage 2 baselines captured before any Stage 3 fixture rewrite.
BASELINE_TYPE5_RECORDS = {
    "example-001-simple-single-system.json": [
        {"fieldId": "custom-field-002", "customFieldTypeCode": 5, "description": "Host",
         "fieldName": "Member Role", "objectId": "member-001", "objectType": "member", "rank": 1},
        {"fieldId": "custom-field-003", "customFieldTypeCode": 5, "description": None,
         "fieldName": "Member Role", "objectId": "member-001", "objectType": "member", "rank": 2},
        {"fieldId": "custom-field-004", "customFieldTypeCode": 5, "description": "Blue",
         "fieldName": "Favorite color", "objectId": "member-001", "objectType": "member", "rank": 3},
    ],
    "example-012-non-system-anchors.json": [
        {"fieldId": "custom-field-001", "customFieldTypeCode": 5, "description": "Navigator",
         "fieldName": "Member Role", "objectId": "member-001", "objectType": "member", "rank": 1},
    ],
}
# Captured from the Stage 3 fixtures before the Stage 4 relationship rewrite.
# Each row is (relationshipId, meaning, sourceObjectId, targetObjectId, direction).
BASELINE_RELATIONSHIP_ROWS = {
    "example-004-sibling-systems.json": [
        ("relationship-003", "sibling", "system-001", "system-002", "directed"),
        ("relationship-004", "sibling", "system-002", "system-001", "directed"),
    ],
    "example-005-related-systems.json": [
        ("relationship-004", "related", "system-001", "system-002", "directed"),
        ("relationship-003", "related", "system-002", "system-001", "directed"),
    ],
    "example-007-evolving-uncertain-relationship.json": [
        ("relationship-003", "evolving", "system-002", None, "Myself"),
        ("relationship-004", "unknown", "system-002", None, "Myself"),
    ],
    "example-008-archived-system.json": [
        ("relationship-001", "archived", "system-002", None, "Myself"),
    ],
    "example-009-non-tree-graph.json": [
        ("relationship-004", "related", "system-001", "system-002", "directed"),
        ("relationship-005", "sibling", "system-002", "system-003", "directed"),
        ("relationship-006", "associated", "system-003", "system-001", "directed"),
    ],
}
# Type 6 records after Stage 3. Identifiers, names, and owners are unchanged.
EXPECTED_ANCHOR_FIELDS = {
    "example-001": [("custom-field-001", "system", "system-001", "System Role", "Harbor", 1)],
    "example-002": [
        ("custom-field-001", "system", "system-001", "Harbor Role", "Harbor", 1),
        ("custom-field-002", "system", "system-002", "Observatory Role", "Observatory", 1),
    ],
    "example-003": [("custom-field-001", "system", "system-001", "System Role", "Main House", 1)],
    "example-004": [("custom-field-001", "system", "system-001", "System Role", "Day Team", 1)],
    "example-005": [
        ("custom-field-001", "system", "system-001", "System Role", "Harbor", 1),
        ("custom-field-002", "system", "system-002", "Archive Context", "Archive", 1),
    ],
    "example-006": [("custom-field-001", "system", "system-001", "System Role", "Harbor", 1)],
    "example-007": [("custom-field-001", "system", "system-001", "System Role", "Harbor", 1)],
    "example-008": [("custom-field-001", "system", "system-001", "System Role", "Current", 1)],
    "example-009": [("custom-field-001", "system", "system-001", "System Role", "System A", 1)],
    "example-010": [],
    "example-011": [],
    "example-012": [
        ("custom-field-002", "group", "group-001", "Group Purpose", "Harbor", 1),
        ("custom-field-003", "place", "place-001", "Place Purpose", "Hub", 1),
    ],
}


def _digest(obj):
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _strip_policy_fields(export):
    """Drop current and legacy policy keys so topology digests ignore policy representation."""
    drop = system_models.POLICY_KEYS + ("visibility", "permissions")

    def strip(rec):
        for key in drop:
            rec.pop(key, None)

    account = export["account"]
    strip(account)
    account.pop("visibilityPolicies", None)
    account.pop("permissionPolicies", None)
    for rec in account.get("notes") or []:
        strip(rec)
    for rec in account.get("anchors") or []:
        strip(rec)
    for rec in account.get("relationships") or []:
        strip(rec)
    for node in system_models.walk_tree(account.get("tree")):
        for occ in node.get("members") or []:
            strip(occ)


def _owned_fields(export):
    return [f for f in export["account"].get("customFields") or [] if "customFieldTypeCode" in f]


def _relationship_baseline(rows):
    captured = []
    for rec in rows:
        target = rec.get("targetObjectId")
        source = rec.get("sourceObjectId")
        meaning = rec.get("relationshipTypeCode")
        direction = "Myself" if target is None else "directed"
        captured.append((rec["relationshipId"], meaning, source, target, direction))
    return captured


def _owner_rows(export):
    return [(f["fieldId"],) + tuple(f[key] for key in OWNERSHIP_KEYS) for f in _owned_fields(export)]


def _owners(export):
    account = export["account"]
    owners = {("member", m["memberId"]): m for m in account["members"]}
    owners.update({(a["objectType"], a["anchorId"]): a for a in account["anchors"]})
    return owners


class CustomFieldOwnershipTests(unittest.TestCase):
    """Canonical fields name one Member or Anchor owner on the field record."""

    @classmethod
    def setUpClass(cls):
        cls.exports = generate_system_models()
        cls.fixtures = {
            name: json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            for name in system_models.SYSTEM_MODEL_FILENAMES
        }

    def _copy(self, name):
        return copy.deepcopy(self.exports[name])

    def _assert_rejected(self, export, needle):
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_custom_field_ownership(export, "probe")
        self.assertIn(needle, str(caught.exception))

    def test_baseline_models_unchanged(self):
        self.assertEqual(list(BASELINE_DIGESTS), list(self.exports))
        for name, (expected, _fields) in BASELINE_DIGESTS.items():
            for source, exports in (("generated", self.exports), ("fixture", self.fixtures)):
                with self.subTest(name=name, source=source):
                    obj = copy.deepcopy(exports[name])
                    obj["account"].pop("customFields", None)
                    obj["account"].pop("relationships", None)
                    _strip_policy_fields(obj)
                    self.assertEqual(_digest(obj), expected)

    def test_baseline_field_content_unchanged(self):
        for name in system_models.SYSTEM_MODEL_FILENAMES:
            for source, exports in (("generated", self.exports), ("fixture", self.fixtures)):
                with self.subTest(name=name, source=source):
                    fields = exports[name]["account"].get("customFields") or []
                    type5 = [f for f in fields if f.get("customFieldTypeCode") == 5]
                    labels = [f for f in fields if "customFieldTypeCode" not in f]
                    self.assertEqual(type5, BASELINE_TYPE5_RECORDS.get(name, []))
                    self.assertEqual(labels, [])

    def test_example_012_has_zero_systems(self):
        obj = self.exports[EXAMPLE_012]
        self.assertEqual(system_models._anchors_of_type(obj, "system"), [])
        self.assertEqual({a["objectType"] for a in obj["account"]["anchors"]}, {"group", "place"})
        owners = _owners(obj)
        resolved = []
        for f in _owned_fields(obj):
            owner = owners[(f["objectType"], f["objectId"])]
            resolved.append((f["objectType"], owner.get("displayName") or owner["name"]))
        self.assertEqual(resolved, [("member", "Popeye"), ("group", "The Harbor"), ("place", "Central Hub")])

    def test_all_owner_types_present(self):
        found = [(row[1], row[2]) for obj in self.fixtures.values() for row in _owner_rows(obj)]
        self.assertEqual(
            {pair: found.count(pair) for pair in set(found)},
            {(5, "member"): 4, (6, "system"): 11, (6, "group"): 1, (6, "place"): 1},
        )
        self.assertEqual(system_models.CUSTOM_FIELD_TYPE_CODES, {
            1: "Relationship (Myself)", 2: "Relationship (Other)", 3: "Visibility",
            4: "Permissions", 5: "Member", 6: "Anchor", 7: "Custom",
        })

    def test_ownership_matches_expected(self):
        seen = []
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                example_id = obj["pluralBridgeExport"]["exampleId"]
                seen.append(example_id)
                self.assertEqual(_owner_rows(obj), EXPECTED_FIELD_OWNERS[example_id])
                owners = _owners(obj)
                for _fid, _code, object_type, object_id in _owner_rows(obj):
                    self.assertIn((object_type, object_id), owners)
                system_models.validate_custom_field_ownership(obj, name)
                self.assertNotIn('"fieldIds"', dump_system_model(obj))
        self.assertEqual(seen, list(EXPECTED_FIELD_OWNERS))

    def test_invalid_ownership_rejected(self):
        def changed(index, **changes):
            obj = self._copy(EXAMPLE_012)
            obj["account"]["customFields"][index].update(changes)
            return obj

        for key in OWNERSHIP_KEYS:
            with self.subTest(missing=key):
                obj = self._copy(EXAMPLE_012)
                del obj["account"]["customFields"][0][key]
                self._assert_rejected(obj, "requires customFieldTypeCode")
        obj = self._copy(EXAMPLE_012)
        for key in OWNERSHIP_KEYS:
            del obj["account"]["customFields"][0][key]
        self._assert_rejected(obj, "requires customFieldTypeCode")

        cases = [
            (0, {"customFieldTypeCode": code}, "unsupported customFieldTypeCode")
            for code in (None, 0, 1, 2, 3, 4, 7, 8, "5", 5.0, True)
        ] + [
            (0, {"objectType": None}, "cannot be owned"),
            (0, {"objectType": ["member"]}, "cannot be owned"),
            (0, {"objectType": "group", "objectId": "group-001"}, "cannot be owned"),
            (1, {"objectType": "member", "objectId": "member-001"}, "cannot be owned"),
            (1, {"objectType": "account", "objectId": "account-012"}, "cannot be owned"),
            (1, {"objectType": "Group"}, "cannot be owned"),
            (0, {"objectId": None}, "objectId must be an id"),
            (0, {"objectId": ""}, "objectId must be an id"),
            (0, {"objectId": ["member-001"]}, "objectId must be an id"),
            (1, {"objectType": "place"}, "owner place group-001 missing"),
            (1, {"objectType": "system"}, "owner system group-001 missing"),
            (0, {"objectId": "group-001"}, "owner member group-001 missing"),
            (0, {"objectId": "member-999"}, "owner member member-999 missing"),
            (2, {"objectId": "place-999"}, "owner place place-999 missing"),
            (1, {"fieldId": "custom-field-001"}, "duplicate fieldId"),
        ]
        for index, changes, needle in cases:
            with self.subTest(changes=changes):
                self._assert_rejected(changed(index, **changes), needle)

        holders = (
            lambda a: a["members"][0],
            lambda a: a["anchors"][0],
            lambda a: a["tree"][0],
            lambda a: a["tree"][0]["children"][0]["members"][0],
        )
        for position, holder in enumerate(holders):
            with self.subTest(holder=position):
                obj = self._copy(EXAMPLE_012)
                holder(obj["account"])["fieldIds"] = []
                self._assert_rejected(obj, "fieldIds is not allowed")

        obj = self._copy(EXAMPLE_004)
        obj["account"]["customFields"].append({
            "fieldId": "custom-field-unowned",
            "fieldName": "unowned",
        })
        self._assert_rejected(obj, "requires customFieldTypeCode, objectId, and objectType")
        with self.assertRaises(AssertionError):
            system_models.validate_export(obj)

        with self.assertRaises(AssertionError):
            system_models.owned_field_rec(
                "custom-field-009", "account", "account-001", "Bad", "Bad owner.", 1)
        spec = system_models.spec_001()
        spec["system_links"].append(("system-001", "customField", "custom-field-001", "defined-in-system"))
        with self.assertRaises(AssertionError):
            system_models.assemble(spec)
        spec = system_models.spec_012()
        spec["account_links"].append(("account-012", "customField", "custom-field-001", "scoped-to-account"))
        with self.assertRaises(AssertionError):
            system_models.assemble(spec)

    def _assert_member_fields_once(self, obj, member_id, field_ids):
        owned = [row[0] for row in _owner_rows(obj) if row[2:] == ("member", member_id)]
        self.assertEqual(owned, list(field_ids))
        text = dump_system_model(obj)
        for field_id in field_ids:
            self.assertEqual(text.count(f'"{field_id}"'), 1)
        for node in system_models.walk_tree(obj["account"]["tree"]):
            for occ in node.get("members") or []:
                if occ["memberId"] == member_id:
                    self.assertEqual(set(occ), OCCURRENCE_KEYS)

    def test_repeated_placements_keep_one_field(self):
        obj = self.exports[EXAMPLE_001]
        placements = [
            node["anchorId"]
            for node in system_models.walk_tree(obj["account"]["tree"])
            for occ in node["members"] if occ["memberId"] == "member-001"
        ]
        self.assertEqual(placements, ["system-001", "group-001", "group-003"])
        self._assert_member_fields_once(
            obj, "member-001", ["custom-field-002", "custom-field-003", "custom-field-004"])

        spec = system_models.spec_012()
        spec["custom_fields"] = [
            system_models.member_field_rec("custom-field-001", "member-001", "Member Role", "Navigator", 1),
            system_models.member_field_rec("custom-field-004", "member-001", "Watch", "Deck", 2),
            spec["custom_fields"][1],
            spec["custom_fields"][2],
        ]
        one_placement = system_models.assemble(spec)
        popeye_placements = [
            node["anchorId"]
            for node in system_models.walk_tree(one_placement["account"]["tree"])
            for occ in node["members"] if occ["memberId"] == "member-001"
        ]
        self.assertEqual(popeye_placements, ["group-001"])
        self._assert_member_fields_once(
            one_placement, "member-001", ["custom-field-001", "custom-field-004"])
        system_models.validate_export(one_placement, "one-placement-two-fields")

    def test_ownership_independent_of_placement(self):
        expected = self.exports[EXAMPLE_012]["account"]["customFields"]

        moved = system_models.spec_012()
        moved["group_memberships"] = [("group-002", "member-001", 1)]
        moved["place_memberships"] = [("place-001", "member-001", 1)]
        moved["account_placements"] = [
            ("account-012", "group", "group-001", "account", "account-012", 1),
            ("account-012", "place", "place-001", "group", "group-001", 1),
        ]
        unplaced = system_models.spec_012()
        unplaced["group_memberships"] = []
        unplaced["place_memberships"] = []
        for spec in (moved, unplaced):
            obj = system_models.assemble(spec)
            self.assertNotEqual(obj["account"]["tree"], self.exports[EXAMPLE_012]["account"]["tree"])
            self.assertEqual(obj["account"]["customFields"], expected)
            system_models.validate_references(obj)
            system_models.validate_custom_field_ownership(obj)

        empty_tree = self._copy(EXAMPLE_012)
        empty_tree["account"]["tree"] = []
        system_models.validate_custom_field_ownership(empty_tree)

    def test_owner_resolved_by_type_and_id(self):
        spec = system_models.spec_012()
        spec["members"][0]["memberId"] = "shared-id"
        spec["explicit_fronting"]["shared-id"] = spec["explicit_fronting"].pop("member-001")
        spec["group_memberships"][0] = ("group-001", "shared-id", 1)
        spec["places"][1]["placeId"] = "shared-id"
        spec["account_placements"][3] = ("account-012", "place", "shared-id", "group", "group-002", 1)
        spec["place_memberships"] = [("shared-id", "member-003", 1)]
        spec["custom_fields"] = [
            system_models.member_field_rec("custom-field-001", "shared-id", "One", "Member field.", 1),
            system_models.anchor_field_rec(
                "custom-field-002", "place", "shared-id", "Two", "Place field.", 1),
        ]
        obj = system_models.assemble(spec)
        system_models.validate_references(obj)
        system_models.validate_custom_field_ownership(obj)
        self.assertEqual(_owner_rows(obj), [
            ("custom-field-001", 5, "member", "shared-id"),
            ("custom-field-002", 6, "place", "shared-id"),
        ])
        obj["account"]["customFields"][1]["objectType"] = "group"
        self._assert_rejected(obj, "owner group shared-id missing")

    def test_ownership_generation_is_deterministic(self):
        again = generate_system_models()
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                self.assertEqual(dump_system_model(obj), dump_system_model(again[name]))
                for f in _owned_fields(obj):
                    self.assertEqual(list(f), OWNED_FIELD_KEY_ORDER)
        keys = list(self.exports[EXAMPLE_012]["account"])
        self.assertEqual(
            keys[keys.index("members"):],
            ["members", "customFields", "anchors", "tree", "visibilityPolicies", "permissionPolicies"],
        )


class MemberCustomFieldRecordTests(unittest.TestCase):
    """Type 5 Member fields: value, rank, input trim, and stored-record rules."""

    @classmethod
    def setUpClass(cls):
        cls.exports = generate_system_models()
        cls.pluralbridge = _load_hyphen("gen-pluralbridge.py")

    def _copy(self, name=EXAMPLE_001):
        return copy.deepcopy(self.exports[name])

    def _member_fields(self, export):
        return [f for f in export["account"].get("customFields") or [] if f.get("customFieldTypeCode") == 5]

    def _assert_export_rejected(self, export, needle):
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(export, "probe")
        self.assertIn(needle, str(caught.exception))

    def test_fixture_member_fields_match_proposed_records(self):
        for name, obj in self.exports.items():
            example_id = obj["pluralBridgeExport"]["exampleId"]
            expected = EXPECTED_MEMBER_FIELDS.get(example_id, [])
            found = [
                (f["fieldId"], f["objectId"], f["fieldName"], f["description"], f["rank"])
                for f in self._member_fields(obj)
            ]
            with self.subTest(name=name):
                self.assertEqual(found, expected)
                for rec in self._member_fields(obj):
                    self.assertEqual(list(rec), OWNED_FIELD_KEY_ORDER)
                    self.assertEqual(rec["objectType"], "member")

    def test_duplicate_names_are_accepted(self):
        obj = self._copy()
        names = [f["fieldName"] for f in self._member_fields(obj)]
        self.assertEqual(names.count("Member Role"), 2)
        system_models.validate_export(obj, "duplicate-names")

        spec = system_models.spec_001()
        spec["custom_fields"].append(
            system_models.member_field_rec("custom-field-005", "member-002", "Member Role", "Mate", 1))
        other = system_models.assemble(spec)
        system_models.validate_export(other, "duplicate-across-members")
        self.assertEqual(
            [f["fieldName"] for f in other["account"]["customFields"] if f.get("objectId") == "member-002"],
            ["Member Role"],
        )

    def test_generation_trims_input_names(self):
        rec = system_models.member_field_rec(
            "custom-field-009", "member-001", "  Role  ", "Host", 1)
        self.assertEqual(rec["fieldName"], "Role")
        spec = system_models.spec_012()
        spec["custom_fields"][0] = system_models.member_field_rec(
            "custom-field-001", "member-001", "  Member Role  ", "Navigator", 1)
        obj = system_models.assemble(spec)
        self.assertEqual(obj["account"]["customFields"][0]["fieldName"], "Member Role")
        system_models.validate_export(obj, "trimmed-input")

    def test_accepted_stored_names_and_values(self):
        accepted_names = ("A", "x" * 510, "Role 😀", "Role\u00a0Name")
        for name in accepted_names:
            with self.subTest(name=name):
                self.assertIsNone(system_models.owned_field_error(name, "ok"))
        self.assertEqual(system_models._utf16_units("😀"), 2)
        self.assertIsNotNone(system_models.owned_field_error("😀" * 256, "ok"))
        for value in (None, "", "Blue", "tab\there"):
            with self.subTest(value=value):
                self.assertIsNone(system_models.owned_field_error("Role", value))

        spec = system_models.spec_012()
        spec["custom_fields"][0] = system_models.member_field_rec(
            "custom-field-001", "member-001", "x" * 510, "tab\tvalue", 1)
        obj = system_models.assemble(spec)
        system_models.validate_export(obj, "long-name-tab-value")

    def test_input_names_reject_tabs_and_line_breaks(self):
        for name in ("\tRole", "Role\t", "  Role\tName  ", "Role\n", "  Role\r  ",
                     "Role\u0085", "Role\u2028", "Role\u2029"):
            with self.subTest(name=repr(name)):
                with self.assertRaises(AssertionError):
                    system_models.member_field_rec(
                        "custom-field-009", "member-001", name, "Host", 1)

    def test_stored_names_reject_invalid_forms(self):
        cases = (
            ("", "non-blank"),
            ("   ", "trimmed"),
            (" Role", "trimmed"),
            ("Role ", "trimmed"),
            ("x" * 511, "UTF-16"),
            ("Ro\tle", "tab"),
            ("Ro\nle", "line break"),
            ("Ro\rle", "line break"),
            ("Ro\u0085le", "line break"),
            ("Ro\u2028le", "line break"),
            ("Ro\u2029le", "line break"),
        )
        for name, needle in cases:
            with self.subTest(name=repr(name)):
                obj = self._copy()
                obj["account"]["customFields"][1]["fieldName"] = name
                self._assert_export_rejected(obj, needle)
        obj = self._copy()
        obj["account"]["customFields"][1]["fieldName"] = None
        self._assert_export_rejected(obj, "fieldName must be a string")

    def test_values_reject_non_strings_and_line_breaks(self):
        for value in (1, True, ["Host"], {"text": "Host"}):
            with self.subTest(value=value):
                obj = self._copy()
                obj["account"]["customFields"][1]["description"] = value
                self._assert_export_rejected(obj, "null or a string")
        for value in ("a\nb", "a\rb", "a\u0085b", "a\u2028b", "a\u2029b"):
            with self.subTest(value=repr(value)):
                obj = self._copy()
                obj["account"]["customFields"][1]["description"] = value
                self._assert_export_rejected(obj, "line break")

    def test_rank_validation_allows_null_duplicates_and_gaps(self):
        obj = self._copy()
        fields = obj["account"]["customFields"]
        member_fields = [fields[1], fields[2], fields[3]]
        self.assertEqual({f["objectId"] for f in member_fields}, {"member-001"})
        self.assertEqual({f["objectType"] for f in member_fields}, {"member"})
        fields[1]["rank"] = None
        fields[2]["rank"] = 4
        fields[3]["rank"] = 4
        ranks = [f["rank"] for f in member_fields]
        self.assertEqual(ranks, [None, 4, 4])
        self.assertEqual(ranks.count(4), 2)
        self.assertNotIn(1, ranks)
        system_models.validate_owned_field_records(obj, "nullable-ranks")
        system_models.validate_export(obj, "nullable-ranks")

        for rank in (0, -1, 2147483648, "1", True, 1.5):
            with self.subTest(rank=rank):
                bad = self._copy()
                bad["account"]["customFields"][1]["rank"] = rank
                self._assert_export_rejected(bad, "rank must be null or an integer")

    def test_assemble_requires_generated_ranks_one_through_n(self):
        spec = system_models.spec_001()
        spec["custom_fields"][1]["rank"] = 2
        with self.assertRaises(AssertionError) as caught:
            system_models.assemble(spec)
        self.assertIn("generated ranks", str(caught.exception))

        spec = system_models.spec_001()
        spec["custom_fields"][2]["rank"] = None
        with self.assertRaises(AssertionError):
            system_models.assemble(spec)

    def test_shape_rejects_unexpected_type_5_properties(self):
        rec = system_models.member_field_rec(
            "custom-field-009", "member-001", "Member Role", "Host", 1)
        rec["fieldType"] = "text"
        with self.assertRaises(AssertionError) as caught:
            system_models._shape_custom_field(rec)
        self.assertIn("unexpected type 5 properties", str(caught.exception))
        self.assertIn("fieldType", str(caught.exception))

        spec = system_models.spec_001()
        spec["custom_fields"][1]["visibility"] = {"mode": "inherit"}
        with self.assertRaises(AssertionError) as caught:
            system_models.assemble(spec)
        self.assertIn("unexpected type 5 properties", str(caught.exception))
        self.assertIn("visibility", str(caught.exception))

    def test_legacy_properties_and_missing_keys_are_rejected(self):
        for key, value in (
            ("fieldType", "text"),
            ("supportsMarkdown", False),
            ("visibility", {"mode": "inherit"}),
            ("permissions", {"mode": "inherit"}),
        ):
            with self.subTest(key=key):
                obj = self._copy()
                obj["account"]["customFields"][1][key] = value
                self._assert_export_rejected(obj, key)
        for key in ("description", "rank"):
            with self.subTest(missing=key):
                obj = self._copy()
                del obj["account"]["customFields"][1][key]
                self._assert_export_rejected(obj, "missing")

    def test_validation_ignores_key_order(self):
        obj = self._copy()
        rec = obj["account"]["customFields"][1]
        obj["account"]["customFields"][1] = {key: rec[key] for key in reversed(list(rec))}
        self.assertNotEqual(list(obj["account"]["customFields"][1]), OWNED_FIELD_KEY_ORDER)
        system_models.validate_owned_field_records(obj, "reordered")
        system_models.validate_export(obj, "reordered")

    def test_feed_import_uses_owned_field_records(self):
        path = ROOT / "fixtures" / "model-feeds" / "pluralbridge" / "model-feed-multiple.json"
        export = json.loads(path.read_text(encoding="utf-8"))
        self.pluralbridge.check_import_export(export, "feed")
        fields = export["account"]["customFields"]
        self.assertTrue(fields)
        for rec in fields:
            self.assertIn(rec["customFieldTypeCode"], (5, 6))
            self.assertEqual(list(rec), OWNED_FIELD_KEY_ORDER)
            self.assertNotIn("visibility", rec)
            self.assertNotIn("permissions", rec)
        for member in export["account"]["members"]:
            self.assertNotIn("fieldIds", member)
        for anchor in export["account"]["anchors"]:
            self.assertNotIn("fieldIds", anchor)

    def test_member_field_generation_is_deterministic(self):
        again = generate_system_models()
        for name in (EXAMPLE_001, EXAMPLE_012):
            with self.subTest(name=name):
                self.assertEqual(
                    dump_system_model(self.exports[name]),
                    dump_system_model(again[name]),
                )
                for rec in self._member_fields(self.exports[name]):
                    self.assertEqual(list(rec), OWNED_FIELD_KEY_ORDER)


class AnchorCustomFieldRecordTests(unittest.TestCase):
    """Type 6 Anchor fields share the type 5 payload, value, rank, and validation rules."""

    @classmethod
    def setUpClass(cls):
        cls.exports = generate_system_models()
        cls.fixtures = {
            name: json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            for name in system_models.SYSTEM_MODEL_FILENAMES
        }

    def _copy(self, name=EXAMPLE_001):
        return copy.deepcopy(self.exports[name])

    def _anchor_fields(self, export):
        return [f for f in export["account"].get("customFields") or [] if f.get("customFieldTypeCode") == 6]

    def _assert_export_rejected(self, export, needle):
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(export, "probe")
        self.assertIn(needle, str(caught.exception))

    def test_fixture_anchor_fields_match_proposed_records(self):
        seen = []
        for name, obj in self.exports.items():
            example_id = obj["pluralBridgeExport"]["exampleId"]
            expected = EXPECTED_ANCHOR_FIELDS[example_id]
            found = [
                (f["fieldId"], f["objectType"], f["objectId"], f["fieldName"], f["description"], f["rank"])
                for f in self._anchor_fields(obj)
            ]
            with self.subTest(name=name):
                self.assertEqual(found, expected)
                self.assertEqual(self._anchor_fields(self.fixtures[name]), self._anchor_fields(obj))
                for rec in self._anchor_fields(obj):
                    self.assertEqual(list(rec), OWNED_FIELD_KEY_ORDER)
                    self.assertIn(rec["objectType"], ("system", "group", "place"))
            seen.extend(found)
        self.assertEqual(len(seen), 13)
        self.assertEqual({row[1] for row in seen}, {"system", "group", "place"})

    def test_type5_records_match_stage2_baseline(self):
        for name, obj in self.exports.items():
            type5 = [f for f in obj["account"].get("customFields") or [] if f.get("customFieldTypeCode") == 5]
            with self.subTest(name=name):
                self.assertEqual(type5, BASELINE_TYPE5_RECORDS.get(name, []))
                self.assertEqual(
                    [f for f in self.fixtures[name]["account"].get("customFields") or []
                     if f.get("customFieldTypeCode") == 5],
                    BASELINE_TYPE5_RECORDS.get(name, []),
                )

    def test_relationship_rows_match_stage3_baseline(self):
        total = 0
        for name, obj in self.exports.items():
            labels = [f for f in obj["account"].get("customFields") or [] if "customFieldTypeCode" not in f]
            rows = obj["account"].get("relationships") or []
            fixture_rows = self.fixtures[name]["account"].get("relationships") or []
            expected = BASELINE_RELATIONSHIP_ROWS.get(name, [])
            total += len(rows)
            with self.subTest(name=name):
                self.assertEqual(labels, [])
                self.assertEqual(_relationship_baseline(rows), expected)
                self.assertEqual(_relationship_baseline(fixture_rows), expected)
        self.assertEqual(total, 10)

    def test_one_anchor_can_own_multiple_fields(self):
        spec = system_models.spec_001()
        spec["custom_fields"].extend([
            system_models.anchor_field_rec(
                "custom-field-005", "system", "system-001", "System Role", None, 2),
            system_models.anchor_field_rec(
                "custom-field-006", "system", "system-001", "Motto", "tab\tvalue", 3),
        ])
        obj = system_models.assemble(spec)
        system_models.validate_export(obj, "anchor-multi-fields")
        owned = [f for f in obj["account"]["customFields"] if f.get("objectId") == "system-001"]
        self.assertEqual([f["fieldName"] for f in owned], ["System Role", "System Role", "Motto"])
        self.assertEqual([f["description"] for f in owned], ["Harbor", None, "tab\tvalue"])
        self.assertEqual([f["rank"] for f in owned], [1, 2, 3])

    def test_shared_name_value_and_trim_rules(self):
        rec = system_models.anchor_field_rec(
            "custom-field-009", "group", "group-001", "  Group Purpose  ", "Harbor", 1)
        self.assertEqual(rec["fieldName"], "Group Purpose")
        self.assertIsNone(system_models.owned_field_error("A", None))
        self.assertIsNone(system_models.owned_field_error("Role", "tab\there"))
        for name in ("\tRole", "Role\n", "  Role\tName  "):
            with self.subTest(name=repr(name)):
                with self.assertRaises(AssertionError):
                    system_models.anchor_field_rec(
                        "custom-field-009", "place", "place-001", name, "Hub", 1)
        obj = self._copy()
        obj["account"]["customFields"][0]["fieldName"] = " System Role"
        self._assert_export_rejected(obj, "trimmed")
        obj = self._copy()
        obj["account"]["customFields"][0]["description"] = "a\nb"
        self._assert_export_rejected(obj, "line break")

    def test_rank_validation_allows_null_duplicates_and_gaps(self):
        spec = system_models.spec_001()
        spec["custom_fields"].extend([
            system_models.anchor_field_rec(
                "custom-field-005", "system", "system-001", "Motto", "Harbor", 2),
            system_models.anchor_field_rec(
                "custom-field-006", "system", "system-001", "Watch", "Deck", 3),
        ])
        obj = system_models.assemble(spec)
        fields = [f for f in obj["account"]["customFields"] if f.get("objectId") == "system-001"]
        self.assertEqual({f["objectType"] for f in fields}, {"system"})
        fields[0]["rank"] = None
        fields[1]["rank"] = 4
        fields[2]["rank"] = 4
        ranks = [f["rank"] for f in fields]
        self.assertEqual(ranks, [None, 4, 4])
        system_models.validate_owned_field_records(obj, "anchor-nullable-ranks")
        system_models.validate_export(obj, "anchor-nullable-ranks")
        for rank in (0, -1, 2147483648, "1", True, 1.5):
            with self.subTest(rank=rank):
                bad = self._copy()
                bad["account"]["customFields"][0]["rank"] = rank
                self._assert_export_rejected(bad, "rank must be null or an integer")

    def test_assemble_scopes_ranks_to_owner_pair(self):
        spec = system_models.spec_012()
        spec["members"][0]["memberId"] = "shared-id"
        spec["explicit_fronting"]["shared-id"] = spec["explicit_fronting"].pop("member-001")
        spec["group_memberships"][0] = ("group-001", "shared-id", 1)
        spec["places"][1]["placeId"] = "shared-id"
        spec["account_placements"][3] = ("account-012", "place", "shared-id", "group", "group-002", 1)
        spec["place_memberships"] = [("shared-id", "member-003", 1)]
        spec["custom_fields"] = [
            system_models.member_field_rec("custom-field-001", "shared-id", "One", "Member field.", 1),
            system_models.anchor_field_rec(
                "custom-field-002", "place", "shared-id", "Two", "Place field.", 1),
        ]
        obj = system_models.assemble(spec)
        system_models.validate_references(obj, "rank-owner-pair")
        system_models.validate_custom_field_ownership(obj, "rank-owner-pair")
        system_models.validate_owned_field_records(obj, "rank-owner-pair")
        self.assertEqual(
            [(f["objectType"], f["objectId"], f["rank"]) for f in obj["account"]["customFields"]],
            [("member", "shared-id", 1), ("place", "shared-id", 1)],
        )

        spec = system_models.spec_001()
        spec["custom_fields"][0]["rank"] = 2
        with self.assertRaises(AssertionError) as caught:
            system_models.assemble(spec)
        self.assertIn("generated ranks", str(caught.exception))

    def test_shape_rejects_unexpected_type_6_properties(self):
        rec = system_models.anchor_field_rec(
            "custom-field-009", "system", "system-001", "System Role", "Harbor", 1)
        rec["fieldType"] = "text"
        with self.assertRaises(AssertionError) as caught:
            system_models._shape_custom_field(rec)
        self.assertIn("unexpected type 6 properties", str(caught.exception))
        self.assertIn("fieldType", str(caught.exception))

        spec = system_models.spec_001()
        spec["custom_fields"][0]["permissions"] = {"mode": "inherit"}
        with self.assertRaises(AssertionError) as caught:
            system_models.assemble(spec)
        self.assertIn("unexpected type 6 properties", str(caught.exception))
        self.assertIn("permissions", str(caught.exception))

    def test_legacy_properties_are_rejected_on_type_6(self):
        for key, value in (
            ("fieldType", "text"),
            ("supportsMarkdown", False),
            ("visibility", {"mode": "inherit"}),
            ("permissions", {"mode": "inherit"}),
        ):
            with self.subTest(key=key):
                obj = self._copy()
                obj["account"]["customFields"][0][key] = value
                self._assert_export_rejected(obj, key)

    def test_type_7_remains_reserved(self):
        obj = self._copy()
        obj["account"]["customFields"][0]["customFieldTypeCode"] = 7
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_custom_field_ownership(obj, "probe")
        self.assertIn("unsupported customFieldTypeCode", str(caught.exception))
        with self.assertRaises(AssertionError):
            system_models.validate_export(obj, "probe")
        with self.assertRaises(AssertionError):
            system_models.owned_field_rec(
                "custom-field-009", "account", "account-001", "Bad", "Bad owner.", 1)

    def test_validation_ignores_key_order(self):
        obj = self._copy()
        rec = obj["account"]["customFields"][0]
        obj["account"]["customFields"][0] = {key: rec[key] for key in reversed(list(rec))}
        self.assertNotEqual(list(obj["account"]["customFields"][0]), OWNED_FIELD_KEY_ORDER)
        system_models.validate_owned_field_records(obj, "reordered")
        system_models.validate_export(obj, "reordered")

    def test_anchor_field_generation_is_deterministic(self):
        again = generate_system_models()
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                self.assertEqual(dump_system_model(obj), dump_system_model(again[name]))
                for rec in self._anchor_fields(obj):
                    self.assertEqual(list(rec), OWNED_FIELD_KEY_ORDER)


def _inherit_relationship(**fields):
    return dict(fields)


class RelationshipRecordTests(unittest.TestCase):
    """Canonical type 1 and type 2 rows follow the global definition catalog."""

    @classmethod
    def setUpClass(cls):
        cls.exports = generate_system_models()

    def _copy(self, name=EXAMPLE_001):
        return copy.deepcopy(self.exports[name])

    def _probe(self, export, name="probe"):
        system_models.validate_references(export, name)
        system_models.validate_custom_field_ownership(export, name)
        system_models.validate_owned_field_records(export, name)
        system_models.validate_canonical_relationships(export, name)

    def _assert_rejected(self, export, needle):
        with self.assertRaises(AssertionError) as caught:
            self._probe(export)
        self.assertIn(needle, str(caught.exception))

    def test_definition_catalog_matches_global_types(self):
        self.assertEqual(
            system_models.RELATIONSHIP_DEFINITIONS,
            {
                1: {"evolving": "Evolving", "unknown": "Unknown", "archived": "Archived"},
                2: {
                    "friend": "Friend",
                    "sibling": "Sibling",
                    "associated": "Associated",
                    "related": "Related",
                },
            },
        )

    def test_migrated_rows_preserve_identity_meaning_endpoints_and_direction(self):
        total = 0
        for name, expected in BASELINE_RELATIONSHIP_ROWS.items():
            rows = self.exports[name]["account"]["relationships"]
            total += len(rows)
            with self.subTest(name=name):
                self.assertEqual(_relationship_baseline(rows), expected)
                for rec, baseline in zip(rows, expected):
                    relationship_id, meaning, source, target, direction = baseline
                    self.assertEqual(rec["relationshipId"], relationship_id)
                    self.assertEqual(rec["relationshipTypeCode"], meaning)
                    self.assertEqual(rec["sourceObjectType"], "system")
                    self.assertEqual(rec["sourceObjectId"], source)
                    if direction == "Myself":
                        self.assertEqual(rec["customFieldTypeCode"], 1)
                        self.assertIsNone(rec["targetObjectType"])
                        self.assertIsNone(rec["targetObjectId"])
                    else:
                        self.assertEqual(rec["customFieldTypeCode"], 2)
                        self.assertEqual(rec["targetObjectType"], "system")
                        self.assertEqual(rec["targetObjectId"], target)
        self.assertEqual(total, 10)

    def test_myself_flags_may_coexist_on_one_anchor(self):
        obj = self._copy("example-007-evolving-uncertain-relationship.json")
        obj["account"]["relationships"].append(_inherit_relationship(
            relationshipId="relationship-005",
            customFieldTypeCode=1,
            relationshipTypeCode="archived",
            sourceObjectType="system",
            sourceObjectId="system-002",
            targetObjectType=None,
            targetObjectId=None,
        ))
        self._probe(obj, "coexisting-myself-flags")

    def test_duplicate_myself_flag_is_rejected(self):
        obj = self._copy("example-007-evolving-uncertain-relationship.json")
        obj["account"]["relationships"].append(_inherit_relationship(
            relationshipId="relationship-005",
            customFieldTypeCode=1,
            relationshipTypeCode="evolving",
            sourceObjectType="system",
            sourceObjectId="system-002",
            targetObjectType=None,
            targetObjectId=None,
        ))
        self._assert_rejected(obj, "duplicate Myself flag")

    def test_member_archival_uses_is_archived(self):
        obj = self._copy("example-008-archived-system.json")
        archived = [m for m in obj["account"]["members"] if m["isArchived"]]
        self.assertEqual([m["memberId"] for m in archived], ["member-003", "member-004"])
        self._probe(obj, "member-is-archived")
        obj["account"]["relationships"].append(_inherit_relationship(
            relationshipId="relationship-002",
            customFieldTypeCode=1,
            relationshipTypeCode="archived",
            sourceObjectType="member",
            sourceObjectId="member-003",
            targetObjectType=None,
            targetObjectId=None,
        ))
        self._assert_rejected(obj, "Member archival uses isArchived")

    def test_anchor_archival_uses_type_1_row(self):
        obj = self._copy("example-008-archived-system.json")
        archived = obj["account"]["relationships"][0]
        self.assertEqual(archived["relationshipTypeCode"], "archived")
        self.assertEqual(archived["sourceObjectType"], "system")
        self._probe(obj, "anchor-archived")
        group = self._copy(EXAMPLE_012)
        group["account"]["relationships"] = [_inherit_relationship(
            relationshipId="relationship-001",
            customFieldTypeCode=1,
            relationshipTypeCode="archived",
            sourceObjectType="group",
            sourceObjectId="group-001",
            targetObjectType=None,
            targetObjectId=None,
        )]
        self._probe(group, "group-archived")
        place = self._copy(EXAMPLE_012)
        place["account"]["relationships"] = [_inherit_relationship(
            relationshipId="relationship-001",
            customFieldTypeCode=1,
            relationshipTypeCode="archived",
            sourceObjectType="place",
            sourceObjectId="place-001",
            targetObjectType=None,
            targetObjectId=None,
        )]
        self._probe(place, "place-archived")

    def test_member_to_member_friend_is_accepted(self):
        obj = self._copy()
        obj["account"]["relationships"] = [_inherit_relationship(
            relationshipId="relationship-001",
            customFieldTypeCode=2,
            relationshipTypeCode="friend",
            sourceObjectType="member",
            sourceObjectId="member-001",
            targetObjectType="member",
            targetObjectId="member-002",
        )]
        self._probe(obj, "member-friend")

    def test_member_and_anchor_other_combinations(self):
        members = self._copy()
        members["account"]["relationships"] = [_inherit_relationship(
            relationshipId="relationship-001",
            customFieldTypeCode=2,
            relationshipTypeCode="sibling",
            sourceObjectType="member",
            sourceObjectId="member-001",
            targetObjectType="member",
            targetObjectId="member-002",
        )]
        self._probe(members, "member-sibling")
        anchors = self._copy(EXAMPLE_012)
        anchors["account"]["relationships"] = [_inherit_relationship(
            relationshipId="relationship-001",
            customFieldTypeCode=2,
            relationshipTypeCode="related",
            sourceObjectType="group",
            sourceObjectId="group-001",
            targetObjectType="place",
            targetObjectId="place-001",
        )]
        self._probe(anchors, "group-place-related")

    def test_invalid_relationship_combinations_are_rejected(self):
        friend_anchors = self._copy(EXAMPLE_004)
        friend_anchors["account"]["relationships"][0]["relationshipTypeCode"] = "friend"
        self._assert_rejected(friend_anchors, "Friend is available only between Members")

        mixed = self._copy()
        mixed["account"]["relationships"] = [_inherit_relationship(
            relationshipId="relationship-001",
            customFieldTypeCode=2,
            relationshipTypeCode="related",
            sourceObjectType="member",
            sourceObjectId="member-001",
            targetObjectType="system",
            targetObjectId="system-001",
        )]
        self._assert_rejected(mixed, "Anchors relate to anchors; Members relate to Members")

        self_link = self._copy(EXAMPLE_004)
        self_link["account"]["relationships"][0]["targetObjectId"] = "system-001"
        self._assert_rejected(self_link, "two different objects")

        myself_target = self._copy("example-007-evolving-uncertain-relationship.json")
        myself_target["account"]["relationships"][0]["targetObjectType"] = "system"
        myself_target["account"]["relationships"][0]["targetObjectId"] = "system-001"
        self._assert_rejected(myself_target, "Type 1 requires a null target")

        other_null = self._copy(EXAMPLE_004)
        other_null["account"]["relationships"][0]["targetObjectType"] = None
        other_null["account"]["relationships"][0]["targetObjectId"] = None
        self._assert_rejected(other_null, "Type 2 requires a target")

        unknown = self._copy(EXAMPLE_004)
        unknown["account"]["relationships"][0]["relationshipTypeCode"] = "parent"
        self._assert_rejected(unknown, "unsupported relationshipTypeCode")

        missing = self._copy(EXAMPLE_004)
        missing["account"]["relationships"][0]["sourceObjectId"] = "system-999"
        self._assert_rejected(missing, "missing")

        duplicate_pair = self._copy(EXAMPLE_004)
        duplicate_pair["account"]["relationships"].append(_inherit_relationship(
            relationshipId="relationship-005",
            customFieldTypeCode=2,
            relationshipTypeCode="related",
            sourceObjectType="system",
            sourceObjectId="system-001",
            targetObjectType="system",
            targetObjectId="system-002",
        ))
        self._assert_rejected(duplicate_pair, "duplicate directed pair")

        legacy = self._copy(EXAMPLE_004)
        legacy["account"]["relationships"][0]["fieldId"] = "custom-field-001"
        self._assert_rejected(legacy, "fieldId")

        reserved = self._copy(EXAMPLE_004)
        reserved["account"]["relationships"][0]["customFieldTypeCode"] = 7
        self._assert_rejected(reserved, "unsupported customFieldTypeCode")

    def test_validation_ignores_key_order(self):
        obj = self._copy(EXAMPLE_004)
        rec = obj["account"]["relationships"][0]
        obj["account"]["relationships"][0] = {key: rec[key] for key in reversed(list(rec))}
        self.assertNotEqual(list(obj["account"]["relationships"][0]), RELATIONSHIP_KEY_ORDER)
        system_models.validate_canonical_relationships(obj, "reordered")
        system_models.validate_export(obj, "reordered")

    def test_feed_import_uses_canonical_relationship_shape(self):
        path = ROOT / "fixtures" / "model-feeds" / "pluralbridge" / "model-feed-multiple.json"
        export = json.loads(path.read_text(encoding="utf-8"))
        system_models.validate_references(export, "feed")
        system_models.validate_canonical_relationships(export, "feed")
        rows = export["account"]["relationships"]
        self.assertTrue(rows)
        for rec in rows:
            self.assertEqual(list(rec), RELATIONSHIP_KEY_ORDER)
            self.assertNotIn("sourceAnchorId", rec)
            self.assertNotIn("fieldId", rec)
            self.assertNotIn("targetAnchorId", rec)
            _assert_no_embedded_policy(self, rec)

    def test_relationship_generation_is_deterministic(self):
        again = generate_system_models()
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                self.assertEqual(
                    obj["account"].get("relationships") or [],
                    again[name]["account"].get("relationships") or [],
                )
                for rec in obj["account"].get("relationships") or []:
                    self.assertEqual(list(rec), RELATIONSHIP_KEY_ORDER)

    def _spec_relationship(self):
        return {
            "relationshipId": "relationship-003",
            "customFieldTypeCode": 2,
            "relationshipTypeCode": "sibling",
            "sourceObjectType": "system",
            "sourceObjectId": "system-001",
            "targetObjectType": "system",
            "targetObjectId": "system-002",
        }

    def test_shape_defaults_omitted_policies_to_inherit(self):
        shaped = system_models._shape_canonical_relationship(self._spec_relationship(), 1)
        _assert_no_embedded_policy(self, shaped)
        self.assertEqual(list(shaped), RELATIONSHIP_KEY_ORDER)

    def test_shape_accepts_explicit_inherit_policies(self):
        spec = self._spec_relationship()
        spec.update(system_models.inherit_policy())
        shaped = system_models._shape_canonical_relationship(spec, 1)
        _assert_no_embedded_policy(self, shaped)
        self.assertEqual(
            {key: spec[key] for key in system_models.POLICY_KEYS},
            system_models.inherit_policy(),
        )

    def test_shape_rejects_unsupported_policies(self):
        unsupported = (
            {"visibility": {"mode": "explicit", "value": "self"}},
            {"permissions": {"mode": "unset"}},
            {"visibilityMode": "inherit", "visibilityTypeId": 1,
             "permissionMode": "inherit", "permissionCode": None},
            {"visibilityMode": "explicit", "visibilityTypeId": 4,
             "permissionMode": "inherit", "permissionCode": None},
            {"visibilityMode": "explicit", "visibilityTypeId": 1,
             "permissionMode": "explicit", "permissionCode": "read"},
        )
        for patch in unsupported:
            with self.subTest(patch=patch):
                spec = self._spec_relationship()
                spec.update(patch)
                with self.assertRaises(AssertionError):
                    system_models._shape_canonical_relationship(spec, 1)

    def test_assemble_defaults_omitted_policies_and_accepts_inherit(self):
        omitted = system_models.spec_004()
        assembled = system_models.assemble(omitted)
        for rec in assembled["account"]["relationships"]:
            _assert_no_embedded_policy(self, rec)
            _assert_inherit_policy(self, _combined_policy(
                assembled["account"],
                policyScope="otherRelationship",
                relationshipId=rec["relationshipId"],
            ))

        supplied = system_models.spec_004()
        for rec in supplied["relationships"]:
            rec.update(system_models.inherit_policy())
        assembled = system_models.assemble(supplied)
        for rec in assembled["account"]["relationships"]:
            _assert_no_embedded_policy(self, rec)
            _assert_inherit_policy(self, _combined_policy(
                assembled["account"],
                policyScope="otherRelationship",
                relationshipId=rec["relationshipId"],
            ))

    def test_assemble_rejects_unsupported_policies(self):
        spec = system_models.spec_004()
        spec["relationships"][0]["visibility"] = {"mode": "explicit", "value": "self"}
        with self.assertRaises(AssertionError) as caught:
            system_models.assemble(spec)
        self.assertIn("legacy visibility", str(caught.exception))
        self.assertEqual(
            spec["relationships"][0]["visibility"],
            {"mode": "explicit", "value": "self"},
        )

        spec = system_models.spec_004()
        spec["relationships"][0].update({
            "visibilityMode": "explicit",
            "visibilityTypeId": 4,
            "permissionMode": "inherit",
            "permissionCode": None,
        })
        with self.assertRaises(AssertionError) as caught:
            system_models.assemble(spec)
        self.assertIn("explicit visibility", str(caught.exception))

    def test_stored_records_reject_unsupported_policies(self):
        for patch, needle in (
            ({"visibility": {"mode": "explicit", "value": "self"}}, "visibility"),
            ({"permissionMode": "unset", "permissionCode": "viewer"}, "permissionMode"),
            ({"visibilityMode": "explicit", "visibilityTypeId": 4}, "visibilityMode"),
        ):
            with self.subTest(patch=patch):
                obj = self._copy(EXAMPLE_004)
                obj["account"]["relationships"][0].update(patch)
                self._assert_rejected(obj, needle)

    def test_canonical_identifiers_must_be_nonempty_strings(self):
        malformed = ([], {}, 1, True, False, "")
        for value in malformed:
            with self.subTest(field="relationshipId", value=value):
                obj = self._copy(EXAMPLE_004)
                obj["account"]["relationships"][0]["relationshipId"] = value
                with self.assertRaises(AssertionError) as caught:
                    system_models.validate_references(obj, "probe")
                self.assertIn("relationshipId must be a non-empty string", str(caught.exception))
            with self.subTest(field="sourceObjectId", value=value):
                obj = self._copy(EXAMPLE_004)
                obj["account"]["relationships"][0]["sourceObjectId"] = value
                with self.assertRaises(AssertionError) as caught:
                    system_models.validate_references(obj, "probe")
                self.assertIn("sourceObjectId must be a non-empty string", str(caught.exception))
            with self.subTest(field="targetObjectId", value=value):
                obj = self._copy(EXAMPLE_004)
                obj["account"]["relationships"][0]["targetObjectId"] = value
                with self.assertRaises(AssertionError) as caught:
                    system_models.validate_references(obj, "probe")
                self.assertIn("targetObjectId must be a non-empty string", str(caught.exception))

        myself = self._copy("example-007-evolving-uncertain-relationship.json")
        myself["account"]["relationships"][0]["targetObjectId"] = None
        myself["account"]["relationships"][0]["targetObjectType"] = None
        system_models.validate_references(myself, "null-target")


class PolicyContractTests(unittest.TestCase):
    """PluralBridge policy modes, values, ownership, and repeated placements."""

    @classmethod
    def setUpClass(cls):
        cls.exports = generate_system_models()

    def _copy(self, name=EXAMPLE_001):
        return copy.deepcopy(self.exports[name])

    def test_catalog_and_permission_codes(self):
        self.assertEqual(
            {type_id: names[0] for type_id, names in system_models.VISIBILITY_CATALOG.items()},
            {
                1: "ONLY_YOU",
                2: "TRUSTED_FRIENDS",
                3: "ALL_FRIENDS",
                4: "SELECTED_PEOPLE",
                5: "THERAPISTS",
                6: "PHYSICIANS",
                7: "FAMILY_MEMBERS",
                8: "PARTNERS",
                9: "CAREGIVERS",
            },
        )
        self.assertEqual(system_models.EXPLICIT_VISIBILITY_TYPE_IDS, (1, 2, 3, 5, 6, 7, 8, 9))
        self.assertEqual(system_models.PERMISSION_CODES, ("viewer", "editor", "manager", "owner"))
        self.assertEqual(system_models.POLICY_MODES, ("unset", "inherit", "explicit"))

    def test_valid_policy_modes_and_values(self):
        valid = [
            system_models.inherit_policy(),
            {
                "visibilityMode": "unset",
                "visibilityTypeId": None,
                "permissionMode": "unset",
                "permissionCode": None,
            },
        ]
        for type_id in system_models.EXPLICIT_VISIBILITY_TYPE_IDS:
            for code in system_models.PERMISSION_CODES:
                valid.append({
                    "visibilityMode": "explicit",
                    "visibilityTypeId": type_id,
                    "permissionMode": "explicit",
                    "permissionCode": code,
                })
        for policy in valid:
            with self.subTest(policy=policy):
                self.assertIsNone(system_models.policy_error(policy, "probe"))
                obj = self._copy()
                vis = _policy_record(
                    obj["account"], "visibilityPolicies",
                    policyScope="anchor", anchorId=obj["account"]["anchors"][0]["anchorId"])
                perm = _policy_record(
                    obj["account"], "permissionPolicies",
                    policyScope="anchor", anchorId=obj["account"]["anchors"][0]["anchorId"])
                vis["visibilityMode"] = policy["visibilityMode"]
                vis["visibilityTypeId"] = policy["visibilityTypeId"]
                perm["permissionMode"] = policy["permissionMode"]
                perm["permissionCode"] = policy["permissionCode"]
                system_models.validate_export(obj, "valid-anchor-policy")

    def test_invalid_policy_modes_and_values(self):
        invalid = (
            ({"visibilityMode": "shared"}, "visibilityMode"),
            ({"permissionMode": "role"}, "permissionMode"),
            ({"visibilityMode": "inherit", "visibilityTypeId": 1}, "null visibilityTypeId"),
            ({"visibilityMode": "unset", "visibilityTypeId": 1}, "null visibilityTypeId"),
            ({"permissionMode": "inherit", "permissionCode": "viewer"}, "null permissionCode"),
            ({"permissionMode": "unset", "permissionCode": "viewer"}, "null permissionCode"),
            ({"visibilityMode": "explicit", "visibilityTypeId": None}, "explicit visibility"),
            ({"visibilityMode": "explicit", "visibilityTypeId": 4}, "explicit visibility"),
            ({"visibilityMode": "explicit", "visibilityTypeId": 10}, "explicit visibility"),
            ({"permissionMode": "explicit", "permissionCode": None}, "explicit permission"),
            ({"permissionMode": "explicit", "permissionCode": "read"}, "explicit permission"),
            ({"visibility": {"mode": "inherit"}}, "legacy visibility"),
        )
        for patch, needle in invalid:
            with self.subTest(patch=patch):
                rec = system_models.inherit_policy()
                rec.update(patch)
                error = system_models.policy_error(rec, "probe")
                self.assertIsNotNone(error)
                self.assertIn(needle, error)
                obj = self._copy()
                vis = _policy_record(
                    obj["account"], "visibilityPolicies",
                    policyScope="anchor", anchorId=obj["account"]["anchors"][0]["anchorId"])
                perm = _policy_record(
                    obj["account"], "permissionPolicies",
                    policyScope="anchor", anchorId=obj["account"]["anchors"][0]["anchorId"])
                if "visibility" in patch or "visibilityMode" in patch or "visibilityTypeId" in patch:
                    vis.update({key: patch[key] for key in patch if key.startswith("visibility")})
                if "permissions" in patch or "permissionMode" in patch or "permissionCode" in patch:
                    perm.update({key: patch[key] for key in patch if key.startswith("permission")})
                with self.assertRaises(AssertionError) as caught:
                    system_models.validate_export(obj, "invalid-anchor-policy")
                self.assertTrue(
                    needle in str(caught.exception) or "unexpected keys" in str(caught.exception)
                    or "must not carry" in str(caught.exception)
                )

    def test_policy_ownership(self):
        obj = self._copy()
        account = obj["account"]
        for key in system_models.POLICY_KEYS:
            self.assertNotIn(key, account)
        scopes = {rec["policyScope"] for rec in account["visibilityPolicies"]}
        self.assertEqual(scopes, {"anchor", "memberPlacement"})
        for rec in account["anchors"]:
            _assert_no_embedded_policy(self, rec)
            _policy_record(account, "visibilityPolicies", policyScope="anchor", anchorId=rec["anchorId"])
            _policy_record(account, "permissionPolicies", policyScope="anchor", anchorId=rec["anchorId"])
        for rec in account["members"]:
            for key in system_models.POLICY_KEYS:
                self.assertNotIn(key, rec)
        for rec in account.get("notes") or []:
            for key in system_models.POLICY_KEYS:
                self.assertNotIn(key, rec)
        for rec in account.get("customFields") or []:
            for key in system_models.POLICY_KEYS:
                self.assertNotIn(key, rec)
        for node in system_models.walk_tree(account["tree"]):
            for occ in node.get("members") or []:
                _assert_no_embedded_policy(self, occ)
                _policy_record(
                    account, "visibilityPolicies",
                    policyScope="memberPlacement",
                    anchorId=node["anchorId"],
                    memberId=occ["memberId"],
                )

        account_policy = self._copy()
        account_policy["account"].update(system_models.inherit_policy())
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(account_policy, "account-policy")
        self.assertIn("account must not carry", str(caught.exception))

        member_policy = self._copy()
        member_policy["account"]["members"][0].update(system_models.inherit_policy())
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(member_policy, "member-policy")
        self.assertIn("member member-001 must not carry", str(caught.exception))

        note_policy = self._copy()
        note_policy["account"]["notes"][0].update(system_models.inherit_policy())
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(note_policy, "note-policy")
        self.assertIn("note note-001 must not carry", str(caught.exception))

        embedded_anchor = self._copy()
        embedded_anchor["account"]["anchors"][0].update(system_models.inherit_policy())
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(embedded_anchor, "anchor-embedded-policy")
        self.assertIn("must not carry", str(caught.exception))

        missing_anchor = self._copy()
        missing_anchor["account"]["visibilityPolicies"] = [
            rec for rec in missing_anchor["account"]["visibilityPolicies"]
            if not (rec["policyScope"] == "anchor" and rec["anchorId"] == missing_anchor["account"]["anchors"][0]["anchorId"])
        ]
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(missing_anchor, "anchor-missing-policy")
        self.assertIn("missing owners", str(caught.exception))

    def test_all_four_policy_ownership_scopes(self):
        myself = self._copy("example-007-evolving-uncertain-relationship.json")
        other = self._copy("example-004-sibling-systems.json")
        self.assertEqual(
            {rec["policyScope"] for rec in myself["account"]["visibilityPolicies"]},
            {"anchor", "memberPlacement", "myselfRelationship"},
        )
        self.assertEqual(
            {rec["policyScope"] for rec in other["account"]["permissionPolicies"]},
            {"anchor", "memberPlacement", "otherRelationship"},
        )
        myself_vis = [
            rec for rec in myself["account"]["visibilityPolicies"]
            if rec["policyScope"] == "myselfRelationship"
        ]
        self.assertEqual(len(myself_vis), 1)
        self.assertEqual(myself_vis[0]["sourceObjectType"], "system")
        self.assertEqual(myself_vis[0]["sourceObjectId"], "system-002")
        other_ids = [
            rec["relationshipId"] for rec in other["account"]["permissionPolicies"]
            if rec["policyScope"] == "otherRelationship"
        ]
        self.assertEqual(other_ids, [rec["relationshipId"] for rec in other["account"]["relationships"]])

    def test_repeated_member_placements_keep_independent_policies(self):
        obj = self._copy()
        placements = []
        for node in system_models.walk_tree(obj["account"]["tree"]):
            for occ in node.get("members") or []:
                if occ["memberId"] == "member-001":
                    placements.append(node["anchorId"])
        self.assertEqual(placements, ["system-001", "group-001", "group-003"])
        first_vis = _policy_record(
            obj["account"], "visibilityPolicies",
            policyScope="memberPlacement", anchorId="system-001", memberId="member-001")
        first_perm = _policy_record(
            obj["account"], "permissionPolicies",
            policyScope="memberPlacement", anchorId="system-001", memberId="member-001")
        second_vis = _policy_record(
            obj["account"], "visibilityPolicies",
            policyScope="memberPlacement", anchorId="group-001", memberId="member-001")
        second_perm = _policy_record(
            obj["account"], "permissionPolicies",
            policyScope="memberPlacement", anchorId="group-001", memberId="member-001")
        first_vis.update({"visibilityMode": "explicit", "visibilityTypeId": 1})
        first_perm.update({"permissionMode": "explicit", "permissionCode": "viewer"})
        second_vis.update({"visibilityMode": "explicit", "visibilityTypeId": 5})
        second_perm.update({"permissionMode": "explicit", "permissionCode": "editor"})
        system_models.validate_export(obj, "independent-placements")
        member = next(rec for rec in obj["account"]["members"] if rec["memberId"] == "member-001")
        for key in system_models.POLICY_KEYS:
            self.assertNotIn(key, member)
        self.assertEqual(first_vis["visibilityTypeId"], 1)
        self.assertEqual(second_vis["visibilityTypeId"], 5)
        _assert_inherit_policy(self, _combined_policy(
            obj["account"],
            policyScope="memberPlacement",
            anchorId="group-003",
            memberId="member-001",
        ))

    def test_myself_policies_are_shared_by_source(self):
        obj = self._copy("example-007-evolving-uncertain-relationship.json")
        rows = obj["account"]["relationships"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["sourceObjectId"], rows[1]["sourceObjectId"])
        myself_vis = [
            rec for rec in obj["account"]["visibilityPolicies"]
            if rec["policyScope"] == "myselfRelationship"
        ]
        myself_perm = [
            rec for rec in obj["account"]["permissionPolicies"]
            if rec["policyScope"] == "myselfRelationship"
        ]
        self.assertEqual(len(myself_vis), 1)
        self.assertEqual(len(myself_perm), 1)
        myself_vis[0].update({"visibilityMode": "explicit", "visibilityTypeId": 2})
        myself_perm[0].update({"permissionMode": "explicit", "permissionCode": "manager"})
        system_models.validate_policies(obj, "myself-shared-ok")
        duplicate = self._copy("example-007-evolving-uncertain-relationship.json")
        duplicate["account"]["visibilityPolicies"].append(dict(myself_vis[0]))
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_policies(duplicate, "myself-duplicate")
        self.assertIn("duplicate visibilityPolicies owner", str(caught.exception))

    def test_other_relationship_policies_belong_to_each_row(self):
        obj = self._copy("example-004-sibling-systems.json")
        rows = obj["account"]["relationships"]
        self.assertEqual(len(rows), 2)
        first_vis = _policy_record(
            obj["account"], "visibilityPolicies",
            policyScope="otherRelationship", relationshipId=rows[0]["relationshipId"])
        first_perm = _policy_record(
            obj["account"], "permissionPolicies",
            policyScope="otherRelationship", relationshipId=rows[0]["relationshipId"])
        first_vis.update({"visibilityMode": "explicit", "visibilityTypeId": 3})
        first_perm.update({"permissionMode": "explicit", "permissionCode": "owner"})
        system_models.validate_policies(obj, "other-row-policy")
        _assert_inherit_policy(self, _combined_policy(
            obj["account"],
            policyScope="otherRelationship",
            relationshipId=rows[1]["relationshipId"],
        ))

    def test_visibility_and_permission_collections_are_independent(self):
        obj = self._copy()
        vis = _policy_record(
            obj["account"], "visibilityPolicies",
            policyScope="anchor", anchorId=obj["account"]["anchors"][0]["anchorId"])
        perm = _policy_record(
            obj["account"], "permissionPolicies",
            policyScope="anchor", anchorId=obj["account"]["anchors"][0]["anchorId"])
        vis.update({"visibilityMode": "explicit", "visibilityTypeId": 8})
        system_models.validate_export(obj, "independent-visibility")
        self.assertEqual(perm["permissionMode"], "inherit")
        self.assertIsNone(perm["permissionCode"])
        perm.update({"permissionMode": "explicit", "permissionCode": "manager"})
        system_models.validate_export(obj, "independent-permission")
        self.assertEqual(vis["visibilityTypeId"], 8)
        self.assertEqual(perm["permissionCode"], "manager")
        for rec in obj["account"]["visibilityPolicies"]:
            self.assertNotIn("permissionMode", rec)
            self.assertNotIn("permissionCode", rec)
        for rec in obj["account"]["permissionPolicies"]:
            self.assertNotIn("visibilityMode", rec)
            self.assertNotIn("visibilityTypeId", rec)

    def test_relocated_canonical_policies_match_stage6_inherit_values(self):
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                account = obj["account"]
                self.assertEqual(
                    len(account["visibilityPolicies"]),
                    len(account["permissionPolicies"]),
                )
                for vis, perm in zip(account["visibilityPolicies"], account["permissionPolicies"]):
                    self.assertEqual(
                        system_models.policy_owner_key(vis),
                        system_models.policy_owner_key(perm),
                    )
                    _assert_inherit_policy(self, {
                        "visibilityMode": vis["visibilityMode"],
                        "visibilityTypeId": vis["visibilityTypeId"],
                        "permissionMode": perm["permissionMode"],
                        "permissionCode": perm["permissionCode"],
                    })

    def test_duplicate_and_invalid_policy_owners_are_rejected(self):
        duplicate = self._copy()
        duplicate["account"]["visibilityPolicies"].append(
            dict(duplicate["account"]["visibilityPolicies"][0]))
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(duplicate, "duplicate-policy")
        self.assertIn("duplicate visibilityPolicies owner", str(caught.exception))

        missing_owner = self._copy()
        missing_owner["account"]["visibilityPolicies"][0]["anchorId"] = "system-999"
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(missing_owner, "missing-policy-owner")
        self.assertIn("missing", str(caught.exception))

        embedded = self._copy()
        embedded["account"]["tree"][0]["members"][0].update(system_models.inherit_policy())
        with self.assertRaises(AssertionError) as caught:
            system_models.validate_export(embedded, "embedded-placement-policy")
        self.assertIn("must not carry", str(caught.exception))

    def test_policy_generation_is_deterministic(self):
        again = generate_system_models()
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                self.assertEqual(
                    obj["account"]["visibilityPolicies"],
                    again[name]["account"]["visibilityPolicies"],
                )
                self.assertEqual(
                    obj["account"]["permissionPolicies"],
                    again[name]["account"]["permissionPolicies"],
                )


class SimplyPluralRegressionTests(unittest.TestCase):
    """Aurora's official export stays sorted-key JSON and keeps its collection shape."""
    def test_official_export_shape(self):
        export = simplyplural_official()
        self.assertEqual(len(export["members"]), 5)
        self.assertEqual(len(export["groups"]), 6)
        open_fronts = [e for e in export["frontHistory"] if "endTime" not in e]
        self.assertEqual(len(open_fronts), 2)
        self.assertTrue(all(m["_id"].startswith("synthetic-") for m in export["members"]))

    def test_aurora_note_ownership_markdown_and_manifest(self):
        export = simplyplural_official()
        notes = {note["_id"]: note for note in export["notes"]}
        self.assertEqual(list(notes), [
            "synthetic-note-0001", "synthetic-note-0002",
            "synthetic-note-0003", "synthetic-note-0004",
        ])
        self.assertEqual(len(set(notes)), 4)
        owners = {}
        for note in notes.values():
            owners.setdefault(note["member"], 0)
            owners[note["member"]] += 1
        self.assertEqual(owners, {
            "synthetic-member-0001": 3,
            "synthetic-member-0002": 1,
        })
        self.assertEqual(notes["synthetic-note-0001"]["member"], "synthetic-member-0001")
        self.assertEqual(notes["synthetic-note-0002"]["member"], "synthetic-member-0002")
        self.assertEqual(notes["synthetic-note-0003"]["member"], "synthetic-member-0001")
        self.assertEqual(notes["synthetic-note-0004"]["member"], "synthetic-member-0001")
        self.assertEqual(notes["synthetic-note-0002"]["title"], "")
        rendered = notes["synthetic-note-0001"]
        self.assertIs(rendered["supportMarkdown"], True)
        for token in ("## Fictional heading", "**bold**", "*italic*", "- First fictional item"):
            self.assertIn(token, rendered["note"])
        literal = notes["synthetic-note-0003"]
        self.assertIs(literal["supportMarkdown"], False)
        for token in ("# not a heading", "**not bold**", "*not italic*", "- not a list item"):
            self.assertIn(token, literal["note"])
        self.assertIsNone(notes["synthetic-note-0004"]["supportMarkdown"])
        for note in notes.values():
            self.assertIsInstance(note["color"], str)
            self.assertIsInstance(note["date"], int)
            self.assertIsInstance(note["lastOperationTime"], int)
            self.assertGreater(note["lastOperationTime"], note["date"])
        files = pluralbridge_files()
        manifest = files["manifest.json"]
        self.assertEqual(manifest, notes_file_manifest({
            path: [(rec["id"], rec["content"]) for rec in wrapped]
            for path, wrapped in files.items() if path.startswith("notes/")
        }))
        self.assertEqual(
            [(entry["filename"], entry["member_id"], entry["note_count"]) for entry in manifest["files"]],
            [
                ("notes/1.json", "synthetic-member-0001", 1),
                ("notes/2.json", "synthetic-member-0002", 1),
                ("notes/3.json", "synthetic-member-0001", 1),
                ("notes/4.json", "synthetic-member-0001", 1),
            ],
        )
        self.assertIn("manifest.json", files)
        for entry in manifest["files"]:
            members = {rec["content"]["member"] for rec in files[entry["filename"]]}
            self.assertEqual(members, {entry["member_id"]})
            self.assertEqual(len(files[entry["filename"]]), entry["note_count"])
        by_id = {
            rec["id"]: rec["content"]
            for path, wrapped in files.items() if path.startswith("notes/")
            for rec in wrapped
        }
        self.assertEqual(set(by_id), set(notes))
        for note_id, content in by_id.items():
            official = dict(notes[note_id])
            official.pop("_id")
            self.assertEqual(content, official)
        renamed = {
            "notes/z-last.json": [(rec["id"], rec["content"]) for rec in files["notes/1.json"]],
            "notes/a-first.json": [(rec["id"], rec["content"]) for rec in files["notes/2.json"]],
        }
        renamed_manifest = notes_file_manifest(renamed)
        self.assertEqual(
            [(entry["filename"], entry["member_id"], entry["note_count"]) for entry in renamed_manifest["files"]],
            [
                ("notes/a-first.json", "synthetic-member-0002", 1),
                ("notes/z-last.json", "synthetic-member-0001", 1),
            ],
        )
        mixed = {"notes/mixed.json": renamed["notes/a-first.json"] + renamed["notes/z-last.json"]}
        with self.assertRaises(AssertionError):
            notes_file_manifest(mixed)
        wrong_owner = copy.deepcopy(manifest)
        wrong_owner["files"][0]["member_id"] = "synthetic-member-0002"
        self.assertNotEqual(wrong_owner, notes_file_manifest({
            path: [(rec["id"], rec["content"]) for rec in wrapped]
            for path, wrapped in files.items() if path.startswith("notes/")
        }))
        wrong_count = copy.deepcopy(manifest)
        wrong_count["files"][0]["note_count"] = 9
        self.assertNotEqual(wrong_count, manifest)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "pluralbridge"
            for path, obj in files.items():
                target = folder / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(dump(obj).encode("utf-8"))
            entries = {path: dump(obj) for path, obj in files.items()}
            first_zip = root / "pluralbridge-export.zip"
            second_zip = root / "pluralbridge-export-again.zip"
            write_zip(str(first_zip), entries)
            write_zip(str(second_zip), {path: dump(obj) for path, obj in pluralbridge_files().items()})
            self.assertEqual(first_zip.read_bytes(), second_zip.read_bytes())
            with zipfile.ZipFile(first_zip) as archive:
                self.assertEqual(sorted(archive.namelist()), sorted(files))
                for name in files:
                    self.assertEqual(archive.read(name), (folder / name).read_bytes())
                self.assertEqual(archive.read("manifest.json"), (folder / "manifest.json").read_bytes())

    def test_dump_is_deterministic(self):
        export = simplyplural_official()
        self.assertEqual(dump(export), dump(simplyplural_official()))


class SystemModelDeterminismTests(unittest.TestCase):
    """A second in-memory generation matches the first. Insertion order is part of the text."""
    def test_system_models_are_deterministic(self):
        first = generate_system_models()
        second = generate_system_models()
        self.assertEqual(list(first), list(second))
        for name in first:
            with self.subTest(name=name):
                self.assertEqual(dump_system_model(first[name]), dump_system_model(second[name]))


def _load_hyphen(filename):
    spec = importlib.util.spec_from_file_location(filename.replace("-", "_").replace(".py", ""), ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AnchorNoteReferenceTests(unittest.TestCase):
    """Place, System, and Group notes stay on the anchor that cited them."""

    @classmethod
    def setUpClass(cls):
        cls.engine = _load_hyphen("gen-import-engine.py")
        cls.pluralbridge = _load_hyphen("gen-pluralbridge.py")
        cls.simplyplural = _load_hyphen("gen-simplyplural.py")
        cls.pluralport = _load_hyphen("gen-pluralport.py")
        cls.pluralkit = _load_hyphen("gen-pluralkit.py")

    def _parse(self, text):
        return self.engine._Parser("feed.txt", text).parse()

    def test_anchor_notes_are_separate_from_member_notes(self):
        model = self._parse("""
Account
[
  name: n
  email: n@example.org
  Place: Hub
  [
    note: placeNote
    note: placeNote
    note: laterNote
  ]
  System: Harbor
  [
    note: sysNote
    Member: Ada
    [
      note: memberNote
      note: placeNote
    ]
  ]
  Group: Theatre
  [
    note: groupNote
  ]
  Notes
  [
    Note:placeNote 'place body'
    Note:laterNote 'later body'
    Note:sysNote 'system body'
    Note:groupNote 'group body'
    Note:memberNote 'member body'
  ]
]
""")
        by_name = {anchor["name"]: anchor for anchor in model["anchors"]}
        self.assertEqual(by_name["Hub"]["note_refs"], ["placeNote", "laterNote"])
        self.assertEqual(by_name["Harbor"]["note_refs"], ["sysNote"])
        self.assertEqual(by_name["Theatre"]["note_refs"], ["groupNote"])
        ada = model["members"][0]
        self.assertEqual(ada["note_refs"], ["memberNote", "placeNote"])
        self.assertNotIn("groupNote", ada["note_refs"])
        self.assertNotIn("sysNote", ada["note_refs"])
        self.assertNotIn("memberNote", by_name["Hub"]["note_refs"])

        export, _gaps = self.pluralbridge.render_import_model(model)
        self.pluralbridge.check_import_export(export, "feed.txt")
        anchors = {anchor["name"]: anchor for anchor in export["account"]["anchors"]}
        self.assertEqual(anchors["Theatre"]["noteIds"], ["groupNote"])
        self.assertEqual(anchors["Hub"]["noteIds"], ["placeNote", "laterNote"])
        self.assertEqual(anchors["Harbor"]["noteIds"], ["sysNote"])
        note_ids = [note["noteId"] for note in export["account"]["notes"]]
        self.assertIn("groupNote", note_ids)
        members = {member["displayName"]: member for member in export["account"]["members"]}
        self.assertEqual(members["Ada"]["noteIds"], ["memberNote", "placeNote"])
        self.assertNotIn("groupNote", members["Ada"]["noteIds"])
        for node in system_models.walk_tree(export["account"]["tree"]):
            self.assertNotIn("noteIds", node)

    def test_undefined_note_names_the_reference_line(self):
        text = "\n".join([
            "Account",
            "[",
            "  name: n",
            "  email: n@example.org",
            "  System: Harbor",
            "  [",
            "    note: missing",
            "  ]",
            "]",
        ])
        with self.assertRaises(self.engine.FeedError) as caught:
            self.engine._Parser("specimen.txt", text).parse()
        self.assertIn("specimen.txt:7:", str(caught.exception))
        self.assertIn("undefined note 'missing'", str(caught.exception))

    def test_other_targets_do_not_assign_anchor_notes_to_members(self):
        model = self._parse("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      note: memberNote
    ]
    Group: Theatre
    [
      note: groupNote
    ]
  ]
  Notes
  [
    Note:memberNote 'member body'
    Note:groupNote 'group body'
  ]
]
""")
        with self.assertRaises(self.simplyplural.SimplyPluralError) as sp:
            self.simplyplural.render_import_model(model)
        self.assertIn("anchor note association is not supported", str(sp.exception))
        self.assertIn("groupNote", str(sp.exception))
        with self.assertRaises(self.pluralport.PluralPortError) as pp:
            self.pluralport.render_import_model(model)
        self.assertIn("anchor note association is not supported", str(pp.exception))
        self.assertIn("groupNote", str(pp.exception))
        _export, notices = self.pluralkit.render_import_model(model)
        self.assertTrue(any("Theatre" in notice and "groupNote" in notice for notice in notices))
        self.assertTrue(all("groupNote" not in json.dumps(member) for member in _export["members"]))

    def test_member_only_note_still_belongs_to_the_member(self):
        model = self._parse("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      note: memberNote
    ]
  ]
  Notes
  [
    Note:memberNote 'member body'
  ]
]
""")
        self.assertEqual(model["anchors"][0]["note_refs"], [])
        self.assertEqual(model["members"][0]["note_refs"], ["memberNote"])
        export, _notices = self.simplyplural.render_import_model(model)
        self.assertEqual(export["notes"][0]["member"], model["members"][0]["json_id"])
        self.assertEqual(export["notes"][0]["_id"], "memberNote")

    def test_top_level_group_custom_field_is_rejected(self):
        model = self._parse("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Group: Theatre
    [
      field: id1
      Member: Ada
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""")
        destination = Path(tempfile.mkdtemp()) / "existing.json"
        destination.write_bytes(b"previous-output")
        before = destination.read_bytes()
        try:
            export, _warnings = self.pluralport.render_import_model(model)
            self.pluralport.write_import_export(destination, export)
        except self.pluralport.PluralPortError as exc:
            message = str(exc)
        else:
            self.fail("expected PluralPortError before write")
        self.assertIn("feed.txt:", message)
        self.assertIn("Group custom-field associations are not supported", message)
        self.assertEqual(destination.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
