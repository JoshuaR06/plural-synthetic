# Simply Plural source inventory and synthetic-output reference

Analysis date: 26 November 2026. Evidence: the four files supplied with this request. This is a specimen-based reference, not a claim that every historical SP feature or field is known.

## 1. Source identity and provenance

| Source | Observed contents | Role in this analysis |
| --- | --- | --- |
| Broad direct export | One JSON object with 43 collection arrays. | Broadest direct-export specimen. It was supplied from outside this repository. Its contents include personal records and operational/authentication data. Repository location does not make it synthetic. |
| `simplyplural-official.json` | One JSON object with 8 collection arrays; 5 fictional members and 6 groups. | Existing synthetic subset. Its filename alone does not establish complete SP coverage. |
| API capture | Wrapped collection responses, per-member note files, image files, and a capture manifest. A Windows image cache (`Thumbs.db`) in the capture is not an SP account database. | API-capture evidence; retains shapes absent from the smaller synthetic subset. |
| Breakout archive | Root JSON files, including a conversion manifest and duplicated user/me profiles. | Supplied as the original unmodified export archive. Its packaged contents are a breakout representation: manifest source_format is official_simply_plural_export_probe, and input_file_name names another source JSON. Preserve that provenance while recording this observable distinction. |

The files are not interchangeable snapshots. Member, group, bucket, note, and front-history populations differ between the broad direct export and the breakout archives. These differences must not be silently reconciled or described as conversion loss without the upstream conversion history.

The breakout archive's manifest lists notes, but no notes folder or note files are packaged. The API capture contains note records spread over numbered note files; other note files are empty arrays. The capture includes a front-history collection plus a separate start/end query result; the latter is not a second set to concatenate.

## 2. Collection coverage

`absent` means the collection or file is not present. `empty` means an observed empty array. `present` means the collection was non-empty. Non-empty specimens establish fields; empty arrays do not establish record schemas. The Existing synthetic column is the fictional file's own counts.

| Collection | Broad direct export | Existing synthetic | Breakout archive | API capture |
| --- | --- | ---: | --- | --- |
| `securityLogs` | present | — | absent | absent |
| `events` | empty | — | absent | absent |
| `private` | present | — | absent | absent |
| `sharedFront` | present | — | absent | absent |
| `channelCategories` | present | — | present | present |
| `automatedReminders` | empty | — | empty | empty |
| `repeatedRemidners` | empty | — | absent | absent |
| `avatarExports` | present | — | absent | absent |
| `boardMessages` | present | — | absent | absent |
| `customFields` | present | 2 | present | present |
| `repeatedReminders` | empty | — | empty | empty |
| `undeliveredMessages` | empty | — | absent | absent |
| `serverData` | present | — | absent | absent |
| `cancelFeedback` | empty | — | absent | absent |
| `pendingFriendRequests` | empty | — | absent | absent |
| `polls` | empty | — | empty | empty |
| `fronters` | empty | — | absent | absent |
| `subscribers` | empty | — | absent | absent |
| `dataExports` | present | — | absent | absent |
| `users` | present | 1 | present | present |
| `tokens` | present | — | absent | absent |
| `channels` | present | — | present | present |
| `queuedEvents` | empty | — | absent | absent |
| `test` | empty | — | absent | absent |
| `reports` | present | — | absent | absent |
| `notes` | present | 2 | absent | present |
| `members` | present | 5 | present | present |
| `messages` | empty | — | absent | absent |
| `privateFront` | present | — | absent | absent |
| `comments` | empty | — | absent | absent |
| `notifications` | empty | — | absent | absent |
| `chatMessages` | present | — | absent | absent |
| `groups` | present | 6 | empty | empty |
| `privacyBuckets` | present | 2 | present | present |
| `potato` | empty | — | absent | absent |
| `views` | empty | — | absent | absent |
| `friends` | present | — | present | present |
| `verifiedKeys` | empty | — | absent | absent |
| `frontHistory` | present | 6 | present | present |
| `invalidJwtTokens` | empty | — | absent | absent |
| `usage` | present | — | absent | absent |
| `frontStatuses` | present | 1 | absent | empty |
| `socketNotifications` | empty | — | absent | absent |

The broad specimen contains both `repeatedRemidners` and `repeatedReminders`. Preserve their distinct observed spellings in the inventory; neither has a non-empty record from which to infer a schema.

## 3. Serialization shapes

### Direct export

One root object contains collection arrays. Records have `_id` directly:

```json
{"members":[{"_id":"synthetic-member-0001","uid":"synthetic-system-0001","name":"Nova"}]}
```

No PB `account` envelope or `pluralBridgeExport` header belongs inside this target format.

### API capture

Most collection responses use `{exists,id,content}` records. `me` and `user` are single wrapped objects. Some numbered note files instead contain a direct note object or an array. Inspect each response shape; do not apply one wrapper rule blindly.

```json
{"exists":true,"id":"synthetic-member-0001","content":{"name":"Nova","uid":"synthetic-system-0001"}}
```

To normalize a successful wrapped record, use `id` as `_id` and keep `content`. A false `exists` flag is not a member payload.

### Breakout archive

Collection files hold direct arrays. `me.json` and `user.json` hold a direct profile object and are equivalent views of one profile, not two accounts. `manifest.json` records conversion provenance; it is not an SP data collection.


## 4. Observed non-empty record types

These tables cover top-level record fields across all four specimens. A listed field was observed on a non-empty collection. A field that is not on every record says so in its meaning, without a count. Additional fields from other specimens are listed with their own evidence. A field name suggests intent in some operational collections; those descriptions are provisional unless a reference rule below confirms the association.

