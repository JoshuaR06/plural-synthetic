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
        inherit = shape["account"]["notes"][0]["visibility"]
        self.assertEqual(inherit, {"mode": "inherit"})
        self.assertEqual(shape["account"]["notes"][0]["permissions"], inherit)
        self.assertEqual(shape["account"]["customFields"][0]["visibility"], inherit)
        explicit = shape["account"]["tree"][0]["members"][0]["visibility"]
        self.assertEqual(explicit["mode"], "explicit")

        preserved = {"mode": "explicit", "value": "self"}
        rec = {"visibility": dict(preserved), "other": 1}
        system_models._ensure_inherit_settings(rec)
        self.assertEqual(rec["visibility"], preserved)
        self.assertEqual(rec["permissions"], inherit)

        for name, obj in self.exports.items():
            with self.subTest(name=name):
                account = obj["account"]
                for key in system_models.REMOVED_ACCOUNT_COLLECTIONS:
                    self.assertNotIn(key, account)
                for rec in account.get("notes") or []:
                    self.assertEqual(rec["visibility"], inherit)
                    self.assertEqual(rec["permissions"], inherit)
                    self.assertNotIn("fronting", rec)
                for rec in account.get("customFields") or []:
                    self.assertEqual(rec["visibility"], inherit)
                    self.assertEqual(rec["permissions"], inherit)
                for node in system_models.walk_tree(account["tree"]):
                    for occ in node.get("members") or []:
                        self.assertEqual(occ["visibility"], inherit)
                        self.assertEqual(occ["permissions"], inherit)
                        self.assertNotIn("fronting", occ)
                for member in account["members"]:
                    self.assertNotIn("visibility", member)
                    self.assertNotIn("permissions", member)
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
                        "visibility": {"mode": "inherit"},
                        "permissions": {"mode": "inherit"},
                    }]
                else:
                    obj["account"]["tree"].append(dict(obj["account"]["tree"][0]))
                with self.assertRaises(AssertionError):
                    system_models.validate_export(obj)

        ex7 = copy.deepcopy(self.exports["example-007-evolving-uncertain-relationship.json"])
        ex7["account"]["relationships"][0]["sourceAnchorId"] = "missing-anchor"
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
            self.assertEqual(rec["sourceAnchorId"], "system-002")
            self.assertIsNone(rec["targetAnchorId"])
            self.assertEqual(
                list(rec),
                ["relationshipId", "sourceAnchorId", "fieldId", "targetAnchorId"],
            )

        ex8 = self.exports["example-008-archived-system.json"]
        labels8 = system_models._rel_labels(ex8)
        self.assertEqual(labels8, {("system-002", "archived", None)})
        self.assertEqual(len(ex8["account"]["relationships"]), 1)
        archived = ex8["account"]["relationships"][0]
        self.assertEqual(archived["sourceAnchorId"], "system-002")
        self.assertIsNone(archived["targetAnchorId"])
        self.assertEqual(
            list(archived),
            ["relationshipId", "sourceAnchorId", "fieldId", "targetAnchorId"],
        )

        total = 0
        for name, obj in self.exports.items():
            with self.subTest(name=name):
                system_models.validate_references(obj, name)
                rows = obj["account"].get("relationships") or []
                total += len(rows)
                rel_fields = {r["fieldId"] for r in rows}
                for rec in rows:
                    self.assertEqual(
                        list(rec),
                        ["relationshipId", "sourceAnchorId", "fieldId", "targetAnchorId"],
                    )
                fields = {f["fieldId"]: f for f in obj["account"].get("customFields") or []}
                for field_id in rel_fields:
                    for key in ("customFieldTypeCode", "objectId", "objectType"):
                        self.assertNotIn(key, fields[field_id], f"{name}: relationship field {field_id}")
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


