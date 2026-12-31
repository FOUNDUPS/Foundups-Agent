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
Returned IDs are persisted before readback. Known IDs permit readback only,
never another upload. The store retains observed metadata and timestamps.

Readback requires exact ID/channel/copy/tags/disclosure/audience and processed
upload status, plus persisted private schedule or later public visibility.
`private_upload_verified`, `scheduled_verified` and `public_metadata_verified`
are distinct. Authenticated metadata never establishes independent public
permalink evidence (`live_permalink_verified=false`). An operator must verify
the public link separately. Captions/thumbnail delivery is not implemented here;
retain their release gate with the owning Video Lab workflow.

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
