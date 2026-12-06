# Security audit remediation — 2026-10-10

## Root tooling cross-spawn qualification — 2026-12-05

This continuation starts from main `c4869914225a0721c30d0e24ffc30554708d2b35`
and the existing root dependency owners [#2455](https://github.com/FOUNDUPS/Foundups-Agent/pull/2455)
and [#2191](https://github.com/FOUNDUPS/Foundups-Agent/pull/2191).
The candidate changes only the `node_modules/cross-spawn` lock record from
7.0.6 to 7.1.2: version, official registry URL and integrity. All 466 other
package records, lock metadata, `package.json` and overrides are preserved.
Both nested execa 5.1.1 consumers accept `^7.0.3`; execa 3.2.0 accepts
`^7.0.0`. No override or major upgrade is needed.

The affected Windows advisories are
[GHSA-ghv9-86vm-4v8m](https://github.com/moxystudio/node-cross-spawn/security/advisories/GHSA-ghv9-86vm-4v8m),
[GHSA-m6qr-m48x-3xhh](https://github.com/moxystudio/node-cross-spawn/security/advisories/GHSA-m6qr-m48x-3xhh)
and [GHSA-w3gc-668g-rf8f](https://github.com/moxystudio/node-cross-spawn/security/advisories/GHSA-w3gc-668g-rf8f).
[7.1.2](https://github.com/moxystudio/node-cross-spawn/releases/tag/v7.1.2)
also repairs batch files found through PATH losing their own directory.
Its official npm tarball SHA-256 is
`0410553aef3843250cad63603c4d808217ac1ed9f16381879b8617696f64c101`;
registry integrity matched a fresh digest computation before extraction/execution.
The same five locked dependencies were used for baseline and candidate.
No lifecycle scripts ran and no repository dependency installation occurred.

Manual native Windows qualification is retained at
[`scripts/tests/qualify_root_cross_spawn_windows.py`](../../scripts/tests/qualify_root_cross_spawn_windows.py).
It is **not automatically selected by pytest or CI**. After separately verifying
the isolated package and dependency artifacts against the lock/official registry,
run it with an approved Python interpreter:

```text
python -B scripts/tests/qualify_root_cross_spawn_windows.py --package-dir <verified-cross-spawn-directory> --work-dir <new-owned-staging-directory> --node <approved-node.exe>
```

On Windows/Node 24.11.1, the final 38-case fixture passed 38/38 for 7.1.2;
the identical fixture passed 8 and failed 30 for 7.0.6 (exit 1). It checks both
sync and async executable/batch/npm-shim argument round trips, child PATHEXT,
PATH batch directory identity, CR/LF rejection, plain program-name semantics,
missing-command errors and exit codes. Synthetic shell text only echoes a
qualification marker inside owned fixtures. Command strings with separators
and trailing tabs are rejected; callers must supply a program plus an argument
array, as required by the upstream security fix.

Both original and candidate root locks passed isolated
`npm ci --dry-run --ignore-scripts --audit=false --fund=false` with empty
account configuration, unchanged lock bytes and no `node_modules` creation.
This dry-run is lock consistency evidence, not a full Vercel deployment test or
an npm audit PASS. The fixture reuses the existing bounded child owner with a
45-second deadline and kill-on-close Windows Job Object. Native timeout and
KeyboardInterrupt cancellation probes each terminated their exact parent and
descendant (zero remaining). No listener or credential access is required.

Initial qualification attempts are retained as failures: one generated fixture
had an escaping syntax error; another incorrectly required a trailing-tab
command to run, whereas upstream permits rejection. The corrected final oracle
requires ENOENT for that invalid command form and preserves the other checks.

Three separate managed-update failures remain upstream compatibility work:

| Chain retained in the root lock | Blocking contract and next owner action |
| --- | --- |
| Vercel 66.6.0 / `@vercel/nft` 1.10.0 / glob 13.0.7 | NFT 1.10.0 requires glob `^13.0.0`; the advisory floor is 14.0.6. Latest NFT 1.11.20 uses `^14.0.6`, but current Vercel consumers still pin NFT 1.10.0. The Vercel owner must adopt the fixed NFT release. [Package metadata](https://registry.npmjs.org/@vercel/nft/1.10.0), [fixed NFT metadata](https://registry.npmjs.org/@vercel/nft/1.11.20), [GHSA-c6wh-w8c3-cv3g](https://github.com/advisories/GHSA-c6wh-w8c3-cv3g). |
| Vercel tar consumers / tar 7.5.22 | `@vercel/fun` 1.3.6 pins 7.5.22 and container still pins tar 7.5.11; node-pre-gyp 2.0.3 requires `^7.4.0` and pipes Node streams into `tar.extract`. The managed update requires 8.0.2. Tar 8 removes Node streams/callbacks and requires Node 22, so an override would violate an observed caller API. The consumer owners must migrate or provide supported backports. [fun metadata](https://registry.npmjs.org/@vercel/fun/1.3.6), [node-pre-gyp caller](https://github.com/mapbox/node-pre-gyp/blob/v2.0.3/lib/install.js), [tar 8 contract](https://github.com/isaacs/node-tar/releases/tag/v8.0.0), [GHSA-7c32-79xj-j3jp](https://github.com/advisories/GHSA-7c32-79xj-j3jp). |
| Vercel / minimatch 10.2.3 | Python-analysis still pins 10.1.1; glob 13 uses `^10.2.2`. The current `minimatch@10` override remains 10.2.3. The managed update requests 11.0.10; applicable 10.2.3 advisories include the 11.0.8 fixed floor. Preserve major boundaries until consumer support is qualified. [python-analysis metadata](https://registry.npmjs.org/@vercel/python-analysis/0.16.0), [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4). |

Latest Vercel 68.6.0/cli-support 68.6.0 metadata was also checked on this date:
it retains the vulnerable fun/container/python-analysis chains. A broad Vercel
upgrade does not resolve them. Public advisory applicability is verified;
access to the repository's Dependabot alert details was unavailable, so a
single managed job is not claimed to map to one specific advisory ID.
No check is disabled or retried by this patch. This is bounded local validation;
exact-head hosted checks, source merge, resulting-main checks and any production
release remain separate gates. WSP 5/12/22/50/71/91/97.

## 0102 continuation — 2026-10-13

0102 owns this queue under WSP71 sections 5.4–5.5. It is operational memory,
not a report-review assignment to 012. Initial findings below are historical
observations; revalidate each target before changing its owner.

| Priority / owner | Verified evidence | Next action / closure condition |
| --- | --- | --- |
| P0 / CI owner | Main 4095ad9 limits PR checks to main-targeted PRs; stacked #2118 head 606deb77 has no checks | Focused source fix removes the PR base filter and adds retarget events; local 15-test gate suite passes. Publish and verify CI, then reconcile existing stacked branches. Do not claim parent coverage from child results. |
| P1 / secret-gate owner | Run 38185428800 on main 4095ad9 completed: tree 0 unreviewed / 108 exact-reviewed; retained history 145 unreviewed / 24 exact-reviewed | Individually classify historical candidates against exact blobs. Retain unknowns and real exposures; no blanket exception refresh. Closure requires scan evidence and, for real credentials, authorized provider-side disposition. |
| P1 / local-model CI owner | #2115 head 3af34371 remains draft with known dependency-test and changed-fingerprint failures | Revalidate exact head, repair missing test dependency in its owning lane, and independently re-review altered manifest fingerprints. No source-hash-to-key inference. |
| P1 / GotJunk and PF Mall owners | Main deployment previously failed before rules/frontend publication; #2117 and #2119 passed branch checks; #2118 lacks independent branch checks | Reuse the Mall migration chain and documented shared ownership. Do not enable legacy Storage merely to make deployment pass. Verify provider, identity mapping, rules and actual deployed revision before closing exposure. |
| P1 / Functions owner | Application entry source absent at audit; dependency-major migration lacks application validation | Recover authoritative Functions/rules source and test compatibility before any major dependency rollout. An empty scaffold cannot supply acceptance evidence. |

The scheduled retained-history workflow is now evidenced by an actual run;
its failure is a blocking unreviewed-candidate result, not scanner completion
failure. No confirmed live secret is inferred from these counts. WRE's manual
prototype and skill sentinel remain separate from this GitHub workflow.

Publication continuation (2026-10-13 09:07 JST): 012 explicitly authorized
pushing the security fixes to FOUNDUPS/Foundups-Agent, resolving the prior
runtime approval rejection. That authorization is retained for this repair;
routine publication must not be repeatedly handed back for confirmation.
Repository procedures govern execution within that authority; they do not
override runtime access controls or grant unrelated production effects.

Before publication, main advanced to
`39993955f57c70da76970a6a6dbef2d0d68aeb92`: the GotJunk/Mall owner merged
#2116, #2117, #2118 and #2119, plus deployment-trigger correction #2121.
The table above records the earlier review state; #2118 is no longer open.
Rebased `fix/security-review-ownership-20261013` on this current main without
overwriting that work. The all-base PR trigger remains a preventive CI fix;
historical scan candidates and production applicability remain separate gates.

Scope: source at main `b4f1a97bb2992e391634f83f949da6ee314c11a7`, seven npm lockfiles, WRE/scanner/CI, GotJunk rules/API/client, and eSingularity Sites source `90e539f760b6aefab027676ae7dff1ad2862e643`. This is evidence of source remediation and scoped validation, not certification that every code path or deployed environment is secure.

## Implemented corrections

| Area | Correction | Evidence |
| --- | --- | --- |
| Scanner F01/F02 | Fail on operational exits/error or malformed JSON; preserve Trivy vulnerabilities, secrets and misconfiguration categories without normalized secret values | Scanner regression and real-policy tests |
| WRE F03/F09/F10 | Exit 2 for incomplete coverage, preserve category/location and partial findings, propagate controller failures, trigger on source and modern lockfiles | Focused executor/controller/trigger and policy tests |
| CI F04 | Checksum-pinned Gitleaks, blocking tracked-tree plus introduced-commit scanning, nested environment-file guard, Monday full retained history | 14 tests and actual binary synthetic credential tests; reviewed exceptions bound to exact file bytes/rule/location |
| GotJunk F05–F07 | UID-bound uploads, append-only authenticated authors, owner-only thread administration, caller-bound votes, bounded reservations, identical rule mirrors | Nine emulator scenarios including actual TypeScript concurrent appends/votes |
| GotJunk F08 | Firebase JWT verification, exact configured origins, preparse body bounds, bounded per-process write admission, fail closed without identity configuration | Seven backend tests; production identity/runtime remains unverified |
| GotJunk release | Emulator gate, deploy matching Firebase rules before frontend, upload only tracked source to Cloud Build, actually fail missing security headers | Exact Firebase project checked against source; deployment permissions must be verified by real CI |
| eSingularity F11 | 8 KiB streamed JSON limit, validation/origin checks, transactional client/global quota, 24-hour email deduplication, generic errors/no-store | Eight handler and actual SQLite tests including UTC day rollover |
| eSingularity F12 | Move unpublished portraits and unused unblurred originals outside public assets; preserve approved 012/0102 images | Publication-boundary test; build/live exclusion checked separately |
| Public session identifiers | Replace weak Math.random/time fallback with crypto.randomUUID | Narrow source diff; animation randomness unchanged |
| IDE webview | Render external insight data via textContent rather than HTML/template interpolation | Malicious-markup regression passes |

## Dependency result

npm audit public advisory metadata was used with operator authorization. Counts include multiple affected dependency nodes from the same advisory; they are not a count of demonstrated exploit paths. No forced incompatible audit downgrade was accepted.

| Project | Before | After |
| --- | ---: | --- |
| Root tooling | 35 | 23 high |
| Firebase Functions | 23 | 2 high, 8 moderate |
| Clerk integration | 18 | 5 high |
| Claude WRE extension | 1 | 0 |
| eSingularity | 20 | 8 high |
| GotJunk | 14 | 0 |
| IDE extension | 26 | 0 |
| Total | 137 | 46; zero critical |

All five reported critical findings were removed. Next 16.3.8, React/RSC 19.2.8 and Vite 8.0.16 remove the identified website runtime/toolchain advisories. Matching vinext/Cloudflare peers and compatible scoped overrides were installed from exact lockfiles. GotJunk build and Claude WRE compilation passed; Vercel CLI version/deploy-help smoke tests passed. All seven installs/manifest-lock declarations validated.

Remaining: braces has no patched release indicated by the audit and propagates through development tooling; latest Vercel still pins vulnerable undici 5 / busboy 2; Functions requires Firebase major migration to remove node-forge/old uuid chains. `functions/index.js` is absent, so application compatibility cannot be validated. Clerk prerender needs its publishable key. IDE has existing missing WRE/orchestrator APIs and other type errors, so its full compile remains blocked. These issues are not suppressed or marked fixed.

## Validation and release boundaries

- Parent combined scanner/WRE/secret-gate suite: 134 passed; independent lane additionally ran policy/stack tests. eSingularity existing module contracts: 82 passed; domain-routing contracts: 18 passed; security tests: eight passed. TypeScript check passed after correcting pre-existing duplicate translation keys while preserving displayed values, and splitting the PWA icon purpose entries.
- GotJunk emulator tests use Firebase CLI 14.27.0, test credentials and temporary local services only. Rule deployment must use `gen-lang-client-0061781628`; failure of existing Google ADC permissions blocks rollout. The separate Python API is not proven deployed by the static Cloud Run workflow.
- A full retained historical secret scan has not yet been certified clean. The new weekly run must triage historical findings. No blanket directory/test/provider allowlist is used.
- The removed Cesium browser token remains in Git history and requires provider-side revocation/restriction. This connection has no verified Cesium account authority. No token value is reproduced in this report.
- GitHub rulesets were read: active default-branch PR rule, no required status-check rule. Classic branch-protection inspection returned HTTP 403 for this integration. Requiring `security / secrets` needs repository administration access; a workflow alone does not enforce merge protection.
- Application quotas bound accepted submissions, not volumetric ingress or provider billing. GotJunk's API limiter is per process; deployment needs ingress/distributed quotas. No unverified WAF configuration is claimed.
- The daily 0102 review automation and existing WRE/OpenClaw adapters are separate systems. No Red Dog daemon, SEC9 runtime enrollment or new production overseer was activated by these source changes.
- Publication/merge receipts belong to the release record and PR checks. A passing local build or Git merge is not itself proof of production rules, IAM, runtime configuration or custom-domain behavior.

## Retrieval and scope discipline

WSP00 used the documented torch-free fallback; no detector witness was fabricated. Source-bound lexical Holo retrieval retained UNKNOWN freshness/index-gap labels. Direct owner/source inspection resolved missing artifacts. Existing module owners were extended under WSP22/50/77/97. No Gmail messages, security alerts or private correspondence were sent, dismissed or mutated. No user submissions were deleted. Moving static assets does not erase historical copies or make the public Git repository a confidential store.
