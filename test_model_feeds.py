"""Regression tests for the checked-in model-feed templates.

Each test reads a template, runs gen-import-engine.main into a temporary
directory, and compares that JSON, stderr, and PNG digests with
fixtures/model-feeds. The comparison keeps array order because it uses the
file bytes. Tests do not write fixtures and do not touch out/.

Refresh the fixtures only on purpose, after reviewing the diff:

    python refresh-feed-fixtures.py

A template or mapping change that alters output fails here until that command
is run and the new fixtures are reviewed.
"""
import base64
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
FIXTURES = ROOT / "fixtures" / "model-feeds"

CASES = (
    ("pluralbridge", "model-feed-multiple.txt"),
    ("pluralbridge", "acceptance-two-systems.txt"),
    ("simplyplural", "model-feed-single.txt"),
    ("pluralport", "model-feed-single.txt"),
    ("pluralkit", "model-feed-single.txt"),
)


def _policy_record(account, collection, **owner):
    matches = [
        rec for rec in account[collection]
        if all(rec.get(key) == value for key, value in owner.items())
    ]
    if len(matches) != 1:
        raise AssertionError(f"{collection} owner {owner} matched {len(matches)} records")
    return matches[0]


def load_engine():
    spec = importlib.util.spec_from_file_location("gen_import_engine", ROOT / "gen-import-engine.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_avatars():
    spec = importlib.util.spec_from_file_location("gen_avatars", ROOT / "gen-avatars.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalize_log(text, feed_path):
    """Replace the feed path and backslashes so a log fixture is portable."""
    path = Path(feed_path)
    variants = {str(path), path.as_posix(), str(path.resolve()), path.resolve().as_posix()}
    for variant in sorted(variants, key=len, reverse=True):
        text = text.replace(variant, "{feed}")
    return text.replace("\\", "/")


def avatar_digest(png_dir):
    if not png_dir.is_dir():
        return ""
    lines = []
    for png in sorted(png_dir.glob("*.png")):
        lines.append(f"{png.name} {hashlib.sha256(png.read_bytes()).hexdigest()}")
    return ("\n".join(lines) + "\n") if lines else ""


def run_feed(engine, model, feed_path, imports_root):
    """The command-line orchestration, writing only under imports_root."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = engine.main(
            ["--model", model, "--scriptfspec", str(feed_path)],
            imports_root=imports_root,
        )
    stem = Path(feed_path).stem
    return {
        "code": code,
        "stdout": stdout.getvalue(),
        "stderr": stderr.getvalue(),
        "json_path": Path(imports_root) / model / f"{stem}.json",
        "png_dir": Path(imports_root) / model / f"{stem}-avatars",
    }


def write_fixtures(engine, destination=FIXTURES):
    """Replace fixtures/model-feeds from the current engine. Tests never call this."""
    for model, filename in CASES:
        feed = TEMPLATES / filename
        with tempfile.TemporaryDirectory() as tmp:
            result = run_feed(engine, model, feed, Path(tmp))
            if result["code"] != 0:
                raise SystemExit(f"{model} {filename} returned {result['code']}\n{result['stderr']}")
            case_dir = destination / model
            case_dir.mkdir(parents=True, exist_ok=True)
            stem = feed.stem
            (case_dir / f"{stem}.json").write_bytes(result["json_path"].read_bytes())
            (case_dir / f"{stem}.stderr.txt").write_bytes(
                normalize_log(result["stderr"], feed).encode("utf-8")
            )
            (case_dir / f"{stem}.avatars.sha256").write_bytes(
                avatar_digest(result["png_dir"]).encode("utf-8")
            )


def _quoted_bodies(template_text, keyword):
    bodies = {}
    for line in template_text.splitlines():
        stripped = line.strip()
        prefix = f"{keyword}:"
        if not stripped.startswith(prefix):
            continue
        rest = stripped[len(prefix):].strip()
        if " '" not in rest:
            continue
        script_id, quoted = rest.split(" '", 1)
        script_id = script_id.split()[-1]
        bodies[script_id] = quoted[:-1]
    return bodies


def _walk(nodes):
    for node in nodes or []:
        yield node
        yield from _walk(node.get("children"))


class FeedTemplateRegressionTests(unittest.TestCase):
    """The five checked-in template and target pairs."""

    @classmethod
    def setUpClass(cls):
        cls.engine = load_engine()
        cls.avatars = load_avatars()

    def _generate(self, model, filename):
        feed = TEMPLATES / filename
        template = feed.read_text(encoding="utf-8")
        first_dir = tempfile.TemporaryDirectory()
        second_dir = tempfile.TemporaryDirectory()
        self.addCleanup(first_dir.cleanup)
        self.addCleanup(second_dir.cleanup)
        first = run_feed(self.engine, model, feed, Path(first_dir.name))
        second = run_feed(self.engine, model, feed, Path(second_dir.name))
        self.assertEqual(first["code"], 0, first["stderr"])
        self.assertEqual(second["code"], 0, second["stderr"])
        self.assertEqual(first["json_path"].read_bytes(), second["json_path"].read_bytes())
        self.assertEqual(avatar_digest(first["png_dir"]), avatar_digest(second["png_dir"]))
        fixture = FIXTURES / model
        stem = feed.stem
        self.assertEqual(first["json_path"].read_bytes(), (fixture / f"{stem}.json").read_bytes())
        self.assertEqual(
            normalize_log(first["stderr"], feed),
            (fixture / f"{stem}.stderr.txt").read_text(encoding="utf-8"),
        )
        self.assertEqual(avatar_digest(first["png_dir"]), (fixture / f"{stem}.avatars.sha256").read_text(encoding="utf-8"))
        export = json.loads(first["json_path"].read_text(encoding="utf-8"))
        return template, export, first

    def test_pluralbridge_multiple(self):
        template, export, result = self._generate("pluralbridge", "model-feed-multiple.txt")
        self.assertNotIn("out/", result["stdout"].replace("\\", "/"))
        account = export["account"]
        theatre = template.split("Group: Theatre:anchor4", 1)[1].split("System: Main House", 1)[0]
        self.assertIn("note: id2", theatre)
        self.assertIn("field: id2", theatre)
        mickey = template.split("Member: Mickey", 1)[1].split("Member: Minnie", 1)[0]
        minnie = template.split("Member: Minnie", 1)[1]
        self.assertIn("note: id3", mickey)
        self.assertIn("note: id1", minnie)
        self.assertNotIn("note: id2", mickey)
        self.assertNotIn("note: id2", minnie)

        anchors = {anchor["name"]: anchor for anchor in account["anchors"]}
        self.assertEqual(anchors["Theatre"]["noteIds"], ["id2"])
        self.assertNotIn("fieldIds", anchors["Theatre"])
        self.assertEqual(anchors["Theatre"]["anchorId"], "anchor4")
        members = {member["displayName"]: member for member in account["members"]}
        self.assertEqual(len(account["members"]), 55)
        self.assertEqual(members["Mickey"]["noteIds"], ["id3"])
        self.assertEqual(members["Minnie"]["noteIds"], ["id1"])
        self.assertNotIn("fieldIds", members["Popeye"])
        self.assertTrue(members["Popeye"]["fronting"])
        self.assertFalse(members["Gilligan"]["fronting"])
        for member in account["members"]:
            self.assertNotIn("id2", member["noteIds"])
            self.assertNotIn("fieldIds", member)
        notes = {note["noteId"]: note["body"] for note in account["notes"]}
        self.assertEqual(notes, _quoted_bodies(template, "Note"))
        fields = {field["fieldId"]: field for field in account["customFields"]}
        self.assertEqual(fields["id1"]["fieldName"], "title")
        self.assertEqual(fields["id1"]["customFieldTypeCode"], 5)
        self.assertEqual(fields["id1"]["objectId"], members["Popeye"]["memberId"])
        self.assertEqual(fields["id1"]["rank"], 1)
        self.assertIsNone(fields["id1"]["description"])
        self.assertEqual(fields["id3"]["fieldName"], "author")
        self.assertEqual(fields["id3"]["rank"], 2)
        self.assertEqual(fields["id2"]["fieldName"], "auditorium")
        self.assertEqual(fields["id2"]["customFieldTypeCode"], 6)
        self.assertEqual(fields["id2"]["objectType"], "group")
        self.assertEqual(fields["id2"]["objectId"], "anchor4")
        self.assertNotIn("field-related", fields)
        pairs = {
            (row["sourceObjectId"], row["targetObjectId"], row["relationshipTypeCode"])
            for row in account["relationships"]
        }
        self.assertEqual(pairs, {("anchor1", "anchor2", "related"), ("anchor2", "anchor1", "related")})
        tree = {node["anchorId"]: node for node in _walk(account["tree"])}
        self.assertEqual([node["anchorId"] for node in account["tree"]], ["place-001"])
        self.assertEqual([child["anchorId"] for child in tree["place-001"]["children"]], ["anchor1", "anchor2"])
        self.assertEqual([child["anchorId"] for child in tree["anchor1"]["children"]], ["anchor4"])
        self.assertEqual([child["anchorId"] for child in tree["anchor2"]["children"]], ["anchor3"])
        self.assertEqual(
            [occ["memberId"] for occ in tree["anchor3"]["members"]],
            [members["Mickey"]["memberId"], members["Minnie"]["memberId"]],
        )
        mickey_occ = tree["anchor3"]["members"][0]
        self.assertEqual(mickey_occ["memberId"], members["Mickey"]["memberId"])
        for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
            self.assertNotIn(key, mickey_occ)
        mickey_vis = _policy_record(
            account, "visibilityPolicies",
            policyScope="memberPlacement",
            anchorId="anchor3",
            memberId=mickey_occ["memberId"],
        )
        mickey_perm = _policy_record(
            account, "permissionPolicies",
            policyScope="memberPlacement",
            anchorId="anchor3",
            memberId=mickey_occ["memberId"],
        )
        self.assertEqual(mickey_perm["permissionMode"], "explicit")
        self.assertEqual(mickey_perm["permissionCode"], "editor")
        self.assertEqual(mickey_vis["visibilityMode"], "inherit")
        self.assertIsNone(mickey_vis["visibilityTypeId"])
        note_ids = set(notes)
        field_ids = set(fields)
        anchor_ids = {anchor["anchorId"] for anchor in account["anchors"]}
        for anchor in account["anchors"]:
            self.assertNotIn("fieldIds", anchor)
            for note_id in anchor.get("noteIds") or []:
                self.assertIn(note_id, note_ids)
        for row in account["relationships"]:
            self.assertIn(row["sourceObjectId"], anchor_ids)
            self.assertIn(row["targetObjectId"], anchor_ids)
            for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
                self.assertNotIn(key, row)
            vis = _policy_record(
                account, "visibilityPolicies",
                policyScope="otherRelationship",
                relationshipId=row["relationshipId"],
            )
            perm = _policy_record(
                account, "permissionPolicies",
                policyScope="otherRelationship",
                relationshipId=row["relationshipId"],
            )
            self.assertEqual(vis["visibilityMode"], "inherit")
            self.assertIsNone(vis["visibilityTypeId"])
            self.assertEqual(perm["permissionMode"], "inherit")
            self.assertIsNone(perm["permissionCode"])
            self.assertNotIn("sourceAnchorId", row)
            self.assertNotIn("fieldId", row)
            self.assertNotIn("targetAnchorId", row)
        self.assertIn("Account Permission", result["stderr"])
        self.assertIn("Account Visibility", result["stderr"])
        self.assertIn("gap:", result["stderr"])
        self.assertNotIn("visibility 'self'", result["stderr"])
        self.assertFalse(result["png_dir"].exists())
        self.assertEqual(account["config"]["avatar"], "none")

    def test_pluralbridge_acceptance(self):
        template, export, result = self._generate("pluralbridge", "acceptance-two-systems.txt")
        north_text, south_text = template.split("System: South", 1)
        self.assertEqual(north_text.count("Member:1-250"), 1)
        self.assertEqual(south_text.count("Member:1-250"), 1)
        self.assertIn("avatar: solid", north_text)
        self.assertIn("avatar:crosshatch", north_text)
        self.assertNotIn("avatar:crosshatch", south_text)
        account = export["account"]
        self.assertEqual(len(account["members"]), 500)
        self.assertEqual(len({member["memberId"] for member in account["members"]}), 500)
        anchors = {anchor["name"]: anchor for anchor in account["anchors"]}
        self.assertEqual(set(anchors), {"North", "South"})
        self.assertEqual(anchors["North"]["config"], {"avatar": "crosshatch"})
        self.assertNotIn("config", anchors["South"])
        self.assertEqual(account["config"]["avatar"], "solid")
        tree = {node["anchorId"]: node for node in _walk(account["tree"])}
        self.assertEqual(len(tree[anchors["North"]["anchorId"]]["members"]), 250)
        self.assertEqual(len(tree[anchors["South"]["anchorId"]]["members"]), 250)
        by_id = {member["memberId"]: member for member in account["members"]}
        north_ids = [occ["memberId"] for occ in tree[anchors["North"]["anchorId"]]["members"]]
        south_ids = [occ["memberId"] for occ in tree[anchors["South"]["anchorId"]]["members"]]
        self.assertEqual(len(set(north_ids) & set(south_ids)), 0)
        pngs = {path.name: path.read_bytes() for path in result["png_dir"].glob("*.png")}
        self.assertEqual(set(pngs), {f"{member_id}.png" for member_id in by_id})
        for member_id in north_ids:
            image = self.avatars.generate_avatar("crosshatch", member_id, width=64, height=64)
            self.assertEqual(pngs[f"{member_id}.png"], image.png)
            self.assertTrue(by_id[member_id]["displayName"].startswith("system-001:L16:"))
        for member_id in south_ids:
            image = self.avatars.generate_avatar("solid", member_id, width=64, height=64)
            self.assertEqual(pngs[f"{member_id}.png"], image.png)
            self.assertTrue(by_id[member_id]["displayName"].startswith("system-002:L22:"))
        self.assertNotIn("visibility", account)
        self.assertNotIn("permissions", account)
        for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
            self.assertNotIn(key, account)
        for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
            self.assertNotIn(key, anchors["North"])
            self.assertNotIn(key, anchors["South"])
        north_vis = _policy_record(
            account, "visibilityPolicies",
            policyScope="anchor", anchorId=anchors["North"]["anchorId"])
        south_perm = _policy_record(
            account, "permissionPolicies",
            policyScope="anchor", anchorId=anchors["South"]["anchorId"])
        self.assertEqual(north_vis["visibilityMode"], "inherit")
        self.assertEqual(south_perm["permissionMode"], "inherit")
        self.assertIn("Account Permission", result["stderr"])
        self.assertIn("Account Visibility", result["stderr"])

    def test_simplyplural_single(self):
        template, export, result = self._generate("simplyplural", "model-feed-single.txt")
        self.assertEqual(len(export["members"]), 53)
        self.assertEqual(export["users"][0]["username"], "example-pb-model-single")
        self.assertEqual(export["users"][0]["desc"], "The Harbor")
        names = {member["name"]: member for member in export["members"]}
        self.assertNotIn("Blurry", names)
        self.assertEqual(names["Popeye"]["info"], {"id1": "Sailor", "id3": "Popeye"})
        self.assertEqual(names["Popeye"]["color"], "#4a90e2")
        self.assertEqual(names["Penny"]["color"], "#ff8800")
        self.assertTrue(names["Gilligan"]["archived"])
        self.assertEqual(names["Gilligan"]["archivedReason"], "Retained for historical testing")
        groups = {group["name"]: group for group in export["groups"]}
        self.assertEqual(groups["Theatre"]["parent"], "root")
        self.assertEqual(len(groups["Theatre"]["members"]), 51)
        self.assertIn(names["Gilligan"]["_id"], groups["Theatre"]["members"])
        self.assertEqual(groups["Backstage"]["parent"], groups["Theatre"]["_id"])
        self.assertEqual(groups["Backstage"]["members"], [names["Penny"]["_id"]])
        notes = {note["_id"]: note for note in export["notes"]}
        bodies = _quoted_bodies(template, "Note")
        self.assertEqual(notes["id1"]["note"], bodies["id1"])
        self.assertEqual(notes["id1"]["member"], names["Popeye"]["_id"])
        self.assertEqual(notes["id2"]["member"], names["Penny"]["_id"])
        self.assertEqual(notes["id3"]["member"], names["Gilligan"]["_id"])
        member_ids = {member["_id"] for member in export["members"]}
        for note in export["notes"]:
            self.assertEqual(note["title"], "")
            self.assertIn(note["member"], member_ids)
        for group in export["groups"]:
            for member_id in group["members"]:
                self.assertIn(member_id, member_ids)
        fronts = [row["member"] for row in export["frontHistory"]]
        self.assertEqual(fronts, [names["Popeye"]["_id"], names["Penny"]["_id"]])
        self.assertEqual(export["frontStatuses"][0]["name"], "Blurry")
        self.assertEqual(export["friends"][0]["username"], "Alex")
        self.assertEqual(export["privacyBuckets"][0]["name"], "Close Friends")
        self.assertIn("account email has no users[] field", result["stderr"])
        self.assertIn("Permission read has no Simply Plural field", result["stderr"])
        pngs = {path.stem: path.read_bytes() for path in result["png_dir"].glob("*.png")}
        self.assertEqual(set(pngs), {names["Popeye"]["_id"], names["Penny"]["_id"]})
        popeye = self.avatars.generate_avatar("solid", names["Popeye"]["_id"], width=64, height=64, color="#4A90E2")
        penny = self.avatars.generate_avatar("crosshatch", names["Penny"]["_id"], width=64, height=64, color="#FF8800")
        self.assertEqual(pngs[names["Popeye"]["_id"]], popeye.png)
        self.assertEqual(pngs[names["Penny"]["_id"]], penny.png)

    def test_pluralport_single(self):
        template, export, result = self._generate("pluralport", "model-feed-single.txt")
        self.assertEqual(export["openplural_version"], "0.1")
        self.assertEqual(len(export["systems"]), 1)
        self.assertEqual(export["systems"][0]["name"], "The Harbor")
        self.assertEqual(len(export["members"]), 54)
        self.assertEqual(len(export["groups"]), 2)
        self.assertEqual(len(export["group_memberships"]), 52)
        self.assertEqual(len(export["notes"]), 3)
        self.assertEqual(len(export["front_periods"]), 2)
        self.assertEqual(len(export["assets"]), 2)
        members = {member["name"]: member for member in export["members"]}
        self.assertTrue(members["Blurry"]["is_custom_front"])
        bodies = _quoted_bodies(template, "Note")
        for note in export["notes"]:
            self.assertIn(note["body"], bodies.values())
            self.assertIn(note["member_id"], {member["id"] for member in export["members"]})
        period_ids = [period["assignments"][0]["member_id"] for period in export["front_periods"]]
        self.assertEqual(period_ids, [members["Popeye"]["id"], members["Penny"]["id"]])
        values = {row["value"] for row in export["custom_field_values"]}
        self.assertEqual(values, {"Sailor", "Popeye"})
        self.assertNotIn("sharing", export["capabilities"]["modules"])
        codes = [warning["code"] for warning in export["warnings"]]
        self.assertEqual(codes, [
            "archive_reason_preserved_in_extension",
            "account_preserved_in_extension",
            "permission_not_mapped",
            "sharing_preserved_in_extension",
        ])
        for warning in export["warnings"]:
            self.assertIn(warning["message"], result["stderr"])
        group_ids = {group["id"] for group in export["groups"]}
        member_ids = {member["id"] for member in export["members"]}
        for row in export["group_memberships"]:
            self.assertIn(row["group_id"], group_ids)
            self.assertIn(row["member_id"], member_ids)
        assets = {asset["id"]: asset for asset in export["assets"]}
        linked = {member["name"]: member["avatar_asset_id"] for member in export["members"] if member.get("avatar_asset_id")}
        self.assertEqual(set(linked), {"Popeye", "Penny"})
        for name, style, color in (("Popeye", "solid", "#4A90E2"), ("Penny", "crosshatch", "#FF8800")):
            raw = base64.b64decode(assets[linked[name]]["data_base64"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), assets[linked[name]]["sha256"])
            image = self.avatars.generate_avatar(style, members[name]["id"], width=64, height=64, color=color)
            self.assertEqual(raw, image.png)
        self.assertFalse(result["png_dir"].exists())
        self.assertIn("visibility 'self' is kept as written", result["stderr"])

    def test_pluralkit_single(self):
        template, export, result = self._generate("pluralkit", "model-feed-single.txt")
        self.assertEqual(export["version"], 2)
        self.assertEqual(export["name"], "The Harbor")
        self.assertEqual(len(export["members"]), 53)
        self.assertEqual(export["accounts"], [])
        names = {member["name"]: member for member in export["members"]}
        self.assertNotIn("Blurry", names)
        groups = {group["name"]: group for group in export["groups"]}
        self.assertEqual(len(groups["Theatre"]["members"]), 51)
        self.assertEqual(groups["Backstage"]["members"], [names["Penny"]["id"]])
        self.assertNotIn("parent", groups["Backstage"])
        self.assertEqual(len(export["switches"]), 1)
        self.assertEqual(export["switches"][0]["members"], [names["Popeye"]["id"], names["Penny"]["id"]])
        self.assertEqual(export["switches"][0]["timestamp"], "2026-01-01T00:00:00Z")
        member_ids = {member["id"] for member in export["members"]}
        for group in export["groups"]:
            for member_id in group["members"]:
                self.assertIn(member_id, member_ids)
        for member_id in export["switches"][0]["members"]:
            self.assertIn(member_id, member_ids)
        self.assertIsNone(names["Popeye"]["avatar_url"])
        self.assertIsNone(names["Penny"]["avatar_url"])
        self.assertEqual(names["Popeye"]["color"], "4a90e2")
        self.assertEqual(names["Penny"]["color"], "ff8800")
        self.assertIn("Backstage", result["stderr"])
        self.assertIn("notes have no PluralKit field: id1, id2, id3", result["stderr"])
        self.assertIn("custom front customfront1 'Blurry'", result["stderr"])
        self.assertIn("trusted friends", result["stderr"])
        pngs = {path.stem: path.read_bytes() for path in result["png_dir"].glob("*.png")}
        self.assertEqual(set(pngs), {names["Popeye"]["id"], names["Penny"]["id"]})
        popeye = self.avatars.generate_avatar("solid", names["Popeye"]["id"], width=64, height=64, color="#4A90E2")
        penny = self.avatars.generate_avatar("crosshatch", names["Penny"]["id"], width=64, height=64, color="#FF8800")
        self.assertEqual(pngs[names["Popeye"]["id"]], popeye.png)
        self.assertEqual(pngs[names["Penny"]["id"]], penny.png)
        self.assertIn("Note:id1", template)


# Captured from the Stage 4 PluralBridge feed fixtures before the Stage 5
# owned-field and canonical-relationship migration. These facts are independent
# of fieldIds, sourceAnchorId, and synthesized relationship-label fields.
FEED_MULTIPLE_BASELINE = {
    "accountId": "account-001",
    "displayName": "example-pb-model-multiple",
    "email": "example-pb-model-multiple@thepluralbridge.org",
    "account_permission": ["viewer"],
    "account_visibility": "only you",
    "member_count": 55,
    "named_members": [
        ("member-001", "Popeye", True, False, [], ["id1", "id3"]),
        ("member-002", "Gilligan", False, False, [], []),
        ("member-003", "Henry", False, False, [], []),
        ("member-004", "Mickey", False, False, ["id3"], []),
        ("member-005", "Minnie", False, False, ["id1"], []),
    ],
    "anchors": [
        ("place-001", "place", "Central Hub", [], []),
        ("anchor1", "system", "The Harbor", [], []),
        ("anchor4", "group", "Theatre", ["id2"], ["id2"]),
        ("anchor2", "system", "Main House", [], []),
        ("anchor3", "place", "Waiting Room", [], []),
    ],
    "notes": [
        ("id1", "this is note one"),
        ("id2", "this is note two"),
        ("id3", "this is note three"),
    ],
    "owned_fields": [
        ("title", "member", "member-001", None),
        ("author", "member", "member-001", None),
        ("auditorium", "group", "anchor4", None),
    ],
    "relationships": [
        ("relationship-001", "related", "system", "anchor1", "system", "anchor2"),
        ("relationship-002", "related", "system", "anchor2", "system", "anchor1"),
    ],
    "tree_roots": ["place-001"],
    "tree_children": {
        "place-001": ["anchor1", "anchor2"],
        "anchor1": ["anchor4"],
        "anchor2": ["anchor3"],
        "anchor4": [],
        "anchor3": [],
    },
    "placements": {
        "anchor1": ["member-001", "member-002"],
        "anchor3": ["member-004", "member-005"],
        "anchor2": ["member-003"],
    },
    "popeye_occurrence": {
        "visibilityMode": "explicit",
        "visibilityTypeId": 1,
        "permissionMode": "inherit",
        "permissionCode": None,
    },
    "mickey_occurrence": {
        "visibilityMode": "inherit",
        "visibilityTypeId": None,
        "permissionMode": "explicit",
        "permissionCode": "editor",
    },
}

FEED_ACCEPTANCE_BASELINE = {
    "accountId": "account-001",
    "displayName": "example-two-system-model",
    "member_count": 500,
    "anchors": [
        ("system-001", "system", "North"),
        ("system-002", "system", "South"),
    ],
    "tree_roots": ["system-001", "system-002"],
    "account_permission": ["viewer"],
    "account_visibility": "trusted friends",
}


def _legacy_or_owned_fields(account):
    """Return (fieldName, objectType, objectId, description) from either feed shape."""
    fields = account.get("customFields") or []
    if fields and "customFieldTypeCode" in fields[0]:
        return [
            (rec["fieldName"], rec["objectType"], rec["objectId"], rec["description"])
            for rec in fields
        ]
    names = {rec["fieldId"]: rec["fieldName"] for rec in fields}
    owned = []
    members = {member["memberId"]: member for member in account["members"]}
    for member_id, display_name, _fronting, _archived, _notes, field_ids in FEED_MULTIPLE_BASELINE["named_members"]:
        member = members[member_id]
        for field_id in member.get("fieldIds") or []:
            if names.get(field_id) == "related":
                continue
            owned.append((names[field_id], "member", member_id, None))
        del display_name
    for anchor in account["anchors"]:
        for field_id in anchor.get("fieldIds") or []:
            if names.get(field_id) == "related":
                continue
            owned.append((names[field_id], anchor["objectType"], anchor["anchorId"], None))
    return owned


def _legacy_or_canonical_relationships(account):
    rows = []
    anchors = {anchor["anchorId"]: anchor for anchor in account["anchors"]}
    fields = {rec["fieldId"]: rec["fieldName"] for rec in account.get("customFields") or []}
    for rec in account.get("relationships") or []:
        if "relationshipTypeCode" in rec:
            rows.append((
                rec["relationshipId"], rec["relationshipTypeCode"],
                rec["sourceObjectType"], rec["sourceObjectId"],
                rec["targetObjectType"], rec["targetObjectId"],
            ))
            continue
        source = anchors[rec["sourceAnchorId"]]
        target_id = rec["targetAnchorId"]
        target = anchors[target_id] if target_id is not None else None
        rows.append((
            rec["relationshipId"], fields[rec["fieldId"]],
            source["objectType"], source["anchorId"],
            None if target is None else target["objectType"],
            target_id,
        ))
    return rows


class PluralBridgeFeedSemanticBaselineTests(unittest.TestCase):
    """Independent semantic checks for the PluralBridge feed fixtures."""

    @classmethod
    def setUpClass(cls):
        cls.multiple = json.loads(
            (FIXTURES / "pluralbridge" / "model-feed-multiple.json").read_text(encoding="utf-8")
        )
        cls.acceptance = json.loads(
            (FIXTURES / "pluralbridge" / "acceptance-two-systems.json").read_text(encoding="utf-8")
        )

    def test_model_feed_multiple_preserves_captured_semantics(self):
        account = self.multiple["account"]
        baseline = FEED_MULTIPLE_BASELINE
        self.assertEqual(account["accountId"], baseline["accountId"])
        self.assertEqual(account["displayName"], baseline["displayName"])
        self.assertEqual(account["email"], baseline["email"])
        self.assertNotIn("visibility", account)
        self.assertNotIn("permissions", account)
        self.assertEqual(len(account["members"]), baseline["member_count"])
        members = {member["memberId"]: member for member in account["members"]}
        for member_id, name, fronting, archived, note_ids, _fields in baseline["named_members"]:
            member = members[member_id]
            self.assertEqual(member["displayName"], name)
            self.assertEqual(member["fronting"], fronting)
            self.assertEqual(member["isArchived"], archived)
            self.assertEqual(member["noteIds"], note_ids)
        self.assertTrue(all(member["isArchived"] is False for member in account["members"]))
        anchors = [
            (
                anchor["anchorId"], anchor["objectType"], anchor["name"],
                list(anchor.get("noteIds") or []),
            )
            for anchor in account["anchors"]
        ]
        self.assertEqual(
            anchors,
            [(anchor_id, kind, name, notes) for anchor_id, kind, name, _fields, notes in baseline["anchors"]],
        )
        self.assertEqual(
            [(note["noteId"], note["body"]) for note in account["notes"]],
            baseline["notes"],
        )
        for note in account["notes"]:
            self.assertNotIn("visibility", note)
            self.assertNotIn("permissions", note)
            for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
                self.assertNotIn(key, note)
        owned = [
            (name, object_type, object_id, description)
            for name, object_type, object_id, description in _legacy_or_owned_fields(account)
        ]
        self.assertEqual(owned, baseline["owned_fields"])
        self.assertEqual(_legacy_or_canonical_relationships(account), baseline["relationships"])
        self.assertEqual([node["anchorId"] for node in account["tree"]], baseline["tree_roots"])
        tree = {node["anchorId"]: node for node in _walk(account["tree"])}
        for anchor_id, children in baseline["tree_children"].items():
            self.assertEqual([child["anchorId"] for child in tree[anchor_id]["children"]], children)
        for anchor_id, member_ids in baseline["placements"].items():
            self.assertEqual([occ["memberId"] for occ in tree[anchor_id]["members"]], member_ids)
        popeye = next(occ for occ in tree["anchor1"]["members"] if occ["memberId"] == "member-001")
        popeye_vis = _policy_record(
            account, "visibilityPolicies",
            policyScope="memberPlacement", anchorId="anchor1", memberId="member-001")
        popeye_perm = _policy_record(
            account, "permissionPolicies",
            policyScope="memberPlacement", anchorId="anchor1", memberId="member-001")
        self.assertEqual(popeye["memberId"], "member-001")
        self.assertEqual(popeye_vis["visibilityMode"], baseline["popeye_occurrence"]["visibilityMode"])
        self.assertEqual(popeye_vis["visibilityTypeId"], baseline["popeye_occurrence"]["visibilityTypeId"])
        self.assertEqual(popeye_perm["permissionMode"], baseline["popeye_occurrence"]["permissionMode"])
        self.assertEqual(popeye_perm["permissionCode"], baseline["popeye_occurrence"]["permissionCode"])
        mickey = next(occ for occ in tree["anchor3"]["members"] if occ["memberId"] == "member-004")
        mickey_vis = _policy_record(
            account, "visibilityPolicies",
            policyScope="memberPlacement", anchorId="anchor3", memberId="member-004")
        mickey_perm = _policy_record(
            account, "permissionPolicies",
            policyScope="memberPlacement", anchorId="anchor3", memberId="member-004")
        self.assertEqual(mickey["memberId"], "member-004")
        self.assertEqual(mickey_vis["visibilityMode"], baseline["mickey_occurrence"]["visibilityMode"])
        self.assertEqual(mickey_vis["visibilityTypeId"], baseline["mickey_occurrence"]["visibilityTypeId"])
        self.assertEqual(mickey_perm["permissionMode"], baseline["mickey_occurrence"]["permissionMode"])
        self.assertEqual(mickey_perm["permissionCode"], baseline["mickey_occurrence"]["permissionCode"])
        theatre = next(anchor for anchor in account["anchors"] if anchor["anchorId"] == "anchor4")
        self.assertEqual(theatre.get("noteIds"), ["id2"])

    def test_acceptance_two_systems_preserves_captured_semantics(self):
        account = self.acceptance["account"]
        baseline = FEED_ACCEPTANCE_BASELINE
        self.assertEqual(account["accountId"], baseline["accountId"])
        self.assertEqual(account["displayName"], baseline["displayName"])
        self.assertEqual(len(account["members"]), baseline["member_count"])
        self.assertEqual(
            [(anchor["anchorId"], anchor["objectType"], anchor["name"]) for anchor in account["anchors"]],
            baseline["anchors"],
        )
        self.assertEqual([node["anchorId"] for node in account["tree"]], baseline["tree_roots"])
        self.assertNotIn("visibility", account)
        self.assertNotIn("permissions", account)
        self.assertNotIn("customFields", account)
        self.assertNotIn("relationships", account)
        self.assertTrue(all(member["isArchived"] is False for member in account["members"]))
        self.assertTrue(all(member["fronting"] is False for member in account["members"]))


def load_pluralbridge():
    spec = importlib.util.spec_from_file_location("gen_pluralbridge", ROOT / "gen-pluralbridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PluralBridgeFeedMigrationTests(unittest.TestCase):
    """Owned fields and canonical relationships on PluralBridge feed imports."""

    @classmethod
    def setUpClass(cls):
        cls.engine = load_engine()
        cls.pluralbridge = load_pluralbridge()

    def _render(self, feed_text):
        model = self.engine._Parser("feed.txt", feed_text).parse()
        export, gaps = self.pluralbridge.render_import_model(model)
        self.pluralbridge.check_import_export(export, "feed.txt")
        return export, gaps

    def test_zero_system_and_place_group_ownership(self):
        export, gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  Place: Hub:hub
  [
    field: id1 'Harbor light'
    Group: Theatre:theatre
    [
      field: id2 'Main stage'
      Member: Ada
      [
        field: id3 'Navigator'
      ]
    ]
  ]
  CustomFields
  [
    Field:id1 'beacon'
    Field:id2 'auditorium'
    Field:id3 'title'
  ]
]
""")
        self.assertEqual(gaps, [])
        fields = {rec["fieldId"]: rec for rec in export["account"]["customFields"]}
        self.assertEqual(fields["id1"]["customFieldTypeCode"], 6)
        self.assertEqual(fields["id1"]["objectType"], "place")
        self.assertEqual(fields["id1"]["objectId"], "hub")
        self.assertEqual(fields["id1"]["description"], "Harbor light")
        self.assertEqual(fields["id2"]["objectType"], "group")
        self.assertEqual(fields["id2"]["objectId"], "theatre")
        self.assertEqual(fields["id3"]["customFieldTypeCode"], 5)
        self.assertEqual(fields["id3"]["objectType"], "member")
        self.assertEqual(fields["id3"]["description"], "Navigator")
        self.assertFalse(any(anchor["objectType"] == "system" for anchor in export["account"]["anchors"]))

    def test_multiple_root_system_ownership_and_ranks(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: North:north
  [
    field: id2 'B'
    field: id1 'A'
  ]
  System: South:south
  [
    field: id3 'C'
  ]
  CustomFields
  [
    Field:id1 'first'
    Field:id2 'second'
    Field:id3 'third'
  ]
]
""")
        self.assertEqual([node["anchorId"] for node in export["account"]["tree"]], ["north", "south"])
        north = [rec for rec in export["account"]["customFields"] if rec["objectId"] == "north"]
        self.assertEqual([(rec["fieldId"], rec["rank"], rec["description"]) for rec in north], [
            ("id2", 1, "B"),
            ("id1", 2, "A"),
        ])
        south = next(rec for rec in export["account"]["customFields"] if rec["objectId"] == "south")
        self.assertEqual(south["rank"], 1)
        self.assertEqual(south["objectType"], "system")

    def test_shared_field_splits_and_keeps_owner_values(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1 'Sailor'
    ]
    Member: Bea
    [
      field: id1 'Cook'
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""")
        fields = export["account"]["customFields"]
        self.assertEqual(len(fields), 2)
        by_owner = {rec["objectId"]: rec for rec in fields}
        self.assertEqual(by_owner["member-001"]["fieldId"], "id1--member-member-001")
        self.assertEqual(by_owner["member-001"]["description"], "Sailor")
        self.assertEqual(by_owner["member-002"]["fieldId"], "id1--member-member-002")
        self.assertEqual(by_owner["member-002"]["description"], "Cook")
        self.assertEqual({rec["fieldName"] for rec in fields}, {"title"})

    def test_single_owner_keeps_original_identifier(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1 'Sailor'
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""")
        rec = export["account"]["customFields"][0]
        self.assertEqual(rec["fieldId"], "id1")
        self.assertEqual(rec["description"], "Sailor")

    def test_split_identifier_collision_is_rejected(self):
        with self.assertRaises(self.pluralbridge.ImportRenderError) as caught:
            self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1 'Sailor'
      field: id1--member-member-002 'Taken'
    ]
    Member: Bea
    [
      field: id1 'Cook'
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
    Field:id1--member-member-002 'alias'
  ]
]
""")
        self.assertIn("collides with another id", str(caught.exception))

    def test_repeated_member_placement_keeps_one_owned_field(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1 'Sailor'
    ]
    Group: Theatre
    [
      Member: Ada
      [
        field: id1
      ]
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""")
        fields = export["account"]["customFields"]
        self.assertEqual(len(fields), 1)
        self.assertEqual(fields[0]["fieldId"], "id1")
        self.assertEqual(fields[0]["objectId"], "member-001")
        self.assertEqual(fields[0]["description"], "Sailor")
        tree_members = []
        def walk(nodes):
            for node in nodes:
                tree_members.extend(occ["memberId"] for occ in node.get("members") or [])
                walk(node.get("children") or [])
        walk(export["account"]["tree"])
        self.assertEqual(tree_members.count("member-001"), 2)

    def test_null_and_empty_values_are_distinct(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1
      field: id2 ''
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
    Field:id2 'author'
  ]
]
""")
        fields = {rec["fieldId"]: rec for rec in export["account"]["customFields"]}
        self.assertIsNone(fields["id1"]["description"])
        self.assertEqual(fields["id2"]["description"], "")

    def test_unused_field_is_omitted_and_gapped(self):
        export, gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""")
        self.assertNotIn("customFields", export["account"])
        self.assertTrue(any("has no owner and was not serialized" in gap for gap in gaps))

    def test_relationship_label_field_stays_an_owned_field(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:anchor1
  [
    related->Main House:anchor2
    Member: Ada
    [
      field: rel 'kept'
    ]
  ]
  System: Main House:anchor2
  [
    Member: Bea
  ]
  CustomFields
  [
    Field:rel 'related'
  ]
]
""")
        fields = export["account"]["customFields"]
        self.assertEqual(len(fields), 1)
        self.assertEqual(fields[0]["fieldId"], "rel")
        self.assertEqual(fields[0]["fieldName"], "related")
        self.assertEqual(fields[0]["description"], "kept")
        row = export["account"]["relationships"][0]
        self.assertEqual(row["relationshipTypeCode"], "related")
        self.assertEqual(row["customFieldTypeCode"], 2)
        self.assertNotIn("fieldId", row)

    def test_type_1_null_target_and_case_normalized_labels(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:anchor1
  [
    Evolving->
  ]
]
""")
        row = export["account"]["relationships"][0]
        self.assertEqual(row["customFieldTypeCode"], 1)
        self.assertEqual(row["relationshipTypeCode"], "evolving")
        self.assertIsNone(row["targetObjectType"])
        self.assertIsNone(row["targetObjectId"])
        self.assertEqual(row["sourceObjectId"], "anchor1")

    def test_obsolete_feed_properties_are_rejected(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:anchor1
  [
    related->Main House:anchor2
    Member: Ada
    [
      field: id1
    ]
  ]
  System: Main House:anchor2
  [
    Member: Bea
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""")
        members = export["account"]["members"]
        members[0]["fieldIds"] = ["id1"]
        with self.assertRaises(AssertionError) as caught:
            self.pluralbridge.check_import_export(export, "feed.txt")
        self.assertIn("fieldIds", str(caught.exception))

        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:anchor1
  [
    related->Main House:anchor2
    Member: Ada
  ]
  System: Main House:anchor2
  [
    Member: Bea
  ]
]
""")
        export["account"]["relationships"][0]["sourceAnchorId"] = "anchor1"
        with self.assertRaises(AssertionError) as caught:
            self.pluralbridge.check_import_export(export, "feed.txt")
        self.assertIn("sourceAnchorId", str(caught.exception))

    def test_duplicate_field_names_on_the_same_owner(self):
        export, gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1 'Host'
      field: id2 'Blue'
    ]
  ]
  CustomFields
  [
    Field:id1 'Role'
    Field:id2 'Role'
  ]
]
""")
        self.assertEqual(gaps, [])
        fields = export["account"]["customFields"]
        self.assertEqual(
            [(rec["fieldId"], rec["fieldName"], rec["description"], rec["rank"], rec["objectId"]) for rec in fields],
            [
                ("id1", "Role", "Host", 1, "member-001"),
                ("id2", "Role", "Blue", 2, "member-001"),
            ],
        )

    def test_duplicate_field_names_across_owners(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:harbor
  [
    field: id1 'North'
    Member: Ada
    [
      field: id2 'South'
    ]
  ]
  CustomFields
  [
    Field:id1 'Role'
    Field:id2 'Role'
  ]
]
""")
        fields = {rec["fieldId"]: rec for rec in export["account"]["customFields"]}
        self.assertEqual(fields["id2"]["fieldName"], "Role")
        self.assertEqual(fields["id2"]["objectType"], "member")
        self.assertEqual(fields["id2"]["objectId"], "member-001")
        self.assertEqual(fields["id2"]["description"], "South")
        self.assertEqual(fields["id1"]["fieldName"], "Role")
        self.assertEqual(fields["id1"]["objectType"], "system")
        self.assertEqual(fields["id1"]["objectId"], "harbor")
        self.assertEqual(fields["id1"]["description"], "North")

    def test_repeated_identical_anchor_values_do_not_duplicate_records(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:harbor
  [
    field: id1 'Main stage'
    field: id1 'Main stage'
  ]
  CustomFields
  [
    Field:id1 'auditorium'
  ]
]
""")
        fields = export["account"]["customFields"]
        self.assertEqual(len(fields), 1)
        self.assertEqual(fields[0]["fieldId"], "id1")
        self.assertEqual(fields[0]["objectType"], "system")
        self.assertEqual(fields[0]["objectId"], "harbor")
        self.assertEqual(fields[0]["description"], "Main stage")
        self.assertEqual(fields[0]["rank"], 1)

    def test_shared_field_member_and_anchor_keep_owner_values(self):
        export, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor:harbor
  [
    field: id1 'System value'
    Member: Ada
    [
      field: id1 'Member value'
    ]
  ]
  CustomFields
  [
    Field:id1 'Role'
  ]
]
""")
        fields = {rec["objectId"]: rec for rec in export["account"]["customFields"]}
        self.assertEqual(len(fields), 2)
        self.assertEqual(fields["member-001"]["fieldId"], "id1--member-member-001")
        self.assertEqual(fields["member-001"]["description"], "Member value")
        self.assertEqual(fields["member-001"]["customFieldTypeCode"], 5)
        self.assertEqual(fields["harbor"]["fieldId"], "id1--system-harbor")
        self.assertEqual(fields["harbor"]["description"], "System value")
        self.assertEqual(fields["harbor"]["customFieldTypeCode"], 6)
        self.assertEqual(fields["harbor"]["objectType"], "system")

    def test_feed_policies_map_catalog_values_and_keep_placement_ownership(self):
        export, gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  Permission: viewer
  Visibility: only you
  System: Harbor:harbor
  [
    visibility: therapists
    permission: manager
    Member: Ada
    [
      visibility: only you
      permission: viewer
    ]
  ]
  System: Annex:annex
  [
    Member: Ada
    [
      visibility: caregivers
      permission: editor
    ]
  ]
]
""")
        self.assertEqual(len(gaps), 2)
        self.assertTrue(all("no individual policy" in gap for gap in gaps))
        account = export["account"]
        self.assertNotIn("visibility", account)
        self.assertNotIn("permissions", account)
        anchors = {anchor["anchorId"]: anchor for anchor in account["anchors"]}
        for rec in anchors.values():
            for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
                self.assertNotIn(key, rec)
        harbor_vis = _policy_record(
            account, "visibilityPolicies", policyScope="anchor", anchorId="harbor")
        harbor_perm = _policy_record(
            account, "permissionPolicies", policyScope="anchor", anchorId="harbor")
        annex_vis = _policy_record(
            account, "visibilityPolicies", policyScope="anchor", anchorId="annex")
        self.assertEqual(harbor_vis["visibilityMode"], "explicit")
        self.assertEqual(harbor_vis["visibilityTypeId"], 5)
        self.assertEqual(harbor_perm["permissionMode"], "explicit")
        self.assertEqual(harbor_perm["permissionCode"], "manager")
        self.assertEqual(annex_vis["visibilityMode"], "inherit")
        self.assertIsNone(annex_vis["visibilityTypeId"])
        tree = {node["anchorId"]: node for node in _walk(account["tree"])}
        harbor_ada = tree["harbor"]["members"][0]
        annex_ada = tree["annex"]["members"][0]
        self.assertEqual(harbor_ada["memberId"], annex_ada["memberId"])
        for occ in (harbor_ada, annex_ada):
            for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
                self.assertNotIn(key, occ)
        harbor_ada_vis = _policy_record(
            account, "visibilityPolicies",
            policyScope="memberPlacement", anchorId="harbor", memberId=harbor_ada["memberId"])
        harbor_ada_perm = _policy_record(
            account, "permissionPolicies",
            policyScope="memberPlacement", anchorId="harbor", memberId=harbor_ada["memberId"])
        annex_ada_vis = _policy_record(
            account, "visibilityPolicies",
            policyScope="memberPlacement", anchorId="annex", memberId=annex_ada["memberId"])
        annex_ada_perm = _policy_record(
            account, "permissionPolicies",
            policyScope="memberPlacement", anchorId="annex", memberId=annex_ada["memberId"])
        self.assertEqual(harbor_ada_vis["visibilityTypeId"], 1)
        self.assertEqual(harbor_ada_perm["permissionCode"], "viewer")
        self.assertEqual(annex_ada_vis["visibilityTypeId"], 9)
        self.assertEqual(annex_ada_perm["permissionCode"], "editor")
        member = account["members"][0]
        for key in ("visibilityMode", "visibilityTypeId", "permissionMode", "permissionCode"):
            self.assertNotIn(key, member)

    def test_feed_maps_legacy_self_visibility_like_only_you(self):
        only_you, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    visibility: only you
    Member: Ada
    [
      visibility: only you
    ]
  ]
]
""")
        legacy, _gaps = self._render("""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    visibility: self
    Member: Ada
    [
      visibility: self
    ]
  ]
]
""")
        expected = {
            "visibilityMode": "explicit",
            "visibilityTypeId": 1,
            "permissionMode": "inherit",
            "permissionCode": None,
        }
        for export in (only_you, legacy):
            account = export["account"]
            anchor = account["anchors"][0]
            occ = account["tree"][0]["members"][0]
            for key in expected:
                self.assertNotIn(key, anchor)
                self.assertNotIn(key, occ)
            anchor_vis = _policy_record(
                account, "visibilityPolicies",
                policyScope="anchor", anchorId=anchor["anchorId"])
            anchor_perm = _policy_record(
                account, "permissionPolicies",
                policyScope="anchor", anchorId=anchor["anchorId"])
            occ_vis = _policy_record(
                account, "visibilityPolicies",
                policyScope="memberPlacement",
                anchorId=anchor["anchorId"],
                memberId=occ["memberId"])
            occ_perm = _policy_record(
                account, "permissionPolicies",
                policyScope="memberPlacement",
                anchorId=anchor["anchorId"],
                memberId=occ["memberId"])
            self.assertEqual(anchor_vis["visibilityMode"], expected["visibilityMode"])
            self.assertEqual(anchor_vis["visibilityTypeId"], expected["visibilityTypeId"])
            self.assertEqual(anchor_perm["permissionMode"], expected["permissionMode"])
            self.assertEqual(anchor_perm["permissionCode"], expected["permissionCode"])
            self.assertEqual(occ_vis["visibilityMode"], expected["visibilityMode"])
            self.assertEqual(occ_vis["visibilityTypeId"], expected["visibilityTypeId"])
            self.assertEqual(occ_perm["permissionMode"], expected["permissionMode"])
            self.assertEqual(occ_perm["permissionCode"], expected["permissionCode"])
        self.assertEqual(
            only_you["account"]["visibilityPolicies"],
            legacy["account"]["visibilityPolicies"],
        )
        self.assertEqual(
            only_you["account"]["permissionPolicies"],
            legacy["account"]["permissionPolicies"],
        )

    def test_feed_rejects_invalid_pluralbridge_policies(self):
        cases = (
            ("visibility: selected people", "reserved"),
            ("permission: read", "not a PluralBridge permission code"),
            ("permission: read,write", "single PluralBridge permission code"),
        )
        for setting, needle in cases:
            with self.subTest(setting=setting):
                with self.assertRaises(self.pluralbridge.ImportRenderError) as caught:
                    self._render(f"""
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      {setting}
    ]
  ]
]
""")
                self.assertIn(needle, str(caught.exception))


class RejectedFeedPreservesOutputTests(unittest.TestCase):
    """Parse and render failures go through main and do not replace a previous file."""

    @classmethod
    def setUpClass(cls):
        cls.engine = load_engine()

    def _reject(self, model, feed_text, needle):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        feed = root / "probe.txt"
        feed.write_bytes(feed_text.encode("utf-8"))
        destination = root / "imports" / model / "probe.json"
        destination.parent.mkdir(parents=True)
        destination.write_bytes(b"sentinel")
        stderr = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
            code = self.engine.main(
                ["--model", model, "--scriptfspec", str(feed)],
                imports_root=root / "imports",
            )
        self.assertEqual(code, 1)
        self.assertIn(needle, stderr.getvalue())
        self.assertEqual(destination.read_bytes(), b"sentinel")
        self.assertFalse((root / "imports" / model / "probe-avatars").exists())

    def test_undefined_field_reference(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: missing
    ]
  ]
]
""", "undefined field 'missing'")

    def test_unsupported_relationship_label_is_rejected(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    parent->Main House
  ]
  System: Main House
  [
    Member: Ada
  ]
]
""", "unsupported relationship label")

    def test_type_2_relationship_without_target_is_rejected(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    related->
  ]
]
""", "type 2 relationship")

    def test_conflicting_anchor_field_values_are_rejected(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    field: id1 'Main stage'
    field: id1 'Side stage'
  ]
  CustomFields
  [
    Field:id1 'auditorium'
  ]
]
""", "value conflicts")

    def test_conflicting_member_field_values_are_rejected(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      field: id1 'Sailor'
    ]
    Group: Theatre
    [
      Member: Ada
      [
        field: id1 'Cook'
      ]
    ]
  ]
  CustomFields
  [
    Field:id1 'title'
  ]
]
""", "value conflicts")

    def test_undefined_relationship_target(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    related->Nowhere:missing
  ]
]
""", "undefined anchor script id 'missing'")

    def test_conflicting_front(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      front: true
    ]
  ]
  Group: Elsewhere
  [
    Member: Ada
    [
      front: false
    ]
  ]
]
""", "front:false conflicts with front:true")

    def test_conflicting_avatar_style(self):
        self._reject("pluralbridge", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Member: Ada
    [
      avatar: solid
    ]
  ]
  Group: Elsewhere
  [
    Member: Ada
    [
      avatar: crosshatch
    ]
  ]
]
""", "avatar conflicts with line")

    def test_pluralport_rejects_second_system(self):
        self._reject("pluralport", """
Account
[
  name: n
  email: n@example.org
  System: North
  [
    Member: Ada
  ]
  System: South
  [
    Member: Bea
  ]
]
""", "exactly one System")

    def test_pluralport_rejects_group_field(self):
        self._reject("pluralport", """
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
""", "Group custom-field associations are not supported")

    def test_simplyplural_rejects_place(self):
        self._reject("simplyplural", """
Account
[
  name: n
  email: n@example.org
  System: Harbor
  [
    Place: Hub
    [
      Member: Ada
    ]
  ]
]
""", "Place anchors are not supported")

    def test_pluralkit_rejects_place(self):
        self._reject("pluralkit", """
Account
[
  name: n
  email: n@example.org
  Place: Hub
  [
    System: Harbor
    [
      Member: Ada
    ]
  ]
]
""", "Place anchors are not supported")


if __name__ == "__main__":
    unittest.main()