### `securityLogs[]`

Authentication/security history.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `action` | string | Security-log operation description/code. |
| `at` | integer | Security-log integer timestamp. |
| `ip` | string | Security-log IP address; personal operational data. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `private[]`

Private account settings and operational state.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `auditContentChanges` | boolean | Audit-content preference. |
| `auditRetention` | integer | Audit-retention value; units unresolved. |
| `categories` | array | Category reference array in private settings. |
| `defaultPrivacySettings` | object | Per-resource default bucket/audience arrays on the private settings record. |
| `generationsLeft` | integer | Stored remaining-generation count. |
| `hideAudits` | boolean | Audit-display preference. |
| `lastExport` | integer | Export timestamp value. |
| `lastExportAttempt` | integer | Export-attempt timestamp value. |
| `lastGenerationReset` | integer | Generation-counter reset timestamp. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `lastRefresh` | integer | Refresh timestamp value. |
| `latestVersion` | integer | Stored client/version marker. |
| `location` | string | Stored location value; personal operational data. |
| `notificationHistory` | array | Nested notification-history records. |
| `notificationToken` | array | Push-notification token collection; never copied into synthetic output. |
| `termsOfServiceAccepted` | boolean | Observed acceptance flag; both spellings coexist. |
| `termsOfServicesAccepted` | boolean | Observed acceptance flag; distinct spelling retained in the source. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `sharedFront[]`

Shared front-summary cache.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `beforeCustomFrontString` | string | Prior cached custom-front text. |
| `beforeFrontNotificationString` | string | Prior cached front-notification text. |
| `customFrontString` | string | Cached/rendered custom-front text. |
| `customFronters` | array | Current custom-front identifier array on a front summary. |
| `frontNotificationString` | string | Cached front-notification text. |
| `frontString` | string | Cached/rendered front text. |
| `fronters` | array | Current member identifier array on a front summary. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `channelCategories[]`

Chat channel categories.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `channels` | array | Channel identifier array on a category. |
| `desc` | string | Description text. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `name` | string | Display label. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `avatarExports[]`

Avatar-export access/download records.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `downloads` | integer | Download counter. Not present on every record. |
| `exp` | integer | Expiry value on an export-access record; units require verification. |
| `key` | string | Export/download access key; never copied into synthetic output. |
| `lastDownload` | integer | Last-download timestamp value. Not present on every record. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `boardMessages[]`

Member board messages.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `message` | string | Message content; some chat rows also carry an iv and may be encrypted. |
| `read` | boolean | Read state. |
| `supportMarkdown` | boolean | Markdown flag with singular support spelling; null also occurs on migrated field definitions. |
| `title` | string | Title text. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |
| `writtenAt` | integer | Message integer timestamp. |
| `writtenBy` | string | Message author identifier. |
| `writtenFor` | string | Message recipient identifier. |

### `customFields[]`

Custom-field definitions.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `buckets` | array | References to privacy-bucket records. Visibility/audience association, not an edit-permission list. |
| `name` | string | Display label. |
| `oid` | string | Legacy identifier on a migrated custom field; matches a users.fields key in the broad export. |
| `order` | string | Field ordering token; integers and rank strings are both observed. |
| `supportMarkdown` | null | Markdown flag with singular support spelling; null also occurs on migrated field definitions. |
| `type` | integer | Numeric custom-field type code. Complete code meanings are not established by these specimens. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

Additional fields seen only in another supplied specimen:
- `preventTrusted` (boolean): Legacy trusted-audience privacy flag; exact interaction requires the SP behavior contract.
- `private` (boolean): Legacy privacy flag; exact interaction with buckets requires the SP behavior contract.

### `serverData[]`

Server-side per-user state.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `lastReadMessage` | integer | Server message-read position value. Not present on every record. |
| `migrated` | boolean | Migration-state flag on server data. Not present on every record. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `dataExports[]`

Export access/download records.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `downloads` | integer | Download counter. |
| `exp` | integer | Expiry value on an export-access record; units require verification. |
| `key` | string | Export/download access key; never copied into synthetic output. |
| `lastDownload` | integer | Last-download timestamp value. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `users[]`

User/system profile.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `avatarUrl` | string | Avatar URL reference. |
| `color` | string | Display color string; preserve its observed representation. |
| `desc` | string | Description text. |
| `fields` | object | Embedded legacy field-definition map on a user. Keys differ from migrated customFields IDs in the broad export. |
| `frame` | object | Avatar decoration/frame object; often empty. |
| `isAsystem` | boolean | User/system classification flag; preserve this exact spelling. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `supportDescMarkdown` | boolean | Markdown flag for a description. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |
| `username` | string | User/system display or account name. |

### `tokens[]`

Authentication token records.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `permission` | integer | Token permission code; distinct from PB permissions. Its vocabulary is not established here. |
| `token` | string | Authentication token; never copied into synthetic output. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `channels[]`

Chat channels.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `desc` | string | Description text. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `name` | string | Display label. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `reports[]`

Generated report records.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `createdAt` | integer | Report creation timestamp. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |
| `url` | string | Report URL; may contain access information. |
| `usedSettings` | object | Nested report-generation settings. |

### `notes[]`

Member-associated notes.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `color` | string | Display color string; preserve its observed representation. |
| `date` | integer | Note date represented as an integer timestamp. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `member` | string | Note owner/member reference, or front-history participant; custom fronts refer to frontStatuses. |
| `note` | string | Note body. |
| `supportMarkdown` | boolean | Markdown flag with singular support spelling; null also occurs on migrated field definitions. |
| `title` | string | Title text. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `members[]`

