# PluralBridge Canonical Models

This folder contains twelve self-contained PluralBridge canonical examples.
The authoritative specification is
[`Canonical Model Minimum Base.txt`](Canonical%20Model%20Minimum%20Base.txt).
The repository overview is in [`README.md`](../../README.md). Generated copies
live under
[`sample-output/pluralbridge-system-models/`](../../sample-output/pluralbridge-system-models/README.md).

[`system_models.py`](../../system_models.py) defines the twelve topologies and
assembles each account. [`gen-pluralbridge.py`](../../gen-pluralbridge.py)
checks that assembly and serializes it with insertion-order JSON.
[`generate.py`](../../generate.py) calls that serializer. It writes a generated
copy under `--out` and, with `--sync-system-model-sample-output`, refreshes
the twelve sample-output copies. It does not copy these fixture files, and
canonical generation does not generate avatar images. The committed JSON here
is the canonical serialized form of those topologies and is checked against
generated output for complete object and text equality.

Files:

- `example-001-simple-single-system.json`: one root system with nested groups
- `example-002-multiple-top-level-systems.json`: multiple independent root systems
- `example-003-parent-child-system.json`: Workshop nested under Main House
- `example-004-sibling-systems.json`: explicit sibling peer relationship
- `example-005-related-systems.json`: source diagram labels both Systems related and draws no arrow; the encoded rows display as `related->` each way
- `example-006-subsystem.json`: a Place inside a System (Morgan's Room)
- `example-007-evolving-uncertain-relationship.json`: evolving and unknown type 1 rows on North Wing, both null-target
- `example-008-archived-system.json`: archived System lifecycle plus a type 1 archived row on Old Map; associated records retained; no predecessor edge
- `example-009-non-tree-graph.json`: graph-style relationships across multiple systems
- `example-010-top-level-group-containing-systems.json`: account-level group containing systems
- `example-011-top-level-place-containing-systems.json`: account-level place containing systems and a nested place
- `example-012-non-system-anchors.json`: Place and Group anchors with zero Systems

## Serialized shape

Each example is one `account` with shared peer collections and a hierarchical `tree`.

- One `account` object per document. Shared members and anchors live in account-level peer collections.
- The first property of every account is this config object. It declares avatar configuration for the example. Canonical generation writes the JSON and does not generate avatar images:

```json
"config": {
  "avatar-width": 64,
  "avatar-height": 64,
  "avatar": "solid"
}
```

- Tree nodes reference anchors; member occurrences reference shared members. Repeated occurrences retain one shared member identity. A member occurrence may sit under a System, a Group, or a Place.
- Nesting expresses containment; array position expresses display order.
- Account notes live in `account.notes[]`. These twelve fixtures associate each note with exactly one member through `account.members[].noteIds`. There is no `memberNotes` collection. `validate_export` rejects `noteIds` on a System, Place, or Group anchor. Assignments: 001 `note-001` → `member-001`; 002 `note-001` → `member-003`; 003–005 and 007–008 `note-001` → `member-001` and `note-002` → `member-003`; 006 `note-001` → `member-001` and `note-002` → `member-004`; 009 `note-001` → `member-001`, `note-002` → `member-003`, and `note-003` → `member-004`; 010 and 011 `note-001` → `member-001`. Every other member has `"noteIds": []`. No anchor in these files has `noteIds`; an empty anchor list is omitted. Example 012 omits `notes` and still writes `"noteIds": []` on each of its four members.
- Each ordinary custom field in `account.customFields[]` names its owner with `customFieldTypeCode`, `objectId`, and `objectType`. Type 5 fields belong to a Member (`objectType` `member`). Type 6 fields belong to an Anchor (`system`, `group`, or `place`). Both types share one payload: `description` is the value and `rank` is present. Ownership does not depend on placement or membership. Examples 001–009 have eleven System-owned fields. Example 001 also gives member A three type 5 fields, although A appears under three anchors; each field record appears once. Those fields store values `Host`, `null`, and `Blue`, including a repeated name `Member Role`. Example 012 has Member, Group, and Place owners and no System; Popeye’s type 5 field stores `Navigator`. Examples 010 and 011 omit `customFields`.
- Anchors, relationship rows, and each tree member occurrence carry `visibilityMode`, `visibilityTypeId`, `permissionMode`, and `permissionCode`. Accounts, notes, shared members, and type 5 or type 6 owned fields omit those settings. Canonical examples use inherit policies with null values.
- Current fronting is a Boolean on the shared member and applies across every occurrence, independently of focused anchor. For examples 001–011 it is true when that member appears in a current front-history event (`endedAt` is null and `isLive` is true). Example 12 records `false` for all four members as an explicit fixture decision and has no front-history collection.
- Directed graph records live in `account.relationships[]`. Global definition references, worked JSON, display rules, and the results for Examples 004, 005, 007, 008, and 009 are under [Field-level relationship encoding](#field-level-relationship-encoding). Empty `relationships` collections are omitted.
- `privacyBuckets`, `visibilityScopes`, and access memberships are omitted from this canonical export format. Inherit policies on anchors, relationship rows, and tree occurrences are approved synthetic-example values, not a translation of those collections.
- Empty optional collections are omitted. `example-shape.json` in sample-output is an illustrative reference, not a thirteenth canonical model. Database links, placements, and access mechanisms are separate from this JSON encoding.

Shared modeling notes:

- System–System structure uses directed `relationships`. Containment uses the `tree`.
- Graph records are directed. When a source diagram labels two Systems with the same peer type and draws no arrow, both directions are encoded as separate rows. Those rows still display with direction.
- Model 8 encodes archived as System lifecycle and also records Old Map as a type 1 `archived` row with a null target. Member archival stays on `isArchived`. Per-object archive flags on associated records are independent facts, not a cascade. Historical `linkRole`s serialize as `tags`.

## Field-level relationship encoding

Relationship records live in `account.relationships[]`. The encoding rules below match
[`Canonical Model Minimum Base.txt`](Canonical%20Model%20Minimum%20Base.txt). JSON excerpts
are taken from the committed examples in this folder.

Global definitions are type 1 Relationship (Myself): `evolving`, `unknown`, `archived`; and type 2 Relationship (Other): `friend`, `sibling`, `associated`, `related`. They are not account-owned custom fields. Canonical rows reference them by `customFieldTypeCode` and `relationshipTypeCode`. No global definition identifier is invented.

| Field | Encoding rule |
| --- | --- |
| `relationshipId` | Identifies this row. Unique within `account.relationships[]`. It does not reference another record. |
| `customFieldTypeCode` | `1` for Myself, `2` for Other. |
| `relationshipTypeCode` | The global definition code for that type. |
| `sourceObjectType` / `sourceObjectId` | Required source. `member`, `system`, `group`, or `place`, and an id in that collection. |
| `targetObjectType` / `targetObjectId` | Type 2 target endpoint, or both literal JSON `null` on a type 1 row. |
| `visibilityMode` / `visibilityTypeId` / `permissionMode` / `permissionCode` | Current synthetic fixtures use inherit with null values. Explicit visibility accepts catalog IDs 1, 2, 3, 5, 6, 7, 8, and 9. Explicit permission accepts `viewer`, `editor`, `manager`, or `owner`. |

Each row has one definition and one source. Type 1 rows have a null target. Type 2 rows name a target. Multiple Myself flags use separate rows. The same Myself flag may appear only once on one source. Reverse direction is a separate row. Root and child graph records are omitted; nesting in `account.tree` expresses parent/child containment. When no graph rows remain, `relationships` is omitted.

When a source diagram gives two Systems the same peer label and draws no arrow, these examples encode two directed records, one in each direction. A single arrow in the diagram encodes one directed record. This preserves Example 004's reciprocal sibling records and Example 009's single directed sibling record. "No arrow" describes that diagram. The encoded reciprocal rows produce directional display labels, as in Example 005.

### Sibling example (Example 004)

Day Team (`system-001`) and Night Team (`system-002`) are peer Systems. Reciprocity is two directed type 2 rows. From [`example-004-sibling-systems.json`](example-004-sibling-systems.json):

```json
[
  {
    "relationshipId": "relationship-003",
    "customFieldTypeCode": 2,
    "relationshipTypeCode": "sibling",
    "sourceObjectType": "system",
    "sourceObjectId": "system-001",
    "targetObjectType": "system",
    "targetObjectId": "system-002",
    "visibilityMode": "inherit",
    "visibilityTypeId": null,
    "permissionMode": "inherit",
    "permissionCode": null
  },
  {
    "relationshipId": "relationship-004",
    "customFieldTypeCode": 2,
    "relationshipTypeCode": "sibling",
    "sourceObjectType": "system",
    "sourceObjectId": "system-002",
    "targetObjectType": "system",
    "targetObjectId": "system-001",
    "visibilityMode": "inherit",
    "visibilityTypeId": null,
    "permissionMode": "inherit",
    "permissionCode": null
  }
]
```

`sourceObjectId` `system-001` is Day Team; `system-002` is Night Team. Day Team owns only `custom-field-001` (System Role). Night Team owns no custom field.

### Null-target Myself rows (Example 007)

North Wing (`system-002`) records `evolving` and `unknown` as two separate type 1 rows, both with literal null targets. From [`example-007-evolving-uncertain-relationship.json`](example-007-evolving-uncertain-relationship.json):

```json
[
  {
    "relationshipId": "relationship-003",
    "customFieldTypeCode": 1,
    "relationshipTypeCode": "evolving",
    "sourceObjectType": "system",
    "sourceObjectId": "system-002",
    "targetObjectType": null,
    "targetObjectId": null,
    "visibilityMode": "inherit",
    "visibilityTypeId": null,
    "permissionMode": "inherit",
    "permissionCode": null
  },
  {
    "relationshipId": "relationship-004",
    "customFieldTypeCode": 1,
    "relationshipTypeCode": "unknown",
    "sourceObjectType": "system",
    "sourceObjectId": "system-002",
    "targetObjectType": null,
    "targetObjectId": null,
    "visibilityMode": "inherit",
    "visibilityTypeId": null,
    "permissionMode": "inherit",
    "permissionCode": null
  }
]
```

The Harbor is a peer root, not a relationship target.

### Display combination

Labels that share the same source and the same target are combined for display. Append `->Target` once, using the target object's name, only when a target exists. Null-target Myself rows display without an arrow.

The form `sibling, evolving->B` is illustrative: it is how two labels on one source toward B would combine. No canonical example contains that combination. The closest committed case is Example 007, where two null-target labels combine as `evolving, unknown`.

### Containment vs relationships

Nesting in `account.tree` supplies containment and display order. Relationship rows do not move, parent, or reorder anchors. Example 003 nests The Workshop under Main House, after Main House Group, and has no relationship rows. Examples 001, 002, 006, and 010–012 also omit `relationships`.

Canonical custom fields are type 5 or type 6 owned records. Payload-bearing fields such as Example 004's `custom-field-001` name their owner independently.

Structural member membership is a tree occurrence under the owning System, Group, or Place. Graph relationships do not grant access.

### Results in the canonical examples

| Example | File | Relationship results |
| --- | --- | --- |
| 004 | [`example-004-sibling-systems.json`](example-004-sibling-systems.json) | Day Team `sibling->Night Team`; Night Team `sibling->Day Team`. Two type 2 rows. |
| 005 | [`example-005-related-systems.json`](example-005-related-systems.json) | The Harbor `related->The Archive`; The Archive `related->The Harbor`. Two type 2 rows. |
| 007 | [`example-007-evolving-uncertain-relationship.json`](example-007-evolving-uncertain-relationship.json) | North Wing `evolving, unknown` (no arrows). Two type 1 rows; The Harbor is not a target. |
| 008 | [`example-008-archived-system.json`](example-008-archived-system.json) | Old Map `archived` (no arrow). One type 1 row; no edge to Current System. Member archival stays on `isArchived`. |
| 009 | [`example-009-non-tree-graph.json`](example-009-non-tree-graph.json) | A `related->B`; B `sibling->C`; C `associated->A`. Three directed type 2 rows; the reverse of each is omitted. |

Examples 001, 002, 003, 006, and 010–012 have no relationship rows.

## Per-example encoding notes

### Model 5: Related Systems

Related is not parent/child and does not grant access. The source diagram labels both Systems related and draws no arrow, so both directions are encoded. Those rows display as The Harbor `related->The Archive` and The Archive `related->The Harbor`. JSON and display results are under [Field-level relationship encoding](#field-level-relationship-encoding).

### Model 6: Nested Place

Encoding: Harbor is the only System. Morgan's Room is a Place nested under Harbor in the tree. Alex, Morgan, and Rae are Harbor members and Harbor Group members. M1 and M2 belong to the Place and are not Harbor System members. The name "Morgan's Room" is a label. This example has no relationship rows. `exampleName` is "Nested Structure Model"; the filename is unchanged.

### Model 7: Evolving Relationship

North Wing and The Harbor are both top-level Systems. Do not name the connection as parent, child, sibling, related, subsystem, or ownership. JSON and display results are under [Field-level relationship encoding](#field-level-relationship-encoding).

### Model 8: Archived System

Encoding: Old Map is a System that is no longer active. Encode lifecycle on that System: status archived, isArchived true. Current System remains status active, isArchived false. The `archived` graph record is a type 1 null-target row on Old Map, not a predecessor edge to Current System. Member archival stays on `isArchived`. JSON and display results are under [Field-level relationship encoding](#field-level-relationship-encoding).

Historical meaning is preserved by retaining Old Map and its existing members, groups, notes, front history, and associations. Archiving the System does not automatically change the lifecycle state of those associated objects. Per-object archive flags on those associated records are independent facts, not an automatic cascade.

### Model 9: Directed Graph

Encode exactly the three directed edges drawn here. Do not add B related -> A, C sibling -> B, or A associated -> C. Reciprocal records are used only where a diagram labels both sides with no arrow. JSON and display results are under [Field-level relationship encoding](#field-level-relationship-encoding).

### Model 12: Non-System Anchors

Central Hub is a root Place. It contains the Harbor and Main House Groups; Main House contains the Waiting Room Place. These placements are the tree. Popeye and Gilligan belong to Harbor; Mickey and Minnie belong to Waiting Room. Minnie is not also listed under Harbor.

There are no Systems or System relationships in this example. Notes and front-history collections are omitted because the example specifies no individual records for them. Shared members still carry explicit `fronting: false` as a fixture decision. No System is invented to support these anchors.

Three synthetic custom fields show ownership without a System: `custom-field-001` belongs to Popeye (type 5, value `Navigator`, rank 1), `custom-field-002` to The Harbor Group (type 6, value `Harbor`, rank 1), and `custom-field-003` to the Central Hub Place (type 6, value `Hub`, rank 1).

## Verified generation

```sh
python3 generate.py --out DIR
python3 generate.py --out DIR --sync-system-model-sample-output
python3 -m unittest discover -s . -p 'test_*.py' -v
```

`--out DIR` must be a new temporary directory, not this fixtures folder. `--sync-system-model-sample-output` refreshes only the twelve canonical JSON files under `sample-output/pluralbridge-system-models/` and does not overwrite `example-shape.json`.

## Deferred questions (for a future GitHub discussion)

Recorded here only. Not opened or published.

### Independent archive states of associated objects

Archiving a System does not automatically change the lifecycle of its members, groups, notes, front history, or associations. Model 8 currently keeps per-object archive flags as independent facts. Open questions: which associated objects may be archived independently; how those flags are presented; and whether any later cascade or inheritance rule is wanted.
