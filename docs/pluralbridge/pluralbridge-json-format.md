# PluralBridge canonical JSON format

This document describes every record type and serialized field currently present in the twelve canonical examples.

Sources:

- `fixtures/pluralbridge-system-models/example-001-simple-single-system.json` through `example-012-non-system-anchors.json`
- Relationship encoding in `fixtures/pluralbridge-system-models/README.md`
- `fixtures/pluralbridge-system-models/Canonical Model Minimum Base.txt`
- `sample-output/pluralbridge-system-models/example-shape.json`
- `system_models.py`, where needed to establish generation behavior

Presence in the examples does not by itself establish that a field is required by the format. Observed values do not establish a complete allowed vocabulary.

The current encoding omits empty optional account collections: `notes`, `customFields`, `relationships`, and `frontHistory`. Empty `members` and `children` arrays on tree nodes remain present. Other empty-collection requirements are identified below.

`privacyBuckets`, `visibilityScopes`, and access `memberships` are not export containers in this format.

## Identifiers and references

Identifiers and references are scoped to the single account in the document.

| Identifier | Defined on | Referenced from |
| --- | --- | --- |
| `accountId` | `account.accountId` | Not referenced by other records in this JSON. |
| `memberId` | `account.members[].memberId` | Tree member occurrences, `account.frontHistory[].memberIds`, and `objectId` on type 5 custom fields. |
| `noteId` | `account.notes[].noteId` | Member `noteIds`. Canonical validation rejects anchor `noteIds`. |
| `fieldId` | `account.customFields[].fieldId` | Owned type 5 and type 6 field identity. Canonical relationship rows do not use `fieldId`. |
| `anchorId` | `account.anchors[].anchorId` | Tree nodes, canonical relationship endpoints whose object type is `system`, `group`, or `place`, and `objectId` on type 6 custom fields. |
| `relationshipId` | `account.relationships[].relationshipId` | Not referenced by other records. |
| `frontHistoryId` | `account.frontHistory[].frontHistoryId` | Not referenced by other records. |

Shared member payload is stored once in `account.members[]`. A tree occurrence references that member and carries occurrence-specific settings.

- `noteIds` on a shared member associates that member with account notes. There is no `memberNotes` collection. `validate_export` rejects `noteIds` on a System, Place, or Group anchor, so those lists are invalid for the twelve canonical exports. An empty member list is kept. An empty anchor list is omitted. A feed import may still record `noteIds` on the anchor that cited the note; that path checks references and does not call `validate_export`.
- An ordinary custom field identifies its single owner with `objectId` and `objectType`. Canonical members, anchors, tree nodes, and occurrences do not carry `fieldIds`. Feed imports use the same owned-field records and do not write `fieldIds`. That path still does not call `validate_export`, because feed imports omit `username`, skip twelve-example topology, and may keep anchor `noteIds`.
- A canonical relationship row references a global type 1 or type 2 definition through `customFieldTypeCode` and `relationshipTypeCode`.
- Global relationship definitions are not account-owned custom fields.

A type 1 target is literal JSON `null`. A type 2 target names an endpoint. Target values are never `0`, `""`, or `"null"`.

Tree nesting expresses containment. Array order in `tree`, `children`, and occurrence `members` expresses display order. Relationship rows do not reposition anchors.

## Document envelope

**Path:** `$`

One document containing a single account and export metadata.