Member profiles and their field values.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `archived` | boolean | Member archive flag; spelling differs from PB isArchived. Not present on every record. |
| `archivedReason` | string | Archive explanation text. Not present on every record. |
| `avatarUrl` | string | Avatar URL reference. |
| `avatarUuid` | string | Avatar identifier/reference, not embedded image bytes. Not on every member. |
| `buckets` | array | References to privacy-bucket records. Visibility/audience association, not an edit-permission list. |
| `color` | string | Display color string; preserve its observed representation. |
| `desc` | string | Description text. |
| `frame` | object | Avatar decoration/frame object; often empty. Not on every member. |
| `info` | object | Member custom-field values keyed by customFields._id in these supplied files. Not on every member. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `name` | string | Display label. |
| `pkId` | string | External/member-link identifier; exact contract not established here. Not present on every record. |
| `preventTrusted` | boolean | Legacy trusted-audience privacy flag; exact interaction requires the SP behavior contract. Not present on every record. |
| `preventsFrontNotifs` | boolean | Front-notification suppression flag. Not present on every record. |
| `private` | boolean | Legacy privacy flag; exact interaction with buckets requires the SP behavior contract. Not present on every record. |
| `pronouns` | string | Pronoun text. |
| `receiveMessageBoardNotifs` | boolean | Member message-board notification flag. Not present on every record. |
| `supportDescMarkdown` | boolean | Markdown flag for a description. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `privateFront[]`

Private front-summary cache.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `beforeCustomFrontString` | string | Prior cached custom-front text. |
| `beforeFrontNotificationString` | string | Prior cached front-notification text. |
| `customFrontString` | string | Cached/rendered custom-front text. |
| `customFronters` | array | Current custom-front identifier array on a front summary. |
| `frontNotificationString` | string | Cached front-notification text. |
| `frontString` | string | Cached/rendered front text. |
| `fronters` | array | Current member identifier array on a front summary. |
| `private` | boolean | Legacy privacy flag; exact interaction with buckets requires the SP behavior contract. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `chatMessages[]`

Chat-message records.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `channel` | string | Chat channel reference. |
| `iv` | string | Cryptographic initialization-vector field; algorithm cannot be inferred from this alone. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `message` | string | Message content; some chat rows also carry an iv and may be encrypted. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |
| `writer` | string | Writer identifier. |
| `writtenAt` | integer | Message integer timestamp. |

### `groups[]`

Groups, parent links, and member associations.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `buckets` | array | References to privacy-bucket records. Visibility/audience association, not an edit-permission list. |
| `color` | string | Display color string; preserve its observed representation. |
| `desc` | string | Description text. |
| `emoji` | string | Emoji/icon text. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `members` | array | Member identifier array on a group. |
| `name` | string | Display label. |
| `parent` | string | Parent group identifier; the supplied synthetic sample uses the literal root for top-level groups. |
| `supportDescMarkdown` | boolean | Markdown flag for a description. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `privacyBuckets[]`

Named privacy/audience buckets.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `color` | string | Display color string; preserve its observed representation. |
| `desc` | string | Description text. |
| `icon` | string | Privacy-bucket icon text. |
| `lastOperationTime` | integer | Last-operation integer timestamp. Not present on every record. |
| `name` | string | Display label. |
| `rank` | string | Ordering token on a privacy bucket. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `friends[]`

Friend relationships and sharing preferences.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `buckets` | array | References to privacy-bucket records. Visibility/audience association, not an edit-permission list. |
| `customFrontString` | string | Cached/rendered custom-front text. |
| `frienduid` | string | Identifier of the other user in a friendship. |
| `frontNotificationString` | string | Cached front-notification text. |
| `frontString` | string | Cached/rendered front text. |
| `getFrontNotif` | boolean | Friendship notification preference. |
| `getTheirFrontNotif` | boolean | Other-direction front-notification preference. Not present on every record. |
| `lastOperationTime` | integer | Last-operation integer timestamp. Not present on every record. |
| `seeFront` | boolean | Friendship setting for front visibility. |
| `seeMembers` | boolean | Friendship setting for member visibility. |
| `trusted` | boolean | Friend trust flag. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

Additional fields seen only in another supplied specimen:
- `avatarUrl` (string): Avatar URL reference.
- `color` (string): Display color string; preserve its observed representation.
- `desc` (string): Description text.
- `fields` (object): Embedded legacy field-definition map on a user. Keys differ from migrated customFields IDs in the broad export.
- `frame` (object): Avatar decoration/frame object; often empty.
- `isAsystem` (boolean): User/system classification flag; preserve this exact spelling.
- `supportDescMarkdown` (boolean): Markdown flag for a description.
- `username` (string): User/system display or account name.

### `frontHistory[]`

Per-member/custom-front history rows.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `custom` | boolean | Selects ordinary-member versus custom-front participation. |
| `customStatus` | string | Free-text status on a front event; it is not the custom-front identifier. Not present on every record. |
| `endTime` | integer | Front-history end as an integer timestamp. Absent on open rows. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `live` | boolean | Front-history live/open flag; validate alongside endTime. |
| `member` | string | Note owner/member reference, or front-history participant; custom fronts refer to frontStatuses. |
| `startTime` | integer | Front-history start as an integer timestamp; observed values are consistent with Unix milliseconds. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `usage[]`

