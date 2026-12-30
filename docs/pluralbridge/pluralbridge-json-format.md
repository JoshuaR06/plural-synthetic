# PluralBridge JSON export format

This document is the authoritative specification of the PluralBridge JSON export format implemented in this repository.

The completed Stage 6a implementation and the twelve canonical JSON models are the reference for the contract:

- `system_models.py` and `gen-pluralbridge.py`
- `fixtures/pluralbridge-system-models/example-001-simple-single-system.json` through `example-012-non-system-anchors.json`

`sample-output/pluralbridge-system-models/` holds generated copies of those twelve models. `sample-output/pluralbridge-system-models/example-shape.json` is an illustrative fragment. It is not a thirteenth canonical example and is not generated.

This repository generates synthetic canonical documents and a proof-of-concept PluralBridge feed mapping. It does not implement live PluralBridge application export or import. Database, API, and GUI behavior in PluralBridge itself is outside this contract.

Format version identifiers in the current documents are:

| Identifier | Current value |
| --- | --- |
| `pluralBridgeExport.exportKind` | `self-contained-pluralbridge-example` |
| `pluralBridgeExport.exportVersion` | `0.1-draft` |

Those identifiers are not changed by this specification.

## 1. Format identification and versioning

A document in this format is one UTF-8 JSON object. Canonical generation writes insertion-order JSON with two-space indentation, `ensure_ascii=False`, and a trailing newline.

`exportKind` identifies the document as a self-contained PluralBridge example. `exportVersion` identifies the current draft of this format. The twelve canonical examples all use `self-contained-pluralbridge-example` and `0.1-draft`.

`0.1-draft` means the format is implemented and checked in this repository, and that some vocabularies and lifecycle rules remain incomplete. A later version identifier requires approval. This specification does not introduce a new version.

Canonical `validate_export` requires `exportKind` to equal `self-contained-pluralbridge-example` and requires `modelingNote` to start with `Synthetic`. Those checks apply to the twelve synthetic examples.

## 2. Scope

The format describes one account:

- shared Members
- shared System, Group, and Place anchors
- a containment tree, called a Plural Map in the canonical examples
- optional notes, owned custom fields, relationship rows, and fronting history
- independent visibility and permission policy collections

The format stores structure and policy values. It does not grant access, resolve inheritance, or serialize PluralBridge database audit, link, placement, or access-membership records.

`privacyBuckets`, `visibilityScopes`, and access `memberships` are not collections in this format.

## 3. Top-level document structure

**Path:** `$`

