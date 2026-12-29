# FoundUp Drive topology

Status: proposed reusable documentation contract. This reference specifies
provider-independent organization; it does not install an injector, membership
bridge, scheduler, permission service or publication route.

## Scope and authority

Use GitHub for approved code, schemas and reusable instructions. Use the existing
Drive working layer for collaborative drafts, live operational state and
restricted exhibits. A reviewable Drive draft becomes a repository artifact
only through a scoped, sanitized and approved handoff.

Keep shared Mall architecture and the universal onboarding skill at the
platform owner. Keep each FoundUp's working layer under its canonical identity.
Domain networks and sites are children; regional operating groups are subsets,
not parents of the FoundUp. Link to a shared canonical source instead of
duplicating it. Keep historical archives under their existing owner unless the
task specifically authorizes a move.

The [FMA-01 definitions](../../../../docs/FOUNDUPS_MASTER_ARCHITECTURE.md#public-foundups-mall-and-personal-mall)
identify which Mall a working record serves. A folder role describes its
purpose. Source permissions govern access to its contents, and the release
owner approves each public projection.

## Logical roles and provider folders

Resolve an existing account, Drive, root and CURRENT folder by stable ID,
provenance and ancestry. Names are display labels. Store the provider binding in
the private project state; never resolve or move by a title match alone.

| Logical role | Default folder label | Contents |
| --- | --- | --- |
| state | 00_STATE | Current index, Work handoff, Mosh Pit and private topology/move receipts, each retaining its audience |
| public_tiles | 01_PUBLIC_TILES | Reviewed public-facing tile material and release candidates; placement does not change sharing |
| domain_instances | 02_DOMAIN | Network/site/opportunity records under stable instance IDs |
| regional_ops | 03_OPS | Regional or campaign operations within the FoundUp |
| restricted | 04_PRIVATE_RESTRICTED | Private governance, strategic correspondence, contacts, accounting and raw personal/ownership data |
| skills | skills | Readable mirrors of approved/proposed repository instructions, each carrying source path, revision and status |

Parameterize the domain and operations display labels once in the private
binding. The approved eSingularity specialization uses 02_AI_KOBAN_SITES and
03_YUMORI_FUKUI_OPS; the other four labels remain as above. Do not copy regional
names into unrelated FoundUps. Keep an existing correct ID if a label changes.

Resolve each role independently. A restricted item may require a narrower
subfolder or its existing private home if the role's audience is too broad.
Mixed audiences must not be flattened into a shared parent. A restricted label
alone does not change inherited access; a public label alone grants none.

## Private binding contract

Use the following fields within the existing private state record. They are a
portable organization contract, not a new runtime registry or signed schema.

| Field | Meaning |
| --- | --- |
| template_id / template_version | Stable template identity and reviewed version |
| foundup_id / canonical_parent | Registry identity and containment owner |
| provider / account_ref / drive_ref | Verified Google account and Drive boundary; private references |
| root_id / current_id | Verified existing root and CURRENT IDs |
| roles | Logical role to folder ID, display label and expected parent ID |
| location_mode | physical or external_reference, with actual observed provider parent IDs |
| document_bindings | Logical document role, immutable file ID, current parent IDs, audience and canonical owner |
| source_revision | Observed native revision/version or exact repository commit; preserve unavailable fields as UNKNOWN |
| audience_policy_ref | Existing approved project/site role and access policy reference |
| public_approval_ref | Separate approval for the exact public export, or NONE |
| last_receipt_ref | Existing private receipt and resume state |

Use one binding per canonical FoundUp and provider root. When an authorized relocation is held to preserve access, retain a private
`external_reference` document binding with its original verified parent and the
specific hold; routing still uses the logical role without requiring a public
shortcut or document copy. A secondary Drive view
may reference the same file; it must not create another canonical document.
Resolve same-name candidates by existing bindings, ancestor chain and content
evidence. Do not silently select the first search result or delete a duplicate.

## Idempotent setup and moves

1. Inventory the authorized sources with pagination. Record scope, omissions,
   current parents, ownership, native version/revision and expected audiences.
   Preserve active editing and the current Work owner. Do not replace document
   bodies while moving their containers.
2. For a genuinely new authorized FoundUp, first resolve the canonical root and
   CURRENT binding under the verified approved parent. After sufficient discovery
   proves the required root is missing, create it once and record the returned ID
   before creating child roles. A single operational root may supply both root and
   CURRENT roles; do not add a redundant container. Incomplete or unavailable
   discovery stays UNKNOWN, and a creation timeout must be reconciled before retry.
   Resolve existing role folders. Reuse a unique verified match. Create only a
   missing folder within the approved root/scope and record its returned ID
   immediately. A timeout leaves creation UNKNOWN; reconcile before retrying.
3. Prepare an operation list keyed by immutable source ID and expected old/new
   parents. Classify each as ALREADY_CORRECT, MOVE_CANDIDATE or HELD. Persist the
   private checkpoint before the first mutation so an interruption can resume.
4. Before each move, reread the file and full destination ancestry. Verify the
   task's authority, expected source parents, owner and direct/inherited/effective
   access. An unexpected source-parent or access change holds that item. An
   unreadable permission surface cannot be treated as safe.
5. Use a parent-only update for the exact file ID and confirmed old parent.
   Preserve unrelated parents if the provider supports them. Never copy/export
   and reimport a native file to simulate a move. Do not rename, reshare,
   transfer ownership, delete or merge files as an incidental operation.
6. For a folder move, inventory and compare the folder and each in-scope
   descendant separately: inherited grants on the folder may change while child
   grants remain unchanged. Read back the same ID, parent chain, ownership and
   effective access. Verify
   that the intended URL identity and document content remain intact using the
   available native evidence. Record VERIFIED_MOVED only after readback. Record
   uncertain outcomes without replaying the action blindly.
7. Resume from observed provider state, not only the attempted-operation log.
   If already in the approved destination with preserved invariants, return
   ALREADY_CORRECT. If elsewhere, reconcile the intervening owner/change before
   mutation. A second run must not create duplicate folders, copies or receipts.
8. Reconcile the private index and existing ledger once with verified counts,
   held items, remaining coverage and return links permitted for that audience.

Folders/files owned by others, pipeline-owned paths, shared-drive boundaries,
shortcuts and unresolved duplicate identity retain their existing owner until
their exact action is authorized and supported. Do not use a shortcut to expose
a restricted title or bypass a permission boundary.

## Access invariants

Compare actual principals, roles, link/domain exposure and inheritance before
and after; a permissions-list hash alone is not an audience analysis. Preserve
the intended collaborators as well as confidentiality. Moving into a shared
ancestor can widen access and moving out can remove inherited access. If the
planned move would do either without authorization, retain the file and record
the specific conflict rather than changing permissions to make the move work.

PUBLIC_TILES is never an instruction to add anyone-with-link access. A public
GitHub document remains independently readable through its approved URL. Never
put private source IDs, links, native revision tokens, ACL principals, member
identities or restricted receipts into repository examples or public tiles.

## Receipt and rollback

Keep one resumable receipt with the existing private project state. Record:

- operation/item identity, source file ID and logical role;
- actor/owner, authorized scope and observed time with timezone;
- prior and intended parents, actual after-state and destination ancestry;
- before/after owner and direct/inherited/effective-access evidence;
- native revision/version evidence and any content comparison method;
- attempted, already-correct, verified-moved, held, failed or outcome-unknown;
- private evidence references, limitations and next action;
- prior parent and the conditions required for a safe reversal.

Compute SHA-256 only over specified bytes: for example the exact UTF-8 receipt
serialization, or a named export format and canonicalization. Record the
algorithm, byte representation and digest. Native Google document revisions
are not themselves content hashes. A hash is not a signature, approval or proof
that a provider-side move occurred. Preserve the provider readback separately.

Rollback is a compensating parent-only move. First recheck the current item,
expected post-state, old parent and access. Reverse only an operation still
owned by this task and safe under current permissions. Do not overwrite a newer
owner's move or restore unsafe ancestry blindly. Record rollback attempts and
verification in the same private receipt; do not delete the failed history.

## Mirrors, public projection and completion

Each skill mirror records canonical repository/path, exact commit when known,
content digest when actually computed, lifecycle/admission state, and local
review status. A proposed target path is not an existing merged source. After
concatenation, replace the proposed locator with the verified branch/commit;
after merge, record main convergence separately. Do not overwrite active drafts
or silently treat the mirror as runtime authority.

An authorized Drive reorganization can complete independently of pending
public export, Python implementation or runtime admission. Report actual moves,
preserved access, unresolved exceptions and the reviewable repository draft.
Leave catalog generation, deployment, compute execution and membership-access
automation in their separately scoped owners.