API usage counters and expiration.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `DELETE - /v1/member/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/auth/logs` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/board/member/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/board/unread` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/customFields/:system` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/friends/` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/friends/getFrontValues` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/friends/settings` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/frontHistory/:system` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/frontHistory/member/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/groups/:system` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/me` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/notes/:system/:member` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/privacyBuckets` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/user/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/user/:id/reports` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `GET - /v1/user/analytics` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/customField/order` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/customFront/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/group/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/group/members` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/member/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/privacyBucket/assignfriends` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/privacyBucket/order` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/privacyBucket/setbuckets` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `PATCH - /v1/user/:id` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v1/board/:id?` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v1/customFront/:id?` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v1/member/:id?` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v1/note/:id?` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v1/privacyBucket/:id?` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v1/user/:id/export` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `POST - /v2/group/:id?` | integer | Per-route usage counter; method and path form the key. Not present on every record. |
| `_id` | string | Record identifier within its collection. |
| `expireAt` | string | Usage-record expiration string. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

### `frontStatuses[]`

Custom-front definitions.

| Field | Observed JSON types | Meaning / limit |
| --- | --- | --- |
| `_id` | string | Record identifier within its collection. |
| `avatarUrl` | string | Avatar URL reference. |
| `avatarUuid` | string | Avatar identifier/reference, not embedded image bytes. |
| `buckets` | array | References to privacy-bucket records. Visibility/audience association, not an edit-permission list. |
| `color` | string | Display color string; preserve its observed representation. |
| `desc` | string | Description text. |
| `frame` | object | Avatar decoration/frame object; often empty. |
| `lastOperationTime` | integer | Last-operation integer timestamp. |
| `name` | string | Display label. |
| `preventTrusted` | boolean | Legacy trusted-audience privacy flag; exact interaction requires the SP behavior contract. |
| `preventsFrontNotifs` | boolean | Front-notification suppression flag. |
| `private` | boolean | Legacy privacy flag; exact interaction with buckets requires the SP behavior contract. |
| `supportDescMarkdown` | boolean | Markdown flag for a description. |
| `uid` | string | Owning user/system identifier where used as ownership; compare the collection context. |

## 5. Nested records and key relationships

- `members[].info` is an object mapping a custom-field identifier to its value. Every observed `members[].info` key resolves to `customFields[]._id`. Values in the supplied specimens are strings. Do not replace value keys with field names.
- `users[].fields` is a legacy object keyed by field identifiers. Its definition records contain `name`, `order`, `private`, `preventTrusted`, and `type`. In the broad export its keys correspond to `customFields[].oid`, while member values use the migrated `_id`. Retain this alias relationship when analyzing historical files; do not emit duplicate definitions as independent fields.
- `members[].frame` is often empty. Observed non-empty frame properties across members/custom fronts are `bgShape`, `bgClip`, `bgStartColor`, and `bgEndColor`; values are strings. This does not establish the complete frame schema.
- `private[].defaultPrivacySettings` has `members`, `groups`, `customFronts`, and `customFields` arrays. These are visibility settings, not edit-authority roles.
- `private[].notificationHistory[]` records have `timestamp` (integer), `title` (string), and `message` (string). `notificationToken` contains strings. Neither collection is copied into synthetic output.
- `reports[].usedSettings` has `sendTo`, `cc`, and resource settings for `customFronts`, `frontHistory`, and `members`. These are report options. Actual recipient details and report URLs are not copied into output.
- `groups[].parent` is `root` for top-level groups in the supplied synthetic sample; nested groups reference another group `_id`.
- `groups[].members[]` references member `_id`. A member may appear in several groups while retaining one member record.
- `notes[].member` references a member `_id`; title/body use `title` and `note`, not PB `body`.
- `frontHistory[].member` references a member `_id` when `custom` is false, or a `frontStatuses` record when `custom` is true. `customStatus` is separate text.
- `frontHistory[].startTime` and optional `endTime` are integer millisecond timestamps in the reference output. Both supplied direct-export specimens omit `endTime` on current rows; they do not use JSON null there.
- One SP front-history row identifies one participant. Several concurrent rows represent co-fronting. A PB event with multiple `memberIds` requires several SP rows if that mapping is approved.
- `buckets[]` references privacy-bucket `_id` on members and, in the broad specimen, custom fields, groups, custom fronts, and friends. Bucket membership concerns sharing audiences. It does not establish read/create/update/delete permission mappings.

### Reference audit of the supplied data

The broad direct export resolves group member references, note owners, member bucket references, member custom-field value keys, and normal front-history participant references within the supplied collections.

The existing eight-collection synthetic file contains one front-history reference to `synthetic-member-deleted-0099`, which has no member record. Treat this as an explicit deleted-member test case rather than a clean-reference guarantee. It has a valid custom-front reference as well.

The breakout sources are not required to resolve all history references to their current member set. Deleted or absent historical members are a condition for an importer to report or handle, not permission to invent real people.

## 6. What the specimens establish, and what remains unknown

Established structural evidence includes members, groups and nested group parents, repeated group membership, field definitions and values, note ownership, buckets, archived members, custom fronts, current/open fronts, and millisecond timestamps.

The broad export also contains chat/channel, board, friend, notification, audit, report, and server-state collections. Many other collections are empty. These specimens cannot certify complete SP feature coverage, all enums, or empty-collection record schemas.

Custom-field numeric codes observed in the broad export are 0, 1, and 5. Their exact type-name mappings require SP documentation or code evidence; this analysis does not assign guessed labels.

Integer versus rank-string ordering and absent versus null values are version differences to retain explicitly. For example `customFields.order` is integer in the existing synthetic file but string in the broad export; `supportMarkdown` is null on migrated field definitions in the broad export.