# SHA-256 digests recorded from the fixtures at commit 818c75e, before custom-field ownership changed.
# First: the whole export without account.customFields and without fieldIds on members and anchors.
# Second: the custom-field records that existed then, without ownership properties.
BASELINE_DIGESTS = {
    "example-001-simple-single-system.json": (
        "b5bf0df176d829afd21ea4d1299f23e91dbd4b2ad41ae90274d5fb2a5a9157a6",
        "b50d9d52cdc1c5f6bd6d4823ee13a52b0581ea67ec0ed024e3f655cd7589795d",
    ),
    "example-002-multiple-top-level-systems.json": (
        "512879f402ba468c4fc61de2dcfb299abdf583b798affad1e0a18eeb4da29d65",
        "138cc31928ae89b424f9cd6666d73ec60813a48dfe06cb6c4a8cb4c4c074a55e",
    ),
    "example-003-parent-child-system.json": (
        "b23c125fc1c865df37fef096cfe7732fc353ca99a804060cadafb2f54f8e0639",
        "df0a8c74277e19c986a444c2041b955b2b7d4eff84dcbe3a20b51544ff84b6f0",
    ),
    "example-004-sibling-systems.json": (
        "ef290465547d850c8ffc238c6f995a37985e6a0443844dfc162c1e9ac596b7f8",
        "7f0e42f62ae55f1ef5d9f29709e045070f0552e3a85bce0ba094475471defd97",
    ),
    "example-005-related-systems.json": (
        "c9bd3cff3ef480284f268ebedf6e7953b78809485f07240114e123988930923f",
        "a276847fe75d460d509496f91d9597fef261ddbe135ee21b7413d526f769278f",
    ),
    "example-006-subsystem.json": (
        "1dd2b919425468574cdf92906d36b54dfc03a7557c27477fdc9f5a5bc4ead572",
        "d4a5c50f90dc252910219e0ea266c4d554b5ea0ee0310ef1c1721e37e3013e7c",
    ),
    "example-007-evolving-uncertain-relationship.json": (
        "b685de3da6444a8550b2432ace04d26ebd66d748e9310500dce112ab32a75263",
        "55fff691f9b618ff4341573ba547043063e31f20d08a03826842c9d148b3829d",
    ),
    "example-008-archived-system.json": (
        "02f3f4e9f6d2cd38e192035836db8525f079044a7cf6e5af753061f9b94831fb",
        "3b0509899d0880ef60fcbdfa81d446c423e435de1e45008b4f2ba3430adf8c49",
    ),
    "example-009-non-tree-graph.json": (
        "1ebe2a34d02e1459d4d24c91786efa923d8132abcd2b5958d0c5c4f7e06f3768",
        "95d6294312ed3ae9e04e90e186e91dbed1ac7897666a2978386c7ec74582d1e5",
    ),
    "example-010-top-level-group-containing-systems.json": (
        "a1dc708e4953829ef20afd2f2f5039643ce6c1761a253ba324c0fa1ceb9f3cd6",
        "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    ),
    "example-011-top-level-place-containing-systems.json": (
        "80e219fc3fddcf145f2e151f10f62fe314b7e83f900cd4990c9194792b25ac0b",
        "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    ),
    "example-012-non-system-anchors.json": (
        "0cd8239621afdaeaa77a7cce6545a195812b245eed840c7ba1ff1070eb52ffb5",
        "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    ),
}

OWNERSHIP_KEYS = ("customFieldTypeCode", "objectType", "objectId")
OWNED_FIELD_KEY_ORDER = [
    "fieldId", "customFieldTypeCode", "description", "fieldName", "fieldType",
    "objectId", "objectType", "supportsMarkdown", "visibility", "permissions",
]
EXAMPLE_001 = "example-001-simple-single-system.json"
EXAMPLE_004 = "example-004-sibling-systems.json"
EXAMPLE_012 = "example-012-non-system-anchors.json"

_SYSTEM_1 = ("custom-field-001", 6, "system", "system-001")
_SYSTEM_2 = ("custom-field-002", 6, "system", "system-002")
# exampleId -> [(fieldId, customFieldTypeCode, objectType, objectId)] in serialized order.
EXPECTED_FIELD_OWNERS = {
    "example-001": [_SYSTEM_1, ("custom-field-002", 5, "member", "member-001")],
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
ADDED_FIELDS = {
    "example-001": {"custom-field-002"},
    "example-012": {"custom-field-001", "custom-field-002", "custom-field-003"},
}


def _digest(obj):
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _owned_fields(export):
    return [f for f in export["account"].get("customFields") or [] if "customFieldTypeCode" in f]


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
                    self.assertEqual(_digest(obj), expected)

    def test_baseline_field_content_unchanged(self):
        for name, (_model, expected) in BASELINE_DIGESTS.items():
            for source, exports in (("generated", self.exports), ("fixture", self.fixtures)):
                with self.subTest(name=name, source=source):
                    obj = exports[name]
                    added = ADDED_FIELDS.get(obj["pluralBridgeExport"]["exampleId"], set())
                    kept = [
                        {k: v for k, v in f.items() if k not in OWNERSHIP_KEYS}
                        for f in obj["account"].get("customFields") or []
                        if f["fieldId"] not in added
                    ]
                    self.assertEqual(_digest(kept), expected)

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
            {(5, "member"): 2, (6, "system"): 11, (6, "group"): 1, (6, "place"): 1},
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
        obj["account"]["relationships"][0]["fieldId"] = "custom-field-001"
        self._assert_rejected(obj, "relationship field custom-field-001 must not have an owner")
        with self.assertRaises(AssertionError):
            system_models.validate_export(obj)

        with self.assertRaises(AssertionError):
            system_models.field_rec("custom-field-009", "Bad", "Bad owner.", "account", "account-001")
        spec = system_models.spec_001()
        spec["system_links"].append(("system-001", "customField", "custom-field-001", "defined-in-system"))
        with self.assertRaises(AssertionError):
            system_models.assemble(spec)
        spec = system_models.spec_012()
        spec["account_links"].append(("account-012", "customField", "custom-field-001", "scoped-to-account"))
        with self.assertRaises(AssertionError):
            system_models.assemble(spec)

    def test_repeated_placements_keep_one_field(self):
        obj = self.exports[EXAMPLE_001]
        placements = [
            (node["anchorId"], occ)
            for node in system_models.walk_tree(obj["account"]["tree"])
            for occ in node["members"] if occ["memberId"] == "member-001"
        ]
        self.assertEqual([anchor for anchor, _occ in placements], ["system-001", "group-001", "group-003"])
        for _anchor, occ in placements:
            self.assertEqual(set(occ), {"memberId", "visibility", "permissions"})
        owned = [row for row in _owner_rows(obj) if row[2:] == ("member", "member-001")]
        self.assertEqual(owned, [("custom-field-002", 5, "member", "member-001")])
        self.assertEqual(dump_system_model(obj).count('"custom-field-002"'), 1)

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
            system_models.field_rec("custom-field-001", "One", "Member field.", "member", "shared-id"),
            system_models.field_rec("custom-field-002", "Two", "Place field.", "place", "shared-id"),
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
        self.assertEqual(keys[keys.index("members"):], ["members", "customFields", "anchors", "tree"])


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
