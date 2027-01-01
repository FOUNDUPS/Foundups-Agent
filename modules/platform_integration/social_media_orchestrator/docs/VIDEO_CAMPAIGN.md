# Source-bound video campaigns

The existing SOCIAL dispatcher accepts `social campaign video_launch` with
`manifest=<JSON>`. Default `action=preview dry_run=true` validates and snapshots
the exact payload without loading providers, approval files or SQLite.
`action=execute dry_run=false source_path=<host-local-media>` processes each
explicit destination independently. `action=reconcile dry_run=false` only reads
known provider IDs; it never claims or uploads, even after the schedule passes,
the original file moves, or new-write approval expires. No recurring worker or
automatic subsequent campaign is created.

Manifest fields (unknown or duplicate JSON keys are rejected):

- `schema`: `social_video_campaign.v1`; `campaign_id`: stable operator label.
- `asset_sha256`, positive `asset_bytes`, `cta_url`: `https://foundups.com/`.
- `destinations`: 1–20 distinct `(platform, account_id)` objects containing
  `platform`, `account_id`, `account_key`, `mode` (`upload`, `share`, `hold`),
  `title`, `description`, `tags`, `privacy`, `publish_at` (offset timestamp with whole-second precision),
  `contains_synthetic_media` and `existing_url`.

Each destination specifies its real receiving identity. Names and registry
entries alone do not prove ownership. The official YouTube upload route compares
the manifest ID with the same service's `channels.list(mine=True)` identity.
The canonical `foundups` account is processed first. Metadata must contain the
website CTA and explicit synthetic-media disclosure; long-form tags cannot
include `Shorts`. Chapters belong in the audience-specific description.

New writes require `SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED=true` and an independently
provisioned private `SOCIAL_VIDEO_CAMPAIGN_APPROVAL_FILE`. The approval binds the
manifest `revision`, host-only `source_path` and `publication_store` paths,
future `expires_at`, `decision_ref`,
`independent_review_ref`, `rights_ref`, and exactly one matching `destinations`
entry per admitted destination with `platform`, `account_id`, `mode`,
`permission_ref`, `ownership_ref`, `relevance_ref`,
`prior_receipts_checked_ref`. These references point to reviewed host evidence;
the adapter does not issue approval or authenticate those records. Command
parameters cannot supply admission. Keep private paths and evidence outside Git.

Only official YouTube `mode=upload` is wired in this slice. It uses the existing
uploader, with explicit non-Shorts tags and `made_for_kids=False`. Uploads are
private; a public release must be a future private schedule, with the existing
`YT_ALLOW_SCHEDULED_PUBLISH_AT=true` gate plus `website_readback_ref` and
`spoken_hostname_readback_ref`. Existing YouTube STOP/automation gates apply.
The exact campaign-owned guard verifies the receiving channel and upload body,
rechecks host admission and hashes the actual upload descriptor,
including stable size/time checks. It atomically consumes the durable claim
before insert; reused or arbitrary callable guards cannot admit a write. Existing per-platform confirmation, rights
and scheduling decisions remain prerequisites to provisioning that admission.

Configure host-only `SOCIAL_VIDEO_CAMPAIGN_STORE_FILE` to the existing canonical
shared PublicationStore database across checkouts. Admission binds that same
path; never use another store to evade a retained claim. If unset, the existing
checkout-local default applies. The database atomically reserves one
`(platform, account_id, asset_sha256)` across campaign names. A changed payload
conflicts; an interrupted write without an ID remains unknown indefinitely.
The uploader persists each returned ID and the actual Boolean disclosure echo
before readback. A known ID can never receive a second upload. The store keeps
write evidence separate from subsequent observations.