```json
{
  "account": {},
  "audit": {},
  "pluralBridgeExport": {},
  "provenance": {}
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `account` | object | The single account payload. | Present in all twelve examples. |
| `audit` | object | Export-level timestamps. | Present in all twelve examples. |
| `pluralBridgeExport` | object | Header identifying the synthetic example. | Present in all twelve examples. |
| `provenance` | object | Information about how the example was produced. | Present in all twelve examples. |

## Account

**Path:** `$.account`

Account identity, shared record collections, and the placement tree.

The following example shows the collections together to identify their locations. Empty optional collections are omitted in generated output.

```json
{
  "config": {
    "avatar-width": 64,
    "avatar-height": 64,
    "avatar": "solid"
  },
  "accountId": "account-001",
  "displayName": "Example 1",
  "email": "example-1@pluralbridge.org",
  "status": "Active",
  "username": "example-1",
  "members": [],
  "notes": [],
  "customFields": [],
  "anchors": [],
  "tree": [],
  "relationships": [],
  "frontHistory": []
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `config` | object | Account avatar defaults: `avatar-width`, `avatar-height`, and `avatar`. | First account property in all twelve canonical examples, with values `64`, `64`, and `solid`. Feed imports write the same keys from the feed’s resolved global default. |
| `accountId` | string | Account identifier. Observed pattern: `account-NNN`. | Present in all twelve examples. |
| `displayName` | string | Account display name. | Present in all twelve examples. |
| `email` | string | Account email address. | Present in all twelve examples. |
| `status` | string | Account lifecycle label. Observed value: `Active`. | Present in all twelve examples. Complete vocabulary unresolved. |
| `username` | string | Account username. | Present in all twelve examples. |
| `members` | array | Shared member records. | Present and non-empty in all twelve examples. Empty-account behavior unresolved. |
| `notes` | array | Account-owned note records, associated with members through `noteIds`. | Present in 001–011; omitted in 012. Omitted when empty. |
| `customFields` | array | Custom fields owned by a Member or Anchor. | Present in 001–009 and 012; omitted in 010–011. Omitted when empty. |
| `anchors` | array | Shared System, Group, and Place records. | Present and non-empty in all twelve examples. Empty-account behavior unresolved. |
| `tree` | array | Root anchor placements and their nested structure. | Present and non-empty in all twelve examples. Empty-account behavior unresolved. |
| `relationships` | array | Type 1 Myself rows and type 2 Other rows. | Present in 004, 005, 007, 008, and 009. Omitted when empty. |
| `frontHistory` | array | Historical and current fronting events. | Present in 001–011; omitted in 012. Omitted when empty. |

Accounts have no individual policies. Canonical examples and feed imports omit account-level policy fields. See **Visibility and permissions**.

## Shared members

**Path:** `$.account.members[]`

One shared record per member. Member-wide payload applies wherever that member appears in the tree.

```json
{
  "memberId": "member-001",
  "color": "#69d563",
  "description": "Synthetic member A.",
  "displayName": "A",
  "isArchived": false,
  "pronouns": "she/her",
  "noteIds": ["note-001"],
  "fronting": true
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `memberId` | string | Member identity, unique within the account’s member collection. | Present on every member. |
| `displayName` | string | Member display name. | Present on every member. |
| `fronting` | boolean | Current fronting state across every occurrence of this member, independent of focused anchor. | Present on every member. |
| `isArchived` | boolean | Member archive flag. This is Member archival; it is not stored as a type 1 relationship row. Independent of an anchor’s archive state. | Present on every member. True on Example 008 members 003 and 004. |
| `fieldIds` | array of string | Obsolete member field references. Invalid in canonical exports and feed imports. | Absent. |
| `noteIds` | array of string | References to notes associated with this member. | Present on every member. Empty when no notes are associated. |
| `color` | string | Member color. Observed form: hexadecimal `#rrggbb`. | Present in 001–011; omitted in 012. |
| `description` | string | Member description. | Present in 001–011; omitted in 012. |
| `pronouns` | string | Member pronouns. | Present in 001–011; omitted in 012. |
| `archivedReason` | string | Explanation of the member’s archived state. | Present only on Example 008 members 003 and 004. |

Each canonical note is listed on exactly one member through `noteIds`. A second member listing the same note, a note with no member, or a `noteIds` entry that does not name a note in `account.notes` fails validation. Examples 001, 010, and 011 assign `note-001` to `member-001`. Example 002 assigns it to `member-003`. Examples 003–005 and 007–008 assign `note-001` to `member-001` and `note-002` to `member-003`. Example 006 assigns `note-001` to `member-001` and `note-002` to `member-004`. Example 009 assigns `note-001` to `member-001`, `note-002` to `member-003`, and `note-003` to `member-004`. Example 012 has no notes. That assignment is example data, not a restriction that notes can belong only to the first member.

In Examples 001–011, current fronting is derived from events where `endedAt` is `null` and `isLive` is `true`. Example 012 explicitly sets every member’s `fronting` to `false` without generating front-history events.

Shared member records do not carry policies. Member policies belong to individual tree placements.

## Notes

**Path:** `$.account.notes[]`

Account note records. Ownership is the member `noteIds` list. The twelve canonical examples do not put `noteIds` on anchors, and `validate_export` rejects that list. Feed imports can still record a note on the Place, System, or Group that cited it. That anchor list is not copied onto the members placed inside the anchor.

```json
{
  "noteId": "note-001",
  "body": "Synthetic note text.",
  "supportsMarkdown": true,
  "title": "Example note"
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `noteId` | string | Note identity, unique within the account’s note collection. | Present on every note. |
| `title` | string | Note title. | Present on every canonical note. |
| `body` | string | Note body text. | Present on every canonical note. |
| `supportsMarkdown` | boolean | Whether the note body supports Markdown. | Present on every canonical note; observed value is `true`. |
| `isArchived` | boolean | Note archive flag, independent of anchor archive state. | Present on both Example 008 notes; omitted elsewhere. |
| `tags` | array of string | Extensible descriptive labels. | Example 008 note 002 has `historical-note`; omitted elsewhere. |

Note titles and bodies describe the subject of the note. Ownership is the member `noteIds` list.

## Custom fields

**Path:** `$.account.customFields[]`

Ordinary custom fields, each owned by one Member or Anchor, occupy this collection. Global relationship definitions are not stored here.

Type 6 Anchor field:

```json
{
  "fieldId": "custom-field-001",
  "customFieldTypeCode": 6,
  "description": "Harbor",
  "fieldName": "System Role",
  "objectId": "system-001",
  "objectType": "system",
  "rank": 1
}
```

Type 5 Member field:

```json
{
  "fieldId": "custom-field-002",
  "customFieldTypeCode": 5,
  "description": "Host",
  "fieldName": "Member Role",
  "objectId": "member-001",
  "objectType": "member",
  "rank": 1
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `fieldId` | string | Field identity, unique within the account’s custom-field collection. | Present on every field. |
| `customFieldTypeCode` | integer | PluralBridge custom-field type. `5` for a Member field, `6` for an Anchor field. | Required on every canonical field. |
| `objectId` | string | The owning `memberId` or `anchorId`. | Required on every canonical field. |
| `objectType` | string | `member` for type 5. `system`, `group`, or `place` for type 6. | Required on every canonical field. |
| `fieldName` | string | User-visible field label. | Present on every field. |
| `description` | string or null | Stored value of a type 5 or type 6 field. | Present on every canonical field. Values may be `null`. |
| `rank` | integer or null | Display rank of a type 5 or type 6 field. | Present on every canonical field. `null` is valid. |
| `visibility` | object | Visibility settings for this field. | Absent on type 5 and type 6 fields. |
| `permissions` | object | Permission settings for this field. | Absent on type 5 and type 6 fields. |

Field identity is established by `fieldId`, not `fieldName`. Labels do not establish identity or uniqueness.

PluralBridge defines seven custom-field type codes: 1 Relationship (Myself), 2 Relationship (Other), 3 Visibility, 4 Permissions, 5 Member, 6 Anchor, and 7 Custom. Canonical custom-field records use 5 and 6. Canonical relationship rows reference the global type 1 and type 2 definitions. Type 7 remains reserved and has no canonical record shape.

### Canonical ownership

- `customFieldTypeCode`, `objectId`, and `objectType` are required together on every ordinary field.
- A type 5 field has `objectType` `member`, and its `objectId` must match a `memberId` in `account.members`.
- A type 6 field has `objectType` `system`, `group`, or `place`, and its `objectId` must match an anchor in `account.anchors` with that same `objectType`. The three anchor types are equally valid owners, and no System is required.
- The owner is resolved only from that pair. Placement in the tree and membership do not affect ownership, and the owner type is never inferred from the identifier.
- A member that appears under several anchors owns one record per field.
- Every canonical custom field names an owner. Relationship rows do not reference account custom fields.

`validate_custom_field_ownership`, called by `validate_export` and by feed `check_import_export`, enforces these rules. Feed imports do not invent owners for unused definitions.

| Example | Owned fields |
| --- | --- |
| 001–009 | `custom-field-001`, type 6, owned by `system-001`. |
| 002 and 005 | `custom-field-002`, type 6, owned by `system-002`. |
| 001 | `custom-field-002`, `custom-field-003`, and `custom-field-004`, type 5, owned by `member-001`, who appears under three anchors. Each field record appears once. |
| 012 | `custom-field-001` (type 5, `member-001`), `custom-field-002` (type 6, `group-001`), `custom-field-003` (type 6, `place-001`). |

Type 5 and type 6 fields store the owner’s value in `description`. There is no separate value record. The two types share one record structure. They differ only in type code and owner.

### Owned field records

Type 5 records follow PluralBridge member custom fields. Type 6 uses that same export contract for System, Group, and Place owners. Type 6 is defined here before PluralBridge Anchor-field SQL, API, and GUI exist. Generation and stored-record validation are separate.

**Input normalization.** Generation trims surrounding spaces from `fieldName`, matching PluralBridge member-field save (`LTRIM`/`RTRIM` and `Trim(' ')`). A tab or prohibited line break in the input name is rejected and is not trimmed away.

**Stored names.** A stored `fieldName` must already be trimmed, non-blank, at most 510 UTF-16 units, and free of tabs and of CR, LF, U+0085, U+2028, and U+2029. Duplicate names are valid, including on the same owner.

**Values.** `description` is the value. It may be `null`, `""`, or a string that contains tabs. The same prohibited line breaks are invalid. Values are not trimmed.

**Rank.** PluralBridge’s member-field reader accepts a null rank. Canonical validation therefore accepts `null`, duplicate ranks, and gaps on both type 5 and type 6. A non-null rank must be an integer from 1 to 2147483647. Rank uniqueness is not required.

**Synthetic generation.** Generated fixtures assign each owner’s fields deterministic ranks 1..n in spec order. Rank is scoped to the owner pair `(objectType, objectId)`. Those positive ranks are a generation choice. A valid stored record may still have a null rank.

**Legacy properties.** Type 5 and type 6 records omit `fieldType`, `supportsMarkdown`, `visibility`, and `permissions`. Feed imports write the same owned-field shape. `validate_references` rejects `fieldIds` and any custom field that is not type 5 or type 6.

Generation emits owned-field keys in the order shown above. `validate_owned_field_records` checks the required keys independently of their order.

### PluralBridge API operational requirements

The PluralBridge API applies access rules when it reads or writes member custom fields. These rules govern API operations and are separate from canonical ownership, which does not depend on them.

- `api/me/members/{memberId}/custom-fields` requires a selected System, Group, or Place anchor and its branch (`MemberCustomFieldsController.TryAnchor`).
- `dbo.pb_read_member_custom_fields` and `dbo.pb_save_member_custom_field` require the member to have a placement under a system, group, or place in that account.

## Anchors

**Path:** `$.account.anchors[]`

Shared System, Group, and Place records. Tree nodes reference these records by `anchorId`.

Anchor names must be unique across the account’s anchors, including across different anchor types.

System example:

```json
{
  "anchorId": "system-001",
  "objectType": "system",
  "color": "#8367ea",
  "description": "A System containing members and groups.",
  "name": "The Harbor",
  "visibilityMode": "inherit",
  "visibilityTypeId": null,
  "permissionMode": "inherit",
  "permissionCode": null
}
```

Group example:

```json
{
  "anchorId": "group-001",
  "objectType": "group",
  "color": "#cccccc",
  "description": "A group of members.",
  "name": "Musicians",
  "visibilityMode": "inherit",
  "visibilityTypeId": null,
  "permissionMode": "inherit",
  "permissionCode": null
}
```

Place example:

```json
{
  "anchorId": "place-001",
  "objectType": "place",
  "color": "#4f8fcf",
  "description": "A Place with its own member structure.",
  "name": "Morgan's Room",
  "visibilityMode": "inherit",
  "visibilityTypeId": null,
  "permissionMode": "inherit",
  "permissionCode": null
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `anchorId` | string | Anchor identity, unique within the account’s anchor collection. | Present on every anchor. |
| `objectType` | string | Anchor kind. Current anchor types: `system`, `group`, `place`. | Present on every anchor. |
| `name` | string | User-visible anchor name. | Present on every anchor. |
| `color` | string | Anchor color. Observed form: hexadecimal color. | Present in 001–011; omitted in 012. |
| `description` | string | Anchor description. | Present in 001–011; omitted in 012. |
| `fieldIds` | array of string | Obsolete anchor field references. Invalid in canonical exports and feed imports. | Absent. |
| `noteIds` | array of string | Anchor note list. Invalid on the twelve canonical exports: `validate_export` rejects it. | Omitted when empty. A feed import may still write it on the anchor that cited the note. |
| `isArchived` | boolean | Archive flag for this anchor. Independent of the type 1 `archived` row and other records’ archive flags. | Present on both Systems and both Groups in Example 008. |
| `status` | string | System lifecycle state. Observed values: `active`, `archived`. | Present on Example 008 Systems only. |
| `archivedAt` | string | Archive timestamp. Observed form: UTC timestamp ending in `Z`. | Present on Example 008 Old Map only. |
| `archivedReason` | string | Reason for archiving. | Present on Example 008 Old Map only. |
| `tags` | array of string | Extensible descriptive labels. | Example 008 Old Map Group has `historical-organization`. |
| `visibilityMode` | string | `unset`, `inherit`, or `explicit`. | Present on every anchor. Canonical examples use `inherit`. |
| `visibilityTypeId` | integer or null | Catalog visibility ID when `visibilityMode` is `explicit`. | Null for `unset` and `inherit`. |
| `permissionMode` | string | `unset`, `inherit`, or `explicit`. | Present on every anchor. Canonical examples use `inherit`. |
| `permissionCode` | string or null | `viewer`, `editor`, `manager`, or `owner` when `permissionMode` is `explicit`. | Null for `unset` and `inherit`. |

Anchor policies belong to the Anchor. Anchors do not carry `permissionIds` or `visibilityIds`.

System, Group, and Place anchors can all own type 6 custom fields. The field record names its owner; see **Custom fields**.

## Tree nodes

**Path:** `$.account.tree[]`, recursively through `children[]`

An occurrence of an anchor in the containment tree.

```json
{
  "anchorId": "system-001",
  "members": [
    {
      "memberId": "member-001",
      "visibilityMode": "inherit",
      "visibilityTypeId": null,
      "permissionMode": "inherit",
      "permissionCode": null
    }
  ],
  "children": [
    {
      "anchorId": "group-001",
      "members": [],
      "children": []
    }
  ]
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `anchorId` | string | Reference to a shared anchor record in this account. | Present on every node. |
| `members` | array | Member occurrences directly under this anchor placement, in display order. | Present on every node; `[]` when empty. |
| `children` | array | Child anchor placements, using this same recursive record shape. | Present on every node; `[]` for leaves. |

The root `tree` array contains top-level placements. Each anchor appears at most once in the current examples.

Example 003 places The Workshop beneath Main House. It has no separate child relationship row.

Relationship records do not add, remove, reorder, or reparent tree nodes.

## Member occurrences

**Path:** `$.account.tree[].members[]`, including recursively nested tree nodes

A reference to a shared member under one anchor placement, with settings specific to that occurrence.

```json
{
  "memberId": "member-001",
  "visibilityMode": "inherit",
  "visibilityTypeId": null,
  "permissionMode": "inherit",
  "permissionCode": null
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `memberId` | string | Reference to a shared member in this account. The same identifier may appear beneath several anchors. | Present on every occurrence. |
| `visibilityMode` | string | Placement visibility mode. | Present on every occurrence. |
| `visibilityTypeId` | integer or null | Explicit catalog visibility ID. | Null unless `visibilityMode` is `explicit`. |
| `permissionMode` | string | Placement permission mode. | Present on every occurrence. |
| `permissionCode` | string or null | Explicit permission code. | Null unless `permissionMode` is `explicit`. |
| `tags` | array of string | Extensible descriptive labels. | Example 008 occurrences under Old Map have `historical-system-member`. |

Occurrences do not duplicate the shared member’s `fronting`, `noteIds`, custom fields, or descriptive payload.

## Visibility and permissions

**Paths:**

- `$.account.anchors[]`
- Tree member occurrence
- `$.account.relationships[]`

Policies mirror the PluralBridge API contract. Each owner carries four fields:

```json
{
  "visibilityMode": "inherit",
  "visibilityTypeId": null,
  "permissionMode": "inherit",
  "permissionCode": null
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `visibilityMode` | string | `unset`, `inherit`, or `explicit`. | Required on every policy owner. |
| `visibilityTypeId` | integer or null | Catalog ID for explicit visibility. | Null when the mode is `unset` or `inherit`. Explicit accepts `1`, `2`, `3`, `5`, `6`, `7`, `8`, or `9`. |
| `permissionMode` | string | `unset`, `inherit`, or `explicit`. | Required on every policy owner. |
| `permissionCode` | string or null | `viewer`, `editor`, `manager`, or `owner`. | Null when the mode is `unset` or `inherit`. Required when the mode is `explicit`. |

Visibility remains single-selection. Catalog ID `4` (`SELECTED_PEOPLE`) is installed and reserved; it is not a valid explicit value.

| ID | Code | Name |
| --- | --- | --- |
| 1 | `ONLY_YOU` | Only you |
| 2 | `TRUSTED_FRIENDS` | Trusted friends |
| 3 | `ALL_FRIENDS` | All friends |
| 4 | `SELECTED_PEOPLE` | Selected people (reserved) |
| 5 | `THERAPISTS` | Therapists |
| 6 | `PHYSICIANS` | Physicians |
| 7 | `FAMILY_MEMBERS` | Family members |
| 8 | `PARTNERS` | Partners |
| 9 | `CAREGIVERS` | Caregivers |

Policy ownership:

- Anchor policies belong to the Anchor.
- Member policies belong to individual placements. The same member may carry different policies under different anchors.
- Myself relationship policies belong to the source object and are shared across its type 1 rows.
- Other relationship policies belong to individual directed type 2 rows.
- Accounts and notes have no individual policies.
- Shared members and type 5 or type 6 fields have no policies.

Type 3 and type 4 catalog definitions are global. This format does not serialize those definition rows or invent definition identifiers.

The twelve canonical examples use inherit policies. They do not specify the complete inheritance-resolution algorithm.

## Relationships

**Path:** `$.account.relationships[]`

A type 1 Myself row or a type 2 Other row. Global definitions are referenced by type code. They are not account-owned custom fields, and no global definition identifier is invented.

Type 2 example:

```json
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
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `relationshipId` | string | Identity of this relationship row, unique within the collection. | Present on every row. |
| `customFieldTypeCode` | integer | `1` for Myself, `2` for Other. | Present on every row. |
| `relationshipTypeCode` | string | Global definition code. Type 1: `evolving`, `unknown`, `archived`. Type 2: `friend`, `sibling`, `associated`, `related`. | Present on every row. |
| `sourceObjectType` | string | `member`, `system`, `group`, or `place`. | Present on every row. |
| `sourceObjectId` | string | Source `memberId` or `anchorId`. | Present on every row. |
| `targetObjectType` | string or null | Type 2 target type, or JSON `null` on a type 1 row. | Always present. |
| `targetObjectId` | string or null | Type 2 target id, or JSON `null` on a type 1 row. | Always present. |
| `visibilityMode` | string | Relationship visibility mode. | Present on every canonical row. |
| `visibilityTypeId` | integer or null | Explicit catalog visibility ID. | Null unless the mode is `explicit`. |
| `permissionMode` | string | Relationship permission mode. | Present on every canonical row. |
| `permissionCode` | string or null | Explicit permission code. | Null unless the mode is `explicit`. |

Type 1 example:

```json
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
}
```

Relationship rules:

- One row identifies one global definition and one source. Type 2 rows also name a target.
- Reverse direction requires a separate row.
- Multiple Myself flags require separate rows. The same flag may appear only once on one source.
- Labels sharing a source and target are combined for display.
- A type 2 target appends `->Target`.
- Type 1 rows have no arrow.
- Members relate to Members. Anchors relate to Anchors. Friend is Member-only.
- Member archival uses `isArchived`. Anchor archival uses a type 1 `archived` row.
- Inherit-only relationship policies are the current synthetic fixture scope. PluralBridge also supports `unset` and `explicit` relationship policies.
- Relationship rows do not express tree containment.
- No `root` or `child` relationship rows are emitted.
- Empty relationship collections are omitted.
- Feed imports use the same canonical type 1 and type 2 rows. Obsolete relationship keys `sourceAnchorId`, relationship `fieldId`, and `targetAnchorId` are rejected. Owned custom-field records still use `fieldId`. Anchor `noteIds` remain a feed-specific limitation and are not migrated in this stage.

Approved example results:

| Example | Relationships |
| --- | --- |
| 004 | Day Team `sibling->Night Team`; Night Team `sibling->Day Team`. |
| 005 | The Harbor `related->The Archive`; The Archive `related->The Harbor`. |
| 007 | North Wing has separate `evolving` and `unknown` rows, both null-target. |
| 008 | Old Map has a type 1 `archived` row. Member archival stays on `isArchived`. Archive flags remain independent. |
| 009 | A `related->B`; B `sibling->C`; C `associated->A`. |

Examples 001, 002, 003, 006, and 010–012 have no relationship rows. The twelve examples contain ten relationship rows in total.

`sibling, evolving->B` illustrates combined display syntax; that combination is not present in the canonical examples.

## Front history

**Path:** `$.account.frontHistory[]`

Historical and current fronting events, distinct from each member’s current `fronting` Boolean.

```json
{
  "frontHistoryId": "front-002",
  "endedAt": null,
  "isLive": true,
  "memberIds": ["member-001", "member-002"],
  "startedAt": "2026-01-01T13:00:00Z",
  "status": "co-fronting"
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `frontHistoryId` | string | Event identity, unique within the event collection. | Present on every event. |
| `memberIds` | array of string | References to participating shared members. | Present and non-empty on every canonical event. |
| `startedAt` | string | Event start timestamp. Observed form: `YYYY-MM-DDTHH:MM:SSZ`. | Present on every event; never null. |
| `endedAt` | string or null | Event end timestamp, or `null` while open. | Present on every event. |
| `isLive` | boolean | Live-event flag. | Present on every event. Current canonical events combine `true` with `endedAt: null`. |
| `status` | string or null | Event status label. Observed values: `co-fronting`, `historical`, and `null`. | Present on every event. Complete vocabulary unresolved. |
| `isArchived` | boolean | Event archive flag, independent of anchor archive state. | Present on both Example 008 events. |
| `tags` | array of string | Extensible descriptive labels. | Example 008 event 002 has `historical-fronting-context`. |

Examples 001–011 derive member-wide current fronting from their live, open events. Example 012 supplies explicit false values without events.

The current records have no anchor reference. Their participants are identified by `memberIds`.

Fronting visibility was discussed as a requirement, but the current JSON does not define where that setting is serialized. See **Pending model alignment**.

## Export metadata

**Path:** `$.pluralBridgeExport`

Header describing the synthetic example.

```json
{
  "exampleId": "example-001",
  "exampleName": "Simple Single-System Model",
  "exportKind": "self-contained-pluralbridge-example",
  "exportVersion": "0.1-draft",
  "modelingNote": "Synthetic PluralBridge example with one account and one System."
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `exampleId` | string | Example identifier, matching the filename prefix. | Present in all twelve examples. |
| `exampleName` | string | Human-readable example name. | Present in all twelve examples. |
| `exportKind` | string | Export classification. Observed value: `self-contained-pluralbridge-example`. | Present in all twelve examples. |
| `exportVersion` | string | Format-version marker. Observed value: `0.1-draft`. | Present in all twelve examples. Versioning semantics unresolved. |
| `modelingNote` | string | Explanation of what the synthetic example demonstrates. | Present in all twelve examples. |

Example 006 is named `Nested Structure Model`; its filename remains `example-006-subsystem.json`.

## Audit metadata

**Path:** `$.audit`

Export-document timestamps. Retained database audit records are not serialized here.

```json
{
  "createdAt": "2026-01-01T00:00:00Z",
  "updatedAt": "2026-01-01T00:00:00Z"
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `createdAt` | string | Export-level creation timestamp. | Present in all twelve examples; a fixed synthetic timestamp is used. |
| `updatedAt` | string | Export-level update timestamp. | Present in all twelve examples; currently equal to `createdAt`. |

General lifecycle behavior for these timestamps has not been specified.

## Provenance

**Path:** `$.provenance`

Information about the source and production of the example.

```json
{
  "lossyMappings": [],
  "source": "synthetic",
  "sourceGenerator": "plural-synthetic",
  "sourceIdsPreserved": true
}
```

Example 012:

```json
{
  "lossyMappings": [],
  "source": "synthetic",
  "sourceDocument": "PluralBridge-Plural-Maps-and-Design-Rules.txt",
  "sourceExample": 12,
  "sourceGenerator": "example-012-document-transcription",
  "sourceIdsPreserved": false
}
```

| Field | JSON type | Meaning | Presence / null handling |
| --- | --- | --- | --- |
| `lossyMappings` | array | Information about mappings that lose source meaning or data. | Present as `[]` in all examples. Non-empty element shape unresolved. |
| `source` | string | Source classification. Observed value: `synthetic`. | Present in all twelve examples. |
| `sourceGenerator` | string | Producer identifier. | `plural-synthetic` in 001–011; `example-012-document-transcription` in 012. |
| `sourceIdsPreserved` | boolean | Whether identifiers from the source were preserved. | True in 001–011; false in 012. |
| `sourceDocument` | string | Historical source-document filename. | Present only in 012. The current specification’s filename differs. |
| `sourceExample` | number | Example number in the source document. | Present only in 012, with value `12`. |

## Tags

**Paths:**

- `$.account.anchors[].tags`
- `$.account.notes[].tags`
- `$.account.frontHistory[].tags`
- Tree member occurrence `tags`

Arrays of extensible string labels. Current historical tags preserve descriptive source metadata.

```json
{
  "tags": ["historical-note"]
}
```

| Observed value | Location |
| --- | --- |
| `historical-organization` | Example 008 Old Map Group. |
| `historical-note` | Example 008 note 002. |
| `historical-fronting-context` | Example 008 front-history event 002. |
| `historical-system-member` | Example 008 member occurrences directly under Old Map. |

Tags do not establish containment or replace relationship records. Unrecognized tags may be ignored by consumers that cannot use them.

Empty tag arrays are omitted in the current examples.

## Illustrative shape file

`sample-output/pluralbridge-system-models/example-shape.json` illustrates the core account, shared records, and tree occurrence shape.

It is not a thirteenth canonical example and is not generated.

Compared with the twelve canonical examples:

- It omits export metadata and several account identity fields.
- It omits relationships and front history.
- It demonstrates a type 5 custom field owned by a member, with `description` as the value and a `rank`.
- It demonstrates explicit occurrence visibility using catalog ID `1`.
- Its notes omit `supportsMarkdown` and have no policies.
- Its type 5 custom field omits `fieldType`, `supportsMarkdown`, `visibility`, and `permissions`.

These differences must be distinguished from formal required-field rules, which remain to be completed.

## Pending model alignment

The current JSON files and the newer generator-feed discussion are not yet fully aligned.

1. **Account defaults:** Accounts have no individual policies. Feed imports do not add `username` when the feed does not supply one. Account `Permission:` and `Visibility:` lines are reported as gaps.

2. **Anchor settings:** Anchor policies are serialized on `account.anchors[]` with the four PluralBridge API fields.

3. **Fronting visibility:** Fronting was specified to have visibility without a separate fronting-permission setting. The current JSON has no explicit fronting-visibility representation.

4. **Roles and permissions:** Role names and operation permissions must be defined separately. Existing role-like UI values are not an approved operation-permission vocabulary.

5. **Custom-field values:** Type 5 and type 6 owned fields store the value in `description`. Canonical relationship rows reference global type 1 and type 2 definitions. Type 7 remains reserved.

These are documented gaps. Feed imports use the same four policy fields as the canonical examples.

## Feed-import policies

Feed imports write anchor and placement policies with `visibilityMode`, `visibilityTypeId`, `permissionMode`, and `permissionCode`. Omitted settings become inherit with null values. `username` stays present on the twelve examples and is omitted on feed imports.

The PluralBridge adapter maps catalog names to IDs and accepts one permission code. Legacy visibility `self` maps to explicit catalog ID `1`, the same as `only you`. It rejects reserved `selected people`, the older `read`/`write` tokens, and multi-permission lists. Account `Permission:` and `Visibility:` are reported as gaps because accounts have no individual policies. Notes are written without policies.

Simply Plural, PluralKit, and PluralPort keep the shared feed vocabulary, including `self` and `read`/`write`.

## Feed-import avatars

**Paths:** `$.account.config`, `$.account.anchors[].config`, `$.account.members[].config`

The twelve canonical examples already store `account.config` as 64 × 64 `solid`. This section is the feed-import resolution. Generating PNG files for those twelve examples is not part of the feed importer.

Without a `Config` block the global default is width `64`, height `64`, and avatar `none`. A `Config` value replaces one attribute at a time. An anchor bracket then replaces attributes for members declared in that bracket, outer anchor before inner anchor. A member or member-range block replaces attributes again. The position of a setting inside the brackets does not matter.

`account.config` stores that resolved global default. It uses `avatar-width`, `avatar-height`, and `avatar`. `color` is added there only when `Config` itself sets `#RRGGBB`. An anchor `config` stores only the attributes written on that anchor. A shared member `config` stores only the attributes written on that member, including `color` when the member sets it. Tree occurrences do not receive `config`.

One shared member has one avatar. An attribute written on the member applies to every placement. A later placement that omits it does not clear it. Two member blocks that set different values are an error, as are enclosing scopes that disagree on an attribute the member never sets. The message names both member declaration lines and the setting lines. The importer does not keep the later request.

PNG files are written beside the feed JSON:

`out/imports/pluralbridge/<feed-stem>-avatars/<memberId>.png`

`<memberId>` is `account.members[].memberId`. That directory belongs to one feed. A successful rerun removes PNGs in that directory that the new run did not generate. It does not clear `out/` or another feed’s directory. `avatar` `none` writes no file for that member. The JSON does not embed the PNG bytes and does not add an asset collection.

## Unresolved format requirements

- Complete vocabularies for account and System status, `fieldType`, and front-history status.
- The inheritance-resolution algorithm and explicit override behavior.
- External access enforcement. This format stores policies; it does not grant access.
- Which fields are required, optional, or nullable beyond the established relationship-target rule.
- Whether empty account-level `members`, `anchors`, or `tree` collections may be omitted.
- The element shape of non-empty `provenance.lossyMappings`.
- Format-version semantics beyond `0.1-draft`.
- General lifecycle semantics of export audit timestamps.
- The pending model-alignment items above.

Database audit, link, placement, and access-membership records are not serialized as separate collections in this format.