```json
{
  "account": {},
  "audit": {},
  "pluralBridgeExport": {},
  "provenance": {}
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `account` | object | Yes | The single account payload. |
| `audit` | object | Yes | Export-document timestamps. |
| `pluralBridgeExport` | object | Yes | Header identifying the synthetic example and format. |
| `provenance` | object | Yes | Information about how the document was produced. |

No other top-level properties are part of the format. Canonical validation rejects missing or extra top-level keys.

### 3.1 Export header

**Path:** `$.pluralBridgeExport`

From [`example-001-simple-single-system.json`](../../fixtures/pluralbridge-system-models/example-001-simple-single-system.json):

```json
{
  "exampleId": "example-001",
  "exampleName": "Simple Single-System Model",
  "exportKind": "self-contained-pluralbridge-example",
  "exportVersion": "0.1-draft",
  "modelingNote": "Synthetic PluralBridge example with one account and one System. Groups nest under The Harbor in the tree so they can be placed anywhere within that System."
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `exampleId` | string | Yes | Example identifier. Canonical filenames use this prefix. |
| `exampleName` | string | Yes | Human-readable example name. |
| `exportKind` | string | Yes | `self-contained-pluralbridge-example`. |
| `exportVersion` | string | Yes | `0.1-draft`. |
| `modelingNote` | string | Yes | What the synthetic example demonstrates. Canonical validation requires a leading `Synthetic`. |

Example 006 uses `exampleName` `Nested Structure Model`. Its filename remains `example-006-subsystem.json`.

### 3.2 Audit

**Path:** `$.audit`

```json
{
  "createdAt": "2026-01-01T00:00:00Z",
  "updatedAt": "2026-01-01T00:00:00Z"
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `createdAt` | string | Yes | Export-level creation timestamp. Canonical examples use `2026-01-01T00:00:00Z`. |
| `updatedAt` | string | Yes | Export-level update timestamp. Canonical examples currently equal `createdAt`. |

These timestamps belong to the export document. They are not PluralBridge database audit rows. General lifecycle rules for later updates are not specified.

### 3.3 Provenance

**Path:** `$.provenance`

Examples 001–011:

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

| Property | JSON type | Presence | Meaning |
| --- | --- | --- | --- |
| `lossyMappings` | array | Present in all twelve examples as `[]` | Mappings that lose source meaning or data. The element shape of a non-empty array is unspecified. |
| `source` | string | Present in all twelve examples | Observed value: `synthetic`. |
| `sourceGenerator` | string | Present in all twelve examples | `plural-synthetic` in 001–011; `example-012-document-transcription` in 012. |
| `sourceIdsPreserved` | boolean | Present in all twelve examples | `true` in 001–011; `false` in 012. |
| `sourceDocument` | string | Example 012 only | Historical source-document filename. |
| `sourceExample` | number | Example 012 only | Example number in that source document. |

## 4. Required and optional account properties

**Path:** `$.account`

Canonical generation emits account properties in this order when the corresponding collection is present:

1. `config`
2. `accountId`
3. `displayName`
4. `email`
5. `status`
6. `username`
7. `members`
8. `notes`
9. `customFields`
10. `anchors`
11. `tree`
12. `relationships`
13. `visibilityPolicies`
14. `permissionPolicies`
15. `frontHistory`

Empty optional collections are omitted. `members`, `anchors`, `tree`, `visibilityPolicies`, and `permissionPolicies` are always emitted.

The following excerpt identifies locations. Empty arrays in this excerpt are not the generated form.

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
  "visibilityPolicies": [],
  "permissionPolicies": [],
  "frontHistory": []
}
```

| Property | JSON type | Canonical presence | Meaning |
| --- | --- | --- | --- |
| `config` | object | Present in all twelve examples; first account property | Account avatar defaults. |
| `accountId` | string | Required | Account identifier. Canonical pattern: `account-NNN`. |
| `displayName` | string | Required | Account display name. |
| `email` | string | Required | Account email address. |
| `status` | string | Required | Account lifecycle label. Observed value: `Active`. The complete vocabulary is unspecified. |
| `username` | string | Required on the twelve canonical examples | Account username. |
| `members` | array | Required | Shared Member records. Non-empty in all twelve examples. |
| `notes` | array | Optional; omit when empty | Account notes. Present in 001–011; omitted in 012. |
| `customFields` | array | Optional; omit when empty | Owned type 5 and type 6 fields. Present in 001–009 and 012; omitted in 010–011. |
| `anchors` | array | Required | Shared System, Group, and Place records. Non-empty in all twelve examples. |
| `tree` | array | Required | Root placements of the Plural Map. Non-empty in all twelve examples. |
| `relationships` | array | Optional; omit when empty | Type 1 Myself and type 2 Other rows. Present in 004, 005, 007, 008, and 009. |
| `visibilityPolicies` | array | Required and non-empty | Visibility policy records. |
| `permissionPolicies` | array | Required and non-empty | Permission policy records. |
| `frontHistory` | array | Optional; omit when empty | Fronting events. Present in 001–011; omitted in 012. |

Canonical validation requires `accountId`, `displayName`, `email`, `status`, `username`, `members`, `anchors`, `tree`, `visibilityPolicies`, and `permissionPolicies`. It requires the three structural arrays to be arrays, and the two policy collections to be non-empty arrays. If an optional collection is present, it must be a non-empty array.

Whether empty `members`, `anchors`, or `tree` collections may be omitted is unspecified. The twelve examples do not omit them.

Accounts have no individual policies. Canonical documents omit account-level policy properties.

### 4.1 Account avatar configuration

**Path:** `$.account.config`

Canonical examples:

```json
{
  "avatar-width": 64,
  "avatar-height": 64,
  "avatar": "solid"
}
```

| Property | JSON type | Meaning |
| --- | --- | --- |
| `avatar-width` | integer | Avatar width in pixels. Canonical value: `64`. |
| `avatar-height` | integer | Avatar height in pixels. Canonical value: `64`. |
| `avatar` | string | Canonical value: `solid`. |

Canonical generation writes this object and does not generate avatar images. The twelve examples do not include `config.color`.

## 5. Accounts, Systems, Groups, Places, and Members

### 5.1 Account identity

The account is the document root for identity and ownership. `accountId` is not referenced by other records in the current JSON. Every other identifier is scoped to that account.

### 5.2 Anchors

**Path:** `$.account.anchors[]`

An anchor is a shared System, Group, or Place. Tree nodes refer to anchors by `anchorId`. Anchor names are unique across the account, including across different anchor types.

System, from example 001:

```json
{
  "anchorId": "system-001",
  "objectType": "system",
  "color": "#8367ea",
  "description": "A simple single-system example with one shared System context.",
  "name": "The Harbor"
}
```

Group, from example 001:

```json
{
  "anchorId": "group-001",
  "objectType": "group",
  "color": "#cccccc",
  "description": "Synthetic group for members A and C.",
  "name": "Musicians"
}
```

Place, from example 012:

```json
{
  "anchorId": "place-001",
  "objectType": "place",
  "name": "Central Hub"
}
```

Archived System, from example 008:

```json
{
  "anchorId": "system-002",
  "objectType": "system",
  "archivedAt": "2026-01-01T00:00:00Z",
  "archivedReason": "Superseded by Current System during migration.",
  "color": "#808080",
  "description": "Archived System retained for historical organization, old notes, migration meaning, and past fronting records.",
  "isArchived": true,
  "name": "Old Map",
  "status": "archived"
}
```

| Property | JSON type | Presence | Meaning |
| --- | --- | --- | --- |
| `anchorId` | string | Required | Anchor identity, unique in `account.anchors`. |
| `objectType` | string | Required | `system`, `group`, or `place`. |
| `name` | string | Required | User-visible anchor name. |
| `color` | string | Present in 001–011; omitted in 012 | Observed form: hexadecimal color. |
| `description` | string | Present in 001–011; omitted in 012 | Anchor description. |
| `isArchived` | boolean | Example 008 Systems and Groups | Archive flag for this anchor. Independent of other records. |
| `status` | string | Example 008 Systems | Observed values: `active`, `archived`. |
| `archivedAt` | string | Example 008 Old Map | UTC timestamp ending in `Z`. |
| `archivedReason` | string | Example 008 Old Map | Reason for archiving. |
| `tags` | array of string | Example 008 Old Map Group | Observed value: `historical-organization`. Empty arrays are omitted. |

Canonical generation emits `anchorId`, then `objectType`, then remaining properties in sorted key order. `noteIds` and `tags` follow when present.

Anchors do not carry `fieldIds`, `permissionIds`, `visibilityIds`, or embedded policy properties. Type 6 custom fields name their owner on the field record.

A System is not required. Example 012 contains only Groups and Places.

Canonical validation rejects `noteIds` on anchors. The twelve examples do not set that property.

### 5.3 Members

**Path:** `$.account.members[]`

One shared record per Member. Member-wide payload applies wherever that Member appears in the tree.

From example 001:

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

From example 012:

```json
{
  "memberId": "member-001",
  "displayName": "Popeye",
  "isArchived": false,
  "noteIds": [],
  "fronting": false
}
```

Archived Member, from example 008:

```json
{
  "memberId": "member-003",
  "archivedReason": "Historical member record retained from archived structure.",
  "color": "#999999",
  "description": "Synthetic historical member record from Old Map.",
  "displayName": "Archive A",
  "isArchived": true,
  "pronouns": "she/her",
  "noteIds": ["note-002"],
  "fronting": false
}
```

| Property | JSON type | Presence | Meaning |
| --- | --- | --- | --- |
| `memberId` | string | Required | Member identity, unique in `account.members`. |
| `displayName` | string | Present on every canonical Member | Member display name. |
| `fronting` | boolean | Required | Current fronting state across every occurrence of this Member. |
| `isArchived` | boolean | Present on every canonical Member | Member archival. This is not a type 1 relationship row. |
| `noteIds` | array of string | Present on every canonical Member | Notes associated with this Member. Empty when none. |
| `color` | string | Present in 001–011; omitted in 012 | Observed form: `#rrggbb`. |
| `description` | string | Present in 001–011; omitted in 012 | Member description. |
| `pronouns` | string | Present in 001–011; omitted in 012 | Member pronouns. |
| `archivedReason` | string | Example 008 Members 003 and 004 | Explanation of the archived state. |

Canonical generation emits `memberId` first, then remaining payload keys in sorted order, then `noteIds`, then `fronting`.

Members do not carry `fieldIds` or policy properties. Type 5 custom fields name their owner on the field record. Member policies belong to individual tree placements.

## 6. Object identity, references, and ownership

Identifiers and references are scoped to the single account.

| Identifier | Defined on | Referenced from |
| --- | --- | --- |
| `accountId` | `account.accountId` | Not referenced by other records in this JSON. |
| `memberId` | `account.members[].memberId` | Tree Member occurrences, member-placement policy records, `account.frontHistory[].memberIds`, type 5 `objectId`, and relationship endpoints whose object type is `member`. |
| `noteId` | `account.notes[].noteId` | Member `noteIds`. |
| `fieldId` | `account.customFields[].fieldId` | Owned type 5 and type 6 field identity. Relationship rows do not use `fieldId`. |
| `anchorId` | `account.anchors[].anchorId` | Tree nodes, member-placement policy records, type 6 `objectId`, and relationship endpoints whose object type is `system`, `group`, or `place`. |
| `relationshipId` | `account.relationships[].relationshipId` | Other-relationship policy records. |
| `frontHistoryId` | `account.frontHistory[].frontHistoryId` | Not referenced by other records. |

Ownership rules:

- A note is owned by exactly one Member through that Member’s `noteIds`. Anchors do not own notes in the canonical contract.
- A type 5 custom field is owned by one Member. A type 6 custom field is owned by one System, Group, or Place. Ownership is the pair `(objectType, objectId)` on the field record.
- Placement and membership do not determine custom-field ownership.
- An anchor policy belongs to that anchor.
- A Member policy belongs to one placement, identified uniquely by `(anchorId, memberId)`.
- A Myself policy belongs to one source object and is shared by every type 1 row on that source.
- An Other policy belongs to one type 2 relationship row.

Dangling references, duplicate identifiers, and duplicate Member placements are invalid.

## 7. Plural Maps, containment, and repeated Member placements

**Path:** `$.account.tree[]`, recursively through `children[]`

The tree is the Plural Map. Nesting expresses containment. Array order in `tree`, `children`, and occurrence `members` expresses display order. Relationship rows do not add, remove, reorder, or reparent anchors.

From example 001:

```json
{
  "anchorId": "system-001",
  "members": [
    {
      "memberId": "member-001"
    },
    {
      "memberId": "member-002"
    },
    {
      "memberId": "member-003"
    }
  ],
  "children": [
    {
      "anchorId": "group-001",
      "members": [
        {
          "memberId": "member-001"
        },
        {
          "memberId": "member-003"
        }
      ],
      "children": []
    }
  ]
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `anchorId` | string | Yes | Reference to a shared anchor in this account. |
| `members` | array | Yes | Member occurrences directly under this placement, in display order. `[]` when empty. |
| `children` | array | Yes | Child placements with this same record shape. `[]` for leaves. |

Each anchor appears at most once in the current examples. Canonical validation rejects a repeated tree `anchorId`.

Example 003 places The Workshop beneath Main House. It has no child relationship row. Example 010 uses a top-level Group containing Systems. Example 011 uses a top-level Place containing Systems. Example 012 uses a root Place containing Groups and a nested Place.

### 7.1 Member occurrences

**Path:** `$.account.tree[].members[]`, including nested nodes

```json
{
  "memberId": "member-001"
}
```

Example 008 occurrence under Old Map:

```json
{
  "memberId": "member-003",
  "tags": ["historical-system-member"]
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `memberId` | string | Yes | Reference to a shared Member. The same identifier may appear under several anchors. |
| `tags` | array of string | Optional | Observed on example 008 occurrences directly under Old Map. |

The pair `(anchorId, memberId)` uniquely identifies a Member placement. The same Member may appear under different anchors. The same Member must not appear twice under the same anchor.

Occurrences do not duplicate the shared Member’s `fronting`, `noteIds`, custom fields, descriptive payload, or policies. Canonical validation rejects `fronting` on an occurrence.

Example 001 places `member-001` under `system-001`, `group-001`, and `group-003`. Those three placements keep one shared Member record and three independent policy pairs.

## 8. Notes and fronting history

### 8.1 Notes

**Path:** `$.account.notes[]`

From example 001:

```json
{
  "noteId": "note-001",
  "body": "Synthetic note about the single System context.",
  "supportsMarkdown": true,
  "title": "Harbor note"
}
```

From example 008:

```json
{
  "noteId": "note-002",
  "body": "Synthetic archived note preserving the meaning of the old structure after migration.",
  "isArchived": true,
  "supportsMarkdown": true,
  "title": "Old Map migration note",
  "tags": ["historical-note"]
}
```

| Property | JSON type | Presence | Meaning |
| --- | --- | --- | --- |
| `noteId` | string | Required | Note identity, unique in `account.notes`. |
| `title` | string | Present on every canonical note | Note title. |
| `body` | string | Present on every canonical note | Note body. |
| `supportsMarkdown` | boolean | Present on every canonical note | Observed value: `true`. |
| `isArchived` | boolean | Both example 008 notes | Independent of anchor archive state. |
| `tags` | array of string | Example 008 note 002 | Observed value: `historical-note`. |

Canonical generation emits `noteId` first, then remaining properties in sorted key order, then `tags` when present.

Each canonical note is listed on exactly one Member. A second Member listing the same note, a note with no Member owner, or a `noteIds` entry that does not name a note in `account.notes` is invalid.

Canonical note owners:

| Example | Owners |
| --- | --- |
| 001, 010, 011 | `note-001` → `member-001` |
| 002 | `note-001` → `member-003` |
| 003–005, 007, 008 | `note-001` → `member-001`; `note-002` → `member-003` |
| 006 | `note-001` → `member-001`; `note-002` → `member-004` |
| 009 | `note-001` → `member-001`; `note-002` → `member-003`; `note-003` → `member-004` |
| 012 | No notes |

That assignment is example data. Notes are not restricted to the first Member. Notes have no individual policies.

### 8.2 Fronting history

**Path:** `$.account.frontHistory[]`

Current fronting is the Boolean `fronting` on the shared Member. Front-history records are the event log.

From example 001:

```json
{
  "endedAt": null,
  "frontHistoryId": "front-002",
  "isLive": true,
  "memberIds": ["member-001", "member-002"],
  "startedAt": "2026-01-01T13:00:00Z",
  "status": "co-fronting"
}
```

| Property | JSON type | Presence | Meaning |
| --- | --- | --- | --- |
| `frontHistoryId` | string | Required | Event identity, unique in the collection. |
| `memberIds` | array of string | Present and non-empty on every canonical event | Participating Members. |
| `startedAt` | string | Present on every canonical event | Observed form: `YYYY-MM-DDTHH:MM:SSZ`. Never null in the examples. |
| `endedAt` | string or null | Present on every canonical event | End timestamp, or `null` while open. |
| `isLive` | boolean | Present on every canonical event | Live-event flag. Current canonical events combine `true` with `endedAt: null`. |
| `status` | string or null | Present on every canonical event | Observed values: `co-fronting`, `historical`, and `null`. The complete vocabulary is unspecified. |
| `isArchived` | boolean | Both example 008 events | Independent of anchor archive state. |
| `tags` | array of string | Example 008 event 002 | Observed value: `historical-fronting-context`. |

Canonical generation emits front-history properties in sorted key order, then `tags` when present.

In examples 001–011, a Member’s `fronting` is `true` when that Member appears in an event with `endedAt: null` and `isLive: true`. Example 012 sets every Member’s `fronting` to `false` and omits `frontHistory`.

Front-history records have no anchor reference. Fronting visibility is not serialized.

## 9. Custom field type codes

PluralBridge defines seven custom-field type codes:

| Code | Name | Current format role |
| --- | --- | --- |
| 1 | Relationship (Myself) | Global definition. Account rows live in `account.relationships`. |
| 2 | Relationship (Other) | Global definition. Account rows live in `account.relationships`. |
| 3 | Visibility | Global catalog. Definition rows are not serialized. Visibility values live in `visibilityPolicies`. |
| 4 | Permissions | Global catalog. Definition rows are not serialized. Permission values live in `permissionPolicies`. |
| 5 | Member | Owned custom field in `account.customFields`. |
| 6 | Anchor | Owned custom field in `account.customFields`. |
| 7 | Custom | Reserved. No canonical record shape. |

Canonical `customFields` records use only codes 5 and 6. Codes 1 and 2 appear on relationship rows, not as account-owned custom fields. Codes 3 and 4 remain global. Code 7 is reserved and is rejected if used as a custom-field or relationship type in this format.

No global definition identifier is invented for types 1 through 4.

## 10. Owned custom fields

**Path:** `$.account.customFields[]`

Type 6 Anchor field, from example 001:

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

Type 5 Member field, from example 001:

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

Example 001 also stores a null Member-field value:

```json
{
  "fieldId": "custom-field-003",
  "customFieldTypeCode": 5,
  "description": null,
  "fieldName": "Member Role",
  "objectId": "member-001",
  "objectType": "member",
  "rank": 2
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `fieldId` | string | Yes | Field identity, unique in `account.customFields`. |
| `customFieldTypeCode` | integer | Yes | `5` or `6`. |
| `description` | string or null | Yes | Stored value. `null` is valid. |
| `fieldName` | string | Yes | User-visible label. |
| `objectId` | string | Yes | Owning `memberId` or `anchorId`. |
| `objectType` | string | Yes | `member` for type 5. `system`, `group`, or `place` for type 6. |
| `rank` | integer or null | Yes | Display rank. `null` is valid. |

Canonical generation emits those keys in the order shown. Validation ignores key order and rejects any other property.

Ownership:

- Type 5 requires `objectType` `member`, and `objectId` must match a Member.
- Type 6 requires `objectType` `system`, `group`, or `place`, and `objectId` must match an anchor of that same type.
- The owner type is never inferred from the identifier.
- A Member that appears under several anchors still owns one record per field.

Stored-name rules: `fieldName` is a string, already trimmed of surrounding spaces, non-blank, at most 510 UTF-16 units, and free of tabs and of CR, LF, U+0085, U+2028, and U+2029. Duplicate names are valid, including on the same owner.

Value rules: `description` may be `null`, `""`, or a string that contains tabs. The same prohibited line breaks are invalid. Values are not trimmed.

Rank rules: `null` is valid. A non-null rank is an integer from 1 to 2147483647. Duplicate ranks and gaps are valid. Canonical generation assigns each owner’s fields ranks `1..n` in spec order, scoped to `(objectType, objectId)`.

Type 5 and type 6 records omit `fieldType`, `supportsMarkdown`, `visibility`, `permissions`, and policy properties.

Canonical owned-field inventory:

| Example | Fields |
| --- | --- |
| 001 | Type 6 `custom-field-001` on `system-001`. Type 5 `custom-field-002`, `custom-field-003`, and `custom-field-004` on `member-001`. |
| 002 | Type 6 fields on `system-001` and `system-002`. |
| 003, 004, 006, 007, 008, 009 | One type 6 field on `system-001`. |
| 005 | Type 6 fields on `system-001` and `system-002`. |
| 010, 011 | `customFields` omitted. |
| 012 | Type 5 on `member-001`; type 6 on `group-001`; type 6 on `place-001`. |

The twelve examples contain 4 type 5 records and 13 type 6 records.

Type 6 uses the same export record as type 5, with an Anchor owner. This format defines that record. It does not claim that PluralBridge Anchor-field SQL, API, or GUI already exist.

## 11. Myself and Other relationships

**Path:** `$.account.relationships[]`

A relationship row references a global type 1 or type 2 definition by `customFieldTypeCode` and `relationshipTypeCode`. The definition is not an account-owned custom field.

Type 1 Myself definitions:

| `relationshipTypeCode` | Name |
| --- | --- |
| `evolving` | Evolving |
| `unknown` | Unknown |
| `archived` | Archived |

Type 2 Other definitions:

| `relationshipTypeCode` | Name |
| --- | --- |
| `friend` | Friend |
| `sibling` | Sibling |
| `associated` | Associated |
| `related` | Related |

Type 2 row, from example 004:

```json
{
  "relationshipId": "relationship-003",
  "customFieldTypeCode": 2,
  "relationshipTypeCode": "sibling",
  "sourceObjectType": "system",
  "sourceObjectId": "system-001",
  "targetObjectType": "system",
  "targetObjectId": "system-002"
}
```

Type 1 row, from example 007:

```json
{
  "relationshipId": "relationship-003",
  "customFieldTypeCode": 1,
  "relationshipTypeCode": "evolving",
  "sourceObjectType": "system",
  "sourceObjectId": "system-002",
  "targetObjectType": null,
  "targetObjectId": null
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `relationshipId` | string | Yes | Non-empty identity, unique in the collection. |
| `customFieldTypeCode` | integer | Yes | `1` for Myself, `2` for Other. |
| `relationshipTypeCode` | string | Yes | Lowercase trimmed definition code for that type. |
| `sourceObjectType` | string | Yes | `member`, `system`, `group`, or `place`. |
| `sourceObjectId` | string | Yes | Source `memberId` or `anchorId`. |
| `targetObjectType` | string or null | Yes | Type 2 target type, or JSON `null` on a type 1 row. |
| `targetObjectId` | string or null | Yes | Type 2 target id, or JSON `null` on a type 1 row. |

Canonical generation emits those keys in the order shown. Validation ignores key order and rejects any other property, including embedded policy properties and the obsolete keys `sourceAnchorId`, relationship `fieldId`, `targetAnchorId`, `relationshipType`, `relationshipStatus`, `parentAnchorId`, and `anchorId`.

Rules:

- One row identifies one definition and one source. Type 2 rows also name a target.
- A type 1 target is literal JSON `null` for both target properties.
- A type 2 target names an existing endpoint. Target values are never `0`, `""`, or `"null"`.
- Reverse direction requires a separate row.
- Multiple Myself flags on one source use separate rows. The same flag may appear only once on that source.
- A type 2 directed pair `(sourceObjectType, sourceObjectId, targetObjectType, targetObjectId)` may appear only once.
- Members relate to Members. Anchors relate to anchors. Friend is available only between Members.
- A type 2 row cannot relate an object to itself.
- Member archival uses `isArchived`. A type 1 `archived` row is valid only for an anchor source.
- Relationship rows do not express tree containment. No `root` or `child` relationship rows are emitted.
- Empty `relationships` collections are omitted.

Display combines labels that share a source and target. A type 2 target appends `->Target` once, using the target object’s name. Type 1 rows have no arrow. The form `sibling, evolving->B` is illustrative; no canonical example contains that combination. Example 007 combines as `evolving, unknown`.

Canonical relationship results:

| Example | Rows |
| --- | --- |
| 004 | Day Team `sibling->Night Team`; Night Team `sibling->Day Team`. |
| 005 | The Harbor `related->The Archive`; The Archive `related->The Harbor`. |
| 007 | North Wing `evolving` and `unknown`, both null-target. |
| 008 | Old Map `archived`, null-target. Member archival stays on `isArchived`. |
| 009 | A `related->B`; B `sibling->C`; C `associated->A`. |

Examples 001, 002, 003, 006, and 010–012 omit `relationships`. The twelve examples contain ten relationship rows. All canonical relationship endpoints are Systems. The format also allows Member, Group, and Place endpoints under the rules above.

Relationship policies live in the policy collections. Canonical examples use inherit values.

## 12. Visibility and permission collections

**Paths:**

- `$.account.visibilityPolicies[]`
- `$.account.permissionPolicies[]`

Visibility and permission values live in two independent account-level collections. Each applicable owner has one record in each collection. The collections use the same owners and the same order. A visibility record does not carry permission properties. A permission record does not carry visibility properties.

Applicable owners:

| `policyScope` | Owner reference | Cardinality |
| --- | --- | --- |
| `anchor` | `anchorId` | One pair per anchor. |
| `memberPlacement` | `anchorId` and `memberId` | One pair per tree placement. |
| `myselfRelationship` | `sourceObjectType` and `sourceObjectId` | One pair per source object that has at least one type 1 row. |
| `otherRelationship` | `relationshipId` | One pair per type 2 row. |

Collection order is anchors in `account.anchors` order, then Member placements in depth-first tree order, then relationship policy owners in relationship order, with each Myself source emitted only on its first occurrence.

Accounts, notes, shared Members, and type 5 or type 6 fields have no policy records. Anchors, Member occurrences, and relationship rows do not embed `visibilityMode`, `visibilityTypeId`, `permissionMode`, `permissionCode`, or the legacy properties `visibility`, `permissions`, `mode`, and `value`.

### 12.1 Visibility records

Anchor visibility, from example 001:

```json
{
  "policyScope": "anchor",
  "anchorId": "system-001",
  "visibilityMode": "inherit",
  "visibilityTypeId": null
}
```

Member-placement visibility, from example 001:

```json
{
  "policyScope": "memberPlacement",
  "anchorId": "system-001",
  "memberId": "member-001",
  "visibilityMode": "inherit",
  "visibilityTypeId": null
}
```

Myself visibility, from example 007:

```json
{
  "policyScope": "myselfRelationship",
  "sourceObjectType": "system",
  "sourceObjectId": "system-002",
  "visibilityMode": "inherit",
  "visibilityTypeId": null
}
```

Other visibility, from example 004:

```json
{
  "policyScope": "otherRelationship",
  "relationshipId": "relationship-003",
  "visibilityMode": "inherit",
  "visibilityTypeId": null
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `policyScope` | string | Yes | One of the four ownership scopes. |
| Owner properties | string | Yes | The owner keys for that scope. Each value is a non-empty string. |
| `visibilityMode` | string | Yes | `unset`, `inherit`, or `explicit`. |
| `visibilityTypeId` | integer or null | Yes | Catalog ID when the mode is `explicit`. JSON `null` when the mode is `unset` or `inherit`. |

### 12.2 Permission records

Anchor permission, from example 001:

```json
{
  "policyScope": "anchor",
  "anchorId": "system-001",
  "permissionMode": "inherit",
  "permissionCode": null
}
```

Myself permission, from example 007:

```json
{
  "policyScope": "myselfRelationship",
  "sourceObjectType": "system",
  "sourceObjectId": "system-002",
  "permissionMode": "inherit",
  "permissionCode": null
}
```

| Property | JSON type | Required | Meaning |
| --- | --- | --- | --- |
| `policyScope` | string | Yes | One of the four ownership scopes. |
| Owner properties | string | Yes | The owner keys for that scope. Each value is a non-empty string. |
| `permissionMode` | string | Yes | `unset`, `inherit`, or `explicit`. |
| `permissionCode` | string or null | Yes | Permission code when the mode is `explicit`. JSON `null` when the mode is `unset` or `inherit`. |

### 12.3 Modes and nullability

| Mode | Visibility value | Permission value |
| --- | --- | --- |
| `unset` | `visibilityTypeId` must be `null` | `permissionCode` must be `null` |
| `inherit` | `visibilityTypeId` must be `null` | `permissionCode` must be `null` |
| `explicit` | `visibilityTypeId` must be an allowed catalog ID | `permissionCode` must be an allowed permission code |

The twelve canonical examples use `inherit` with null values for every policy record. The format also accepts `unset` and `explicit`. Canonical examples do not specify the inheritance-resolution algorithm.

Visibility is single-selection. A visibility record stores one mode and at most one catalog ID.

Duplicate policy owners, missing owner records, and references to missing owners are invalid. A Myself policy without a type 1 row on that source is invalid. An Other policy whose `relationshipId` is not a type 2 row is invalid.

## 13. Visibility and permission catalogs

Visibility catalog:

| ID | Code | Name | Explicit use |
| --- | --- | --- | --- |
| 1 | `ONLY_YOU` | Only you | Allowed |
| 2 | `TRUSTED_FRIENDS` | Trusted friends | Allowed |
| 3 | `ALL_FRIENDS` | All friends | Allowed |
| 4 | `SELECTED_PEOPLE` | Selected people | Reserved; not a valid explicit value |
| 5 | `THERAPISTS` | Therapists | Allowed |
| 6 | `PHYSICIANS` | Physicians | Allowed |
| 7 | `FAMILY_MEMBERS` | Family members | Allowed |
| 8 | `PARTNERS` | Partners | Allowed |
| 9 | `CAREGIVERS` | Caregivers | Allowed |

Explicit visibility accepts IDs `1`, `2`, `3`, `5`, `6`, `7`, `8`, and `9`. ID `4` is installed in the catalog and reserved. Multiple-audience selection is not part of this format.

Permission codes for explicit permission:

| Code |
| --- |
| `viewer` |
| `editor` |
| `manager` |
| `owner` |

Older tokens such as `read` and `write` are not permission codes in this format.

Type 3 and type 4 catalog definitions remain global. This format does not serialize those definition rows.

## 14. Data types, nullability, and validation

JSON types used by the format are object, array, string, integer, boolean, and null.

Nullability established by the current contract:

| Location | Null rule |
| --- | --- |
| Type 1 `targetObjectType` and `targetObjectId` | Both JSON `null`. |
| Type 2 target properties | Non-null endpoint values. |
| Type 5 and type 6 `description` | `null` or string. |
| Type 5 and type 6 `rank` | `null` or integer from 1 to 2147483647. |
| Front-history `endedAt` | Timestamp string or `null`. |
| Front-history `status` | String or `null` in the canonical examples. |
| `unset` or `inherit` visibility | `visibilityTypeId` is `null`. |
| `unset` or `inherit` permission | `permissionCode` is `null`. |
| Explicit visibility | `visibilityTypeId` is a non-null allowed ID. |
| Explicit permission | `permissionCode` is a non-null allowed code. |

Canonical validation, in order:

1. Synthetic header checks for `exportKind` and `modelingNote`.
2. Envelope, required account properties, omitted empty optional collections, and forbidden legacy collections.
3. Absence of access `memberships`.
4. Unique identifiers, in-account references, unique anchor names, unique Member placements, and forbidden embedded policy properties on owners.
5. Custom-field ownership.
6. Type 5 and type 6 stored-record rules.
7. Canonical relationship shape and endpoint rules.
8. Policy collection ownership, uniqueness, order, modes, and catalogs.
9. Canonical note ownership.
10. Per-example topology for the twelve canonical `exampleId` values.

Validation rejects:

- missing required properties and unexpected top-level properties
- `privacyBuckets`, `visibilityScopes`, and `memberships`
- `fieldIds` on Members, anchors, tree nodes, or occurrences
- embedded policy properties on the account, anchors, Members, notes, custom fields, occurrences, or relationship rows
- duplicate Member placements
- duplicate or missing policy owners
- type 7 as a custom-field or relationship type
- reserved visibility ID `4` as an explicit value

Serialized key order is a generation convention. Relationship and owned-field validation ignore key order. Policy validation requires the owner order described above.

## 15. Canonical JSON examples

The twelve authoritative examples are:

| Example | File | What it establishes |
| --- | --- | --- |
| 001 | [`example-001-simple-single-system.json`](../../fixtures/pluralbridge-system-models/example-001-simple-single-system.json) | One root System with nested Groups. `member-001` appears under three anchors. Three type 5 fields stay on that Member. |
| 002 | [`example-002-multiple-top-level-systems.json`](../../fixtures/pluralbridge-system-models/example-002-multiple-top-level-systems.json) | Two independent root Systems and no relationship rows. |
| 003 | [`example-003-parent-child-system.json`](../../fixtures/pluralbridge-system-models/example-003-parent-child-system.json) | The Workshop nested under Main House. Containment is the tree. |
| 004 | [`example-004-sibling-systems.json`](../../fixtures/pluralbridge-system-models/example-004-sibling-systems.json) | Reciprocal type 2 `sibling` rows and Other policy records. |
| 005 | [`example-005-related-systems.json`](../../fixtures/pluralbridge-system-models/example-005-related-systems.json) | Reciprocal type 2 `related` rows. |
| 006 | [`example-006-subsystem.json`](../../fixtures/pluralbridge-system-models/example-006-subsystem.json) | A Place inside a System. `exampleName` is `Nested Structure Model`. |
| 007 | [`example-007-evolving-uncertain-relationship.json`](../../fixtures/pluralbridge-system-models/example-007-evolving-uncertain-relationship.json) | Two type 1 rows on North Wing sharing one Myself policy pair. |
| 008 | [`example-008-archived-system.json`](../../fixtures/pluralbridge-system-models/example-008-archived-system.json) | Archived System lifecycle, independent archive flags, historical tags, and one type 1 `archived` row. |
| 009 | [`example-009-non-tree-graph.json`](../../fixtures/pluralbridge-system-models/example-009-non-tree-graph.json) | Three directed type 2 rows across Systems that are also tree roots. |
| 010 | [`example-010-top-level-group-containing-systems.json`](../../fixtures/pluralbridge-system-models/example-010-top-level-group-containing-systems.json) | Account-level Group containing Systems. `customFields` omitted. |
| 011 | [`example-011-top-level-place-containing-systems.json`](../../fixtures/pluralbridge-system-models/example-011-top-level-place-containing-systems.json) | Account-level Place containing Systems and a nested Place. `customFields` omitted. |
| 012 | [`example-012-non-system-anchors.json`](../../fixtures/pluralbridge-system-models/example-012-non-system-anchors.json) | Place and Group anchors with zero Systems. Notes and front history omitted. Explicit `fronting: false`. |

Generated copies of these files are checked for object and text equality with the fixtures.

## 16. Tags

**Paths:**

- `$.account.anchors[].tags`
- `$.account.notes[].tags`
- `$.account.frontHistory[].tags`
- tree Member occurrence `tags`

Tags are arrays of non-empty descriptive strings. Empty tag arrays are omitted in the canonical examples.

| Observed value | Location |
| --- | --- |
| `historical-organization` | Example 008 Old Map Group |
| `historical-note` | Example 008 note 002 |
| `historical-fronting-context` | Example 008 front-history event 002 |
| `historical-system-member` | Example 008 Member occurrences directly under Old Map |

Tags do not establish containment or replace relationship records.

## 17. Current capabilities and later work

Current format capabilities:

- one account document with shared Members and anchors
- Plural Map containment, including nested Systems, Groups, and Places, and maps with no System
- repeated Member placements with independent placement policies
- Member-owned notes
- type 5 and type 6 owned custom fields
- type 1 Myself and type 2 Other relationship rows
- independent visibility and permission collections for the four ownership scopes
- inherit, unset, and explicit policy modes
- single-selection visibility from the catalog, excluding reserved ID `4`

Reserved or unimplemented in this format:

- custom-field type 7
- visibility catalog ID `4` (`SELECTED_PEOPLE`) as an explicit value
- multiple-audience visibility selection
- serialization of type 3 and type 4 definition rows
- account, note, shared-Member, and owned-field policies
- `privacyBuckets`, `visibilityScopes`, and access `memberships`
- fronting visibility
- live PluralBridge application export or import

This repository can generate the twelve canonical documents and can map a synthetic PluralBridge feed into the same account shape as a proof of concept. That feed path is not live PluralBridge import. Feed mapping may omit `username`, may record `noteIds` on the anchor that cited a note, and may write anchor or Member `config`. Those feed-only details are not required by the twelve canonical examples. Canonical validation rejects anchor `noteIds` and requires `username`.

Account `Permission` and `Visibility` settings have no account-level policy in this format.

## 18. Current limitations

The following remain unspecified or incomplete:

- complete vocabularies for account status, System `status`, and front-history `status`
- the inheritance-resolution algorithm and explicit override behavior
- external access enforcement
- whether empty `members`, `anchors`, or `tree` collections may be omitted
- the element shape of non-empty `provenance.lossyMappings`
- format-version semantics beyond `0.1-draft`
- general lifecycle semantics of export audit timestamps
- role names and operation-permission vocabularies
- fronting visibility
- live PluralBridge export and import

Storing a policy does not grant access. Placement, structural membership, and descriptive relationships do not themselves grant access, authority, or visibility.