## 7. Shared-feed to SP mapping review

| Shared-feed concept | Observed SP representation | Implementation status / decision |
| --- | --- | --- |
| One account | `users[]` with one owning profile; owned records use `uid` where applicable. | Direct structural mapping. Account identity/default generation rules still need agreement. |
| Member | One `members[]` record. | Direct mapping; retain identity across occurrences. |
| Group and nested Group | `groups[]`, `parent`, `members`. | Direct structural mapping. |
| System or Place anchor nested beneath another anchor | No distinct System/Place anchor collections or typed placement tree in these specimens. | Requires an approved projection, extension, or rejection policy. Never silently turn them into Groups. |
| Repeated member under Groups | Same member `_id` in multiple `groups[].members` arrays. | Representable. |
| Anchor relationships and user-defined labels | No corresponding typed relationship collection demonstrated. | Mapping/unsupported-feature behavior requires a decision. |
| Member note | `notes[]` with `member`, `title`, `note`, `date`. | Direct mapping; note defaults and missing dates require explicit generation rules. |
| Field definition and value | `customFields[]` and `members[].info[fieldId]`. | Direct for member fields; feed currently supplies labels/references but no value syntax. Anchor field values need a separate mapping decision. |
| Current front true | A live `frontHistory` row with start time and no endTime. | Timestamp/default rules required; do not use the host clock silently. |
| Current front false | No current row for that member. | Must reconcile with supplied history; detect contradictions. |
| Front-history event | Per-participant rows with `startTime`, optional `endTime`, `live`, `custom`. | Preserve the difference from PB multi-member events. |
| Visibility | `private`, `preventTrusted`, `buckets`, and default audience settings are observed. | Exact vocabulary mapping and inheritance must be settled. An empty bucket list is not proof of public visibility. |
| Operation permissions or account roles | No compatible definition established by these examples. | Do not map edit permissions to privacy buckets or token permission codes. |
| Arbitrary metadata/tags | No general extension contract demonstrated. | Do not invent SP keys and claim importer compatibility. |

The shared feed remains the objective. A second SP-only feed is not required by this evidence. Unsupported concepts should be reported precisely; their projection rules must be approved before a PB-shaped feed can be emitted as SP data.

## 8. Generated reference output

`simplyplural-synthetic-reference.json` is a new, deterministic reference fixture. It uses the 43 observed broad-export collection names with direct `_id` records. It populates the eight already-demonstrated synthetic collections using fictional Aurora data. Other collections remain empty; they are not presented as implemented features.

It contains:

- 1 synthetic user/system.
- 5 synthetic members, including an archived member.
- 6 Groups, including nested and empty-member Groups and repeated member associations.
- 2 custom fields with member values.
- 2 privacy buckets.
- 2 member notes.
- 1 custom front.
- 6 front-history rows: closed member rows, one closed custom-front row, and two concurrent current member rows.

The existing deleted-member reference is replaced with the existing synthetic archived member in this clean fixture. The row identifier and timing remain synthetic. A separate `simplyplural-edge-deleted-member.json` keeps the unresolved deleted-member reference as a labelled negative fixture. The supplied originals are untouched.

Owner `uid` references are added to the applicable synthetic records, following the broad specimen. No real names, descriptions, IDs, avatars, notes, credentials, access keys, tokens, security logs, or URLs are copied from the personal sources.

No privacy policy is inferred from bucket names. There is no claim that the generated file was accepted by the discontinued SP app: validation here proves JSON shape and the specified reference/timing invariants, not app-level compatibility.

This output is a reference dataset, not an implementation of the shared model-feed parser. Implementing the current feed requires resolving the System/Place projection, relationship mapping, permission/visibility definitions, and missing-value/default rules above. No files in Joshua’s repository have been modified by this analysis.

## 9. Verification

Checks performed:

- Every generated root collection is an array and every generated record has a non-empty unique `_id` within its collection.
- User ownership, group parents/members, member field values, bucket references, note owners, and normal/custom front participants resolve.
- Group-parent traversal has no cycles.
- Front timestamps are integers; closed rows have end >= start; current rows omit endTime and use live true.
- The clean reference has zero validation errors.
- The negative fixture produces exactly one unknown front-history participant error.
- Rebuilding these artifacts produces byte-identical reference JSON.

No repository tests or actual application import were run: the current generator repository and running importer were not supplied with these four artifacts.

## 10. Cursor implementation boundary

Use this analysis and synthetic fixture as evidence when implementing `gen-simplyplural.py` behind `gen-import-engine.py`. Preserve `generate.py` and Joshua’s existing outputs. Do not replace the existing committed Simply Plural sample, because its deleted-member condition is meaningful test data.

Before adding a shared-feed serializer, settle the unresolved mappings. Then add independent tests for generated references, groups, duplicate placements, field values, note ownership, open/closed/custom fronts, privacy behavior, unsupported features, deterministic output, and preservation of existing outputs. Do not certify compatibility solely by comparing output with a fixture produced by the same code.

## 11. Feed-import proof of concept

`gen-simplyplural.py` maps `templates/model-feed-single.txt` through the shared engine. This is a proof of concept for that specimen, not a claim that the discontinued app accepted the file. `generate.py` and `docs/simplyplural/simplyplural-synthetic-reference.json` are unchanged.

Command and outputs:

```text
python gen-import-engine.py --model simplyplural --scriptfspec templates/model-feed-single.txt
```

- JSON: `out/imports/simplyplural/model-feed-single.json`
- PNGs: `out/imports/simplyplural/model-feed-single-avatars/<member _id>.png`