Readback requires exact ID/channel/copy/tags/audience and processed
upload status, plus persisted private schedule or later public visibility.
YouTube documents [containsSyntheticMedia](https://developers.google.com/youtube/data/reference/rest/v3/videos#status.containsSyntheticMedia)
as a write-response field. The receipt reports the historical
`contains_synthetic_media_echo`, `disclosure_source` and `disclosure_ack_at`
alongside fresh metadata at `observed_at`. Verification requires an actual
Boolean echo matching this video's approved disclosure. An omitted value
cannot establish false. An unexpected conflicting list value blocks verification.

### Recover an absent disclosure acknowledgment

`action=confirm_disclosure dry_run=false source_path=<host-local-media>`
accepts the unchanged manifest. It requires a new host approval with
`allowed_action=confirm_disclosure` and exactly one admitted destination whose
`provider_id` matches the durable record. An omitted `allowed_action` admits
only the original `execute` route. Neither the ID nor approval belongs in the
command. A missing ID, known echo, previous attempt, conflicting upload
receipt or changed payload cannot admit this write.

The existing uploader rechecks the receiving account and accepts only processed,
private, unscheduled video with matching metadata. It compares the full status
from `part=snippet,status` with a fresh `part=status` response for the same ID.
The strong ETag for the status-only response supplies `If-Match` because the
write updates only that part. A difference in status stops the operation. Its
[conditional update](https://developers.google.com/youtube/data/getting-started#etags)
sets the approved disclosure and [preserves writable status fields](https://developers.google.com/youtube/data/reference/rest/v3/videos/update)
including license, embedding, audience, visibility and statistics. A new
SQLite claim on the same publication row binds the status digest before the
request. The guard checks the serialized request, approval, source and STOP
after the database wait. Readback and reconcile check the preserved fields.
An interrupted request, 412 response or missing write echo leaves the attempt
consumed. Replays can read the known ID but cannot issue another update.

### Verification limits

`private_upload_verified`, `scheduled_verified` and `public_metadata_verified`
are distinct. Authenticated metadata never establishes independent public
permalink evidence (`live_permalink_verified=false`). Verify the public link separately.

### Attach approved assets to the existing private video

Keep the original v1 manifest and `source_path`. The existing
`social campaign video_launch` command accepts one operation at a time with
`dry_run=false`. A fresh private host approval must bind the exact
`allowed_action`, one admitted destination with its stored `provider_id`,
the original media, the same store and all prior evidence fields. Review and
rights references must cover both the original film and this specific asset.
The operator supplies `attachment` only in the host approval. Command JSON
cannot change attachment paths, provider IDs or provider metadata.

| Action | Required host attachment | Verified outcome |
| --- | --- | --- |
| `attach_captions` | Absolute `path`, lowercase `sha256`, integer `bytes`, `language="en"`, `name="English"`. UTF-8 timed WebVTT up to 1 MiB. | `private_captions_verified` requires the returned track ID on the same video, serving standard non-draft English captions and a matching VTT download. |
| `attach_thumbnail` | Absolute `path`, lowercase `sha256`, integer `bytes`. JPEG up to 2 MiB and 16 million pixels. | `thumbnail_acknowledged_metadata_verified` requires a thumbnail set acknowledgment, matching thumbnail URL path and fresh `hasCustomThumbnail=true` on that video. |
| `reconcile_assets` | No write approval, local file or attachment parameters. | Read back both recorded actions independently with the original manifest and host store. |

The guard checks the existing verified private upload, disclosure evidence,
current receiving channel, processed status, metadata and absence of scheduling.
It checks the full caption inventory or owner-only thumbnail flag before and
after reserving the action. An automatic English track can remain alongside
the manual track. A conflicting English track or ambiguous inventory prevents
insertion. An existing or unknown custom thumbnail prevents replacement.

The store permits one attempt per platform, account, video ID and action.
Changing the file or grant never permits a second send. The transport checks
the exact serialized request. After TLS connects, the guard checks receiving
identity, video privacy, status and inventory again, then rechecks approval,
source and STOP before a single POST. Redirects, refresh retries and lost-response retries are disabled
on that write. The provider offers separate video and attachment operations,
so external edits could still occur between the final read and the write.
Unexpected state on readback prevents verification.

The private database retains the actual caption ID or thumbnail URLs before
independent readback. `attachment_outcome_unknown` retains the consumed
attempt. Save the immediate private result for diagnostics. It can contain
`provider_http_status` and a recognized `provider_reason`. These fields
do not permit a retry. `readback_required` means acknowledgment exists but verification
is incomplete. Use `reconcile_assets` for subsequent observations. Captions
compare exact cue order, millisecond boundaries and normalized text, allowing
line wrapping, entity encoding, NFC and whitespace differences. Thumbnail
metadata cannot establish visual identity after recompression. The separate
served-image review and any future public release remain outstanding.

### Attach assets after an owner has already made the video public

Use `attach_public_captions` or `attach_public_thumbnail` with the original
private, unscheduled manifest and source. Each requires its own exact
`allowed_action`, existing destination ID, reviewed rights and host-only
`attachment` as above. Neither action uploads the film, changes its metadata
or visibility, schedules it or authorizes any other publication.

The private approval must also contain a `public_asset` object with exactly
these fields. Use the campaign's `digest` function for the JSON hashes
(SHA-256 of compact sorted-key JSON with ASCII escaping).

| Field | Approved value |
| --- | --- |
| `authority_ref` | Evidence of explicit authorization for this asset on the current public video |
| `asset_sha256` | SHA-256 of the original film |
| `payload_hash` | Digest of the original manifest destination |
| `parent_receipt_sha256` | Digest of the parsed original verified private upload receipt |
| `snapshot_sha256` | Digest of the following projection of the approved owner API video |

```python
snippet = video["snippet"]
snapshot_sha256 = digest({
    "provider_id": video["id"],
    "account_id": snippet["channelId"],
    "title": snippet["title"],
    "description": snippet["description"],
    "tags": sorted(snippet.get("tags", [])),
    "status": video["status"],
})
```

The host can approve owner edits to the title, description and tags while
retaining the original upload receipt. Fresh checks require an exact match
to that snapshot on the same processed, public, unscheduled video. Tag order
can vary and duplicates count. The guard checks the full status including
audience, license, embedding and stats. It checks caption or image state
separately because those change during attachment.

Both visibility contexts share one attempt per provider account, video and
asset operation. `reconcile_assets` uses the stored context under the original
`attach_captions` and `attach_thumbnail` keys. `expected_visibility` identifies
the intended public target. A verified receipt adds observed `visibility`.
`public_captions_verified` requires the same serving and cue checks as private
captions. For `attach_public_thumbnail`, `success=true` on a single destination
means `thumbnail_acknowledged_metadata_verified`. The operator must still
compare the served image against the approved frame as indicated by
`visual_verification_required=true`. These outcomes establish neither
signed-out playback nor website click-through.

`existing_url` is a no-repeat hold pending actual existing receipt readback;
it is never counted as delivery. Shares, Facebook groups, X, LinkedIn and other
transports remain held/unavailable until separately qualified official routing
and identity/permission evidence exists. One held destination does not prevent
another eligible destination. There is no browser fallback or blind retry.

Offline acceptance: run `tests/test_video_campaign.py`, the existing
`youtube_shorts/tests/test_youtube_publisher_boundary.py` and
`moltbot_bridge/tests/test_social_campaign_adapter.py` with plugin autoload
disabled and `--noconftest -p no:cacheprovider`. These tests use fake providers,
temporary media and real temporary SQLite; they demonstrate no live delivery.

Stored verification is historical evidence with observed_at. Use fresh reconcile results: later mismatches return readback_required even when the historical verified receipt remains retained.