The PNG file name is `members[]._id`. `avatarUuid` on that same record is `synthetic-avatar-NNNN` with the same ordinal. No avatar URL is written. Members whose resolved avatar is `none` have neither field nor file.

Supported shape: one top-level System, Groups inside it, shared members, notes owned by one member, field definitions and member values, one privacy bucket, friends, and custom fronts. A second System, a Place, an anchor relationship, a Group custom-field association, or a note with no member is an error and does not replace output.

Defaults when the feed omits an SP field:

| Output | Value |
| --- | --- |
| Owning user `_id` and `uid` | `synthetic-system-0001` |
| `users[].username` | Account `name:` |
| `users[].desc` | The single System’s name |
| `users[].isAsystem` | `true` |
| Member `_id` and generated member `name` | `synthetic-member-0001` upward in first-seen order |
| Group `_id` | `synthetic-group-0001` upward. A Group directly under the System uses `parent` `root`. A nested Group uses its parent Group’s `_id`. |
| Note `title` | `""` |
| Note `supportMarkdown` | `false` |
| Note `date` and current front `startTime` | `1767225600000` (`2026-01-01T00:00:00Z`) |
| Custom field `type` | `0`, the text code used by the existing synthetic specimen. Other numeric codes are not named. |
| Custom field `order` | Definition order, starting at `0` |
| Field, note, bucket, and custom-front `_id` | The feed script id |
| Friend `_id` | `synthetic-friend-0001` |
| `frienduid` | `synthetic-frienduid-0001`, distinct from the friend `_id` and from the owning user |
| Omitted member color, pronouns, description, emoji, and group description | Omitted. They are not filled from the bucket name. |
| `seeMembers` and `seeFront` | Omitted. The feed does not supply them. |

Visibility uses both mechanisms from `src/api/v1/member.ts` in ApparyllisOrg/SimplyPluralApi release. The 1.11+ friend query matches bucket overlap and does not read the flags. The older field filter shows a trusted friend a private value only when `preventTrusted` is false, and shows friends a value when both flags are false.

- Account `self`, and members who do not override it, are `private: true` and `preventTrusted: true` with only buckets the feed listed.
- `trusted friends` is `private: true` and `preventTrusted: false`, plus those explicit buckets.
- Account `Permission: read` is printed as unmapped. It is not a bucket, role, or token code.
- Account email has no observed `users[]` field and is not written.
- A friend display name is `friends[].username` because that field is observed on a supplied friend specimen. The console summary also names the external `frienduid`. Alex is not a member and not a second `users[]` record.

`front: true` on a member writes one current `frontHistory` row: `custom: false`, `live: true`, the fixed `startTime`, and no `endTime`. `front: false` on a custom front writes the `frontStatuses` record only.


## Appendix A. Nested field-path inventory

These paths describe the direct-export and synthetic specimens. Dynamic identifiers are replaced by `<fieldId>`; API route counters are normalized. Types are observational, not a formal schema.

| JSON path | Observed types |
| --- | --- |
| `$.automatedReminders` | array |
| `$.avatarExports` | array |
| `$.avatarExports[]._id` | string |
| `$.avatarExports[].downloads` | integer |
| `$.avatarExports[].exp` | integer |
| `$.avatarExports[].key` | string |
| `$.avatarExports[].lastDownload` | integer |
| `$.avatarExports[].uid` | string |
| `$.boardMessages` | array |
| `$.boardMessages[]._id` | string |
| `$.boardMessages[].lastOperationTime` | integer |
| `$.boardMessages[].message` | string |
| `$.boardMessages[].read` | boolean |
| `$.boardMessages[].supportMarkdown` | boolean |
| `$.boardMessages[].title` | string |
| `$.boardMessages[].uid` | string |
| `$.boardMessages[].writtenAt` | integer |
| `$.boardMessages[].writtenBy` | string |
| `$.boardMessages[].writtenFor` | string |
| `$.cancelFeedback` | array |
| `$.channelCategories` | array |
| `$.channelCategories[]._id` | string |
| `$.channelCategories[].channels` | array |
| `$.channelCategories[].desc` | string |
| `$.channelCategories[].lastOperationTime` | integer |
| `$.channelCategories[].name` | string |
| `$.channelCategories[].uid` | string |
| `$.channels` | array |
| `$.channels[]._id` | string |
| `$.channels[].desc` | string |
| `$.channels[].lastOperationTime` | integer |
| `$.channels[].name` | string |
| `$.channels[].uid` | string |
| `$.chatMessages` | array |
| `$.chatMessages[]._id` | string |
| `$.chatMessages[].channel` | string |
| `$.chatMessages[].iv` | string |
| `$.chatMessages[].lastOperationTime` | integer |
| `$.chatMessages[].message` | string |
| `$.chatMessages[].uid` | string |
| `$.chatMessages[].writer` | string |
| `$.chatMessages[].writtenAt` | integer |
| `$.comments` | array |
| `$.customFields` | array |
| `$.customFields[]._id` | string |
| `$.customFields[].buckets` | array |
| `$.customFields[].name` | string |
| `$.customFields[].oid` | string |
| `$.customFields[].order` | integer, string |
| `$.customFields[].preventTrusted` | boolean |
| `$.customFields[].private` | boolean |
| `$.customFields[].supportMarkdown` | null |
| `$.customFields[].type` | integer |
| `$.customFields[].uid` | string |
| `$.dataExports` | array |
| `$.dataExports[]._id` | string |
| `$.dataExports[].downloads` | integer |
| `$.dataExports[].exp` | integer |
| `$.dataExports[].key` | string |
| `$.dataExports[].lastDownload` | integer |
| `$.dataExports[].uid` | string |
| `$.events` | array |
| `$.friends` | array |
| `$.friends[]._id` | string |
| `$.friends[].buckets` | array |
| `$.friends[].customFrontString` | string |
| `$.friends[].frienduid` | string |
| `$.friends[].frontNotificationString` | string |
| `$.friends[].frontString` | string |
| `$.friends[].getFrontNotif` | boolean |
| `$.friends[].getTheirFrontNotif` | boolean |
| `$.friends[].lastOperationTime` | integer |
| `$.friends[].seeFront` | boolean |
| `$.friends[].seeMembers` | boolean |
| `$.friends[].trusted` | boolean |
| `$.friends[].uid` | string |
| `$.frontHistory` | array |
| `$.frontHistory[]._id` | string |
| `$.frontHistory[].custom` | boolean |
| `$.frontHistory[].customStatus` | string |
| `$.frontHistory[].endTime` | integer |
| `$.frontHistory[].lastOperationTime` | integer |
| `$.frontHistory[].live` | boolean |
| `$.frontHistory[].member` | string |
| `$.frontHistory[].startTime` | integer |
| `$.frontHistory[].uid` | string |
| `$.frontStatuses` | array |
| `$.frontStatuses[]._id` | string |
| `$.frontStatuses[].avatarUrl` | string |
| `$.frontStatuses[].avatarUuid` | string |
| `$.frontStatuses[].buckets` | array |
| `$.frontStatuses[].color` | string |
| `$.frontStatuses[].desc` | string |
| `$.frontStatuses[].frame` | object |
| `$.frontStatuses[].frame.bgClip` | string |
| `$.frontStatuses[].frame.bgEndColor` | string |
| `$.frontStatuses[].frame.bgShape` | string |
| `$.frontStatuses[].frame.bgStartColor` | string |
| `$.frontStatuses[].lastOperationTime` | integer |
| `$.frontStatuses[].name` | string |
| `$.frontStatuses[].preventTrusted` | boolean |
| `$.frontStatuses[].preventsFrontNotifs` | boolean |
| `$.frontStatuses[].private` | boolean |
| `$.frontStatuses[].supportDescMarkdown` | boolean |
| `$.frontStatuses[].uid` | string |
| `$.fronters` | array |
| `$.groups` | array |
| `$.groups[]._id` | string |
| `$.groups[].buckets` | array |
| `$.groups[].color` | string |
| `$.groups[].desc` | string |
| `$.groups[].emoji` | string |
| `$.groups[].lastOperationTime` | integer |
| `$.groups[].members` | array |
| `$.groups[].name` | string |
| `$.groups[].parent` | string |
| `$.groups[].supportDescMarkdown` | boolean |
| `$.groups[].uid` | string |
| `$.invalidJwtTokens` | array |
| `$.members` | array |
| `$.members[]._id` | string |
| `$.members[].archived` | boolean |
| `$.members[].archivedReason` | string |
| `$.members[].avatarUrl` | string |
| `$.members[].avatarUuid` | string |
| `$.members[].buckets` | array |
| `$.members[].color` | string |
| `$.members[].desc` | string |
| `$.members[].frame` | object |
| `$.members[].frame.bgClip` | string |
| `$.members[].frame.bgEndColor` | string |
| `$.members[].frame.bgShape` | string |
| `$.members[].frame.bgStartColor` | string |
| `$.members[].info` | object |
| `$.members[].info.<fieldId>` | string |
| `$.members[].lastOperationTime` | integer |
| `$.members[].name` | string |
| `$.members[].pkId` | string |
| `$.members[].preventTrusted` | boolean |
| `$.members[].preventsFrontNotifs` | boolean |
| `$.members[].private` | boolean |
| `$.members[].pronouns` | string |
| `$.members[].receiveMessageBoardNotifs` | boolean |
| `$.members[].supportDescMarkdown` | boolean |
| `$.members[].uid` | string |
| `$.messages` | array |
| `$.notes` | array |
| `$.notes[]._id` | string |
| `$.notes[].color` | string |
| `$.notes[].date` | integer |
| `$.notes[].lastOperationTime` | integer |
| `$.notes[].member` | string |
| `$.notes[].note` | string |
| `$.notes[].supportMarkdown` | boolean |
| `$.notes[].title` | string |
| `$.notes[].uid` | string |
| `$.notifications` | array |
| `$.pendingFriendRequests` | array |
| `$.polls` | array |
| `$.potato` | array |
| `$.privacyBuckets` | array |
| `$.privacyBuckets[]._id` | string |
| `$.privacyBuckets[].color` | string |
| `$.privacyBuckets[].desc` | string |
| `$.privacyBuckets[].icon` | string |
| `$.privacyBuckets[].lastOperationTime` | integer |
| `$.privacyBuckets[].name` | string |
| `$.privacyBuckets[].rank` | string |
| `$.privacyBuckets[].uid` | string |
| `$.private` | array |
| `$.privateFront` | array |
| `$.privateFront[]._id` | string |
| `$.privateFront[].beforeCustomFrontString` | string |
| `$.privateFront[].beforeFrontNotificationString` | string |
| `$.privateFront[].customFrontString` | string |
| `$.privateFront[].customFronters` | array |
| `$.privateFront[].frontNotificationString` | string |
| `$.privateFront[].frontString` | string |
| `$.privateFront[].fronters` | array |
| `$.privateFront[].private` | boolean |
| `$.privateFront[].uid` | string |
| `$.private[]._id` | string |
| `$.private[].auditContentChanges` | boolean |
| `$.private[].auditRetention` | integer |
| `$.private[].categories` | array |
| `$.private[].defaultPrivacySettings` | object |
| `$.private[].defaultPrivacySettings.customFields` | array |
| `$.private[].defaultPrivacySettings.customFronts` | array |
| `$.private[].defaultPrivacySettings.groups` | array |
| `$.private[].defaultPrivacySettings.members` | array |
| `$.private[].generationsLeft` | integer |
| `$.private[].hideAudits` | boolean |
| `$.private[].lastExport` | integer |
| `$.private[].lastExportAttempt` | integer |
| `$.private[].lastGenerationReset` | integer |
| `$.private[].lastOperationTime` | integer |
| `$.private[].lastRefresh` | integer |
| `$.private[].latestVersion` | integer |
| `$.private[].location` | string |
| `$.private[].notificationHistory` | array |
| `$.private[].notificationHistory[].message` | string |
| `$.private[].notificationHistory[].timestamp` | integer |
| `$.private[].notificationHistory[].title` | string |
| `$.private[].notificationToken` | array |
| `$.private[].termsOfServiceAccepted` | boolean |
| `$.private[].termsOfServicesAccepted` | boolean |
| `$.private[].uid` | string |
| `$.queuedEvents` | array |
| `$.repeatedRemidners` | array |
| `$.repeatedReminders` | array |
| `$.reports` | array |
| `$.reports[]._id` | string |
| `$.reports[].createdAt` | integer |
| `$.reports[].uid` | string |
| `$.reports[].url` | string |
| `$.reports[].usedSettings` | object |
| `$.reports[].usedSettings.cc` | array |
| `$.reports[].usedSettings.customFronts` | object |
| `$.reports[].usedSettings.customFronts.buckets` | array |
| `$.reports[].usedSettings.customFronts.includeBucketless` | boolean |
| `$.reports[].usedSettings.customFronts.privacyLevel` | integer |
| `$.reports[].usedSettings.frontHistory` | object |
| `$.reports[].usedSettings.frontHistory.customFrontBuckets` | array |
| `$.reports[].usedSettings.frontHistory.end` | integer |
| `$.reports[].usedSettings.frontHistory.includeCustomFronts` | boolean |
| `$.reports[].usedSettings.frontHistory.includeCustomFrontsBucketless` | boolean |
| `$.reports[].usedSettings.frontHistory.includeMembers` | boolean |
| `$.reports[].usedSettings.frontHistory.includeMembersBucketless` | boolean |
| `$.reports[].usedSettings.frontHistory.memberBuckets` | array |
| `$.reports[].usedSettings.frontHistory.privacyLevel` | integer |
| `$.reports[].usedSettings.frontHistory.start` | integer |
| `$.reports[].usedSettings.members` | object |
| `$.reports[].usedSettings.members.buckets` | array |
| `$.reports[].usedSettings.members.includeBucketless` | boolean |
| `$.reports[].usedSettings.members.includeCustomFields` | boolean |
| `$.reports[].usedSettings.members.privacyLevel` | integer |
| `$.reports[].usedSettings.sendTo` | string |
| `$.securityLogs` | array |
| `$.securityLogs[]._id` | string |
| `$.securityLogs[].action` | string |
| `$.securityLogs[].at` | integer |
| `$.securityLogs[].ip` | string |
| `$.securityLogs[].uid` | string |
| `$.serverData` | array |
| `$.serverData[]._id` | string |
| `$.serverData[].lastReadMessage` | integer |
| `$.serverData[].migrated` | boolean |
| `$.serverData[].uid` | string |
| `$.sharedFront` | array |
| `$.sharedFront[]._id` | string |
| `$.sharedFront[].beforeCustomFrontString` | string |
| `$.sharedFront[].beforeFrontNotificationString` | string |
| `$.sharedFront[].customFrontString` | string |
| `$.sharedFront[].customFronters` | array |
| `$.sharedFront[].frontNotificationString` | string |
| `$.sharedFront[].frontString` | string |
| `$.sharedFront[].fronters` | array |
| `$.sharedFront[].uid` | string |
| `$.socketNotifications` | array |
| `$.subscribers` | array |
| `$.test` | array |
| `$.tokens` | array |
| `$.tokens[]._id` | string |
| `$.tokens[].permission` | integer |
| `$.tokens[].token` | string |
| `$.tokens[].uid` | string |
| `$.undeliveredMessages` | array |
| `$.usage` | array |
| `$.usage[].<method-and-route>` | integer |
| `$.usage[]._id` | string |
| `$.usage[].expireAt` | string |
| `$.usage[].uid` | string |
| `$.users` | array |
| `$.users[]._id` | string |
| `$.users[].avatarUrl` | string |
| `$.users[].color` | string |
| `$.users[].desc` | string |
| `$.users[].fields` | object |
| `$.users[].fields.<fieldId>` | object |
| `$.users[].fields.<fieldId>.name` | string |
| `$.users[].fields.<fieldId>.order` | integer |
| `$.users[].fields.<fieldId>.preventTrusted` | boolean |
| `$.users[].fields.<fieldId>.private` | boolean |
| `$.users[].fields.<fieldId>.type` | integer |
| `$.users[].frame` | object |
| `$.users[].isAsystem` | boolean |
| `$.users[].lastOperationTime` | integer |
| `$.users[].supportDescMarkdown` | boolean |
| `$.users[].uid` | string |
| `$.users[].username` | string |
| `$.verifiedKeys` | array |
| `$.views` | array |
