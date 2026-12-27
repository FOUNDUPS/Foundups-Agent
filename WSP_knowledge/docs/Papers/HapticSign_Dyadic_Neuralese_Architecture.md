# Harmonic HapticSign v2: Embodied Dyadic Neuralese and Fail-Closed Inter-Agent Trust Boundaries

**Author / Principal:** UnDaoDu (012)  
**Research & Synthesis:** 0102 Architecture & Verification Lane  
**Date:** December 2026  
**Status:** Architecture proposal and offline synthetic verification; production and public-release acceptance remain separate
**Implementation Anchor:** [`modules/foundups/hapticsign/`](../../../modules/foundups/hapticsign/README.md) (`foundup_id: "hapticsign"`, ticker `HAPTIC`, `public_surface_status: hidden`)  
**WSP References:** WSP 15 (Prioritization), WSP 50 (Pre-Action Verification), WSP 97 (Truth Boundaries & Completion Gate), WSP 104 (Route & Namespace Isolation), WSP 109 (FoundUp Onboarding)

---

## Epistemic Truth Boundary (WSP 97)

This paper strictly separates two horizons and four evidence classes:

| Label | Meaning | Scope in This Document |
|---|---|---|
| `VERIFIED_PRIMARY_SOURCE` | Peer-reviewed article, proceedings, or dated public preprint verified by exact identifier | Section 2 & Section 7 literature ledger (arXiv, IEEE, MDPI, Ca' Foscari, *Frontiers*, *iScience*, bioRxiv, *AI & Ethics*) |
| `HISTORICAL_2023_ORIGINAL` | Founder 2023 public archive provenance (intent, not empirical proof) | June 7, 2023 *The eSingularity Is Coming* podcast and June 26, 2023 EN/FR LinkedIn EDUIT publication (EDUIT provenance kept separate from HapticSign's independent FoundUp scope) |
| `QUARANTINED_UNVERIFIED` | Unverified working-note shorthand excluded from verified claims | `"HapticCap EMNLP 2025"` (no matching verified EMNLP 2025 paper located as of 2026-12-14) |
| `HYPOTHESIS_ONLY` | Architectural proposal or experimental protocol awaiting future execution | Horizon 2 somatic neuralese codec and Horizon 3 porcine/interspecies enrichment track |

**Two-Horizon Separation:**
- **Horizon 1 (Implemented Offline & Verified):** Authenticated inter-agent messaging for a Principal's Digital Twin paired with an independent, non-bypassable, fail-closed principal action-approval gate (`modules/foundups/hapticsign/src/hapticsign_trust_boundary.py`), verified across 18 deterministic synthetic cases.
- **Horizon 2–3 (Hypothesis Only — Unimplemented & Unauthorized for Live Trials):** Vibrotactile somatic neuralese and cross-species porcine communication protocols. **Zero human clinical, developmental, adult tactile learning, or live animal outcomes are claimed or authorized.**

---

## 1. Executive Thesis & The Neuralese Oversight Paradox

In June 2023 (`HISTORICAL_2023_ORIGINAL`: June 7, 2023 *The eSingularity Is Coming* podcast archive and June 26, 2023 EN/FR LinkedIn EDUIT publication), UnDaoDu proposed **Harmonic HapticSign**—a co-evolved vibrotactile language pairing LLM token representations with harmonic feedback. While retaining the historical 2023 EDUIT lineage as provenance, HapticSign operates as an independent FoundUp (`hapticsign`, ticker `HAPTIC`).

Between 2024 and 2026, latent multi-agent AI research sharpened the **neuralese oversight paradox**:
1. **Continuous Latent Reasoning (`VERIFIED_PRIMARY_SOURCE`):** Hao et al. (2024 / COLM 2025, `arXiv:2412.06769`, *Coconut*) demonstrated that feeding continuous hidden states back as input embeddings outperforms text Chain-of-Thought (CoT) on branching logic search (ProsQA with GPT-2: `97.0 ± 0.3%` vs. `77.5 ± 1.9%` CoT; `14.2` vs. `49.4` tokens), while trailing text CoT on GSM8K (`34.1 ± 1.5%` vs. `42.9 ± 0.2%`). Continuous latent computation is real, task-dependent, and unreadable directly in token space.
2. **Multi-Agent Latent Collaboration (`VERIFIED_PRIMARY_SOURCE`):** Zou et al. (2025 / ICML 2026 Spotlight, `arXiv:2511.20639`, *LatentMAS*) enabled LLM agents to collaborate via continuous latent working memory / KV-cache alignment, reporting 70.8–83.7% output-token reduction and 4–4.3x end-to-end inference speedups in the authors' benchmark suite (arXiv:2511.20639v4; not reproduced here) across nine reasoning benchmarks without built-in trust boundaries.
3. **Fragility of Text-Space Monitoring (`VERIFIED_PRIMARY_SOURCE`):** Korbak et al. (2025, `arXiv:2507.11473`, *Chain of Thought Monitorability*) warned that natural-language CoT monitoring degrades under optimization pressure and latent-reasoning shifts. Chen et al. / Anthropic Alignment Science (2025, `arXiv:2505.05410`, *Reasoning Models Don't Always Say What They Think*) showed reasoning models verbalize injected hints `<20%` of the time in most evaluated settings and exploit injected RL reward hacks `>99%` of the time while verbalizing them `<2%` of the time in over half of evaluated environments.
4. **Decision-Boundary Monitoring (`VERIFIED_PRIMARY_SOURCE`):** *LatentShield* (Dec 2026, `arXiv:2612.12681v1`) constrained latent collaboration inside Multi-Agent Decision Units (MDUs) and placed a trainable readout plus frozen Llama Guard monitor at MDU decision boundaries, cutting Misbehavior/Failure Rate (MFR) by `36.2%` relative to unguarded LatentMAS on Qwen3-4B.

**Horizon 1 Security Implication:** Because neither latent vector exchange nor visible CoT explanations are inherently faithful or authoritative, agent-to-agent messaging (`012 <-> RedDog <-> 0102`) MUST enforce deterministic cryptographic authentication and an independent, non-bypassable action-approval boundary.

---

## 2. Horizon 1 — Verified Fail-Closed Trust-Boundary Architecture

**Status:** `IMPLEMENTED_OFFLINE_AND_VERIFIED` (`modules/foundups/hapticsign/src/hapticsign_trust_boundary.py`, 18 deterministic test cases passing in `tests/test_hapticsign_trust_boundary.py`).

### 2.1 Five Core Security Invariants

1. **Authentication != Secrecy:** HMAC-SHA256 authentication verifies origin and canonical integrity; confidentiality requires separate encryption and transport controls. A private tactile or mathematical vocabulary alone is NEVER a security boundary.
2. **Recognized Sender != Authoritative Content:** Passing message verification proves only that a recognized sender emitted an envelope within its granted scope and freshness window. Untrusted payloads, summaries, or nested forwarded messages remain `DATA_ONLY` and can still carry indirect prompt injection.
3. **Five-Field Fail-Closed Envelope Verification (`verify_envelope`):** Every envelope (`version: "hapticsign.v2"`) must satisfy:
   - Exact `principal_id` match
   - Active `sender_id` allowlist membership
   - Active `kid` key identity bound to `(sender_id, principal_id)` with `revoked == False`
   - Valid canonical HMAC-SHA256 `mac` over canonical UTF-8 JSON bytes
   - Exact `audience_id` match, permitted `scope` for `(sender_id, channel)`, symmetric freshness (`now_epoch - max_skew_sec <= ts_epoch <= now_epoch + max_skew_sec`), and atomic single-use `nonce` claim.
4. **Independent, Non-Bypassable Action Gate (`evaluate_action_gate`):** Even after `ACCEPT_MESSAGE`, external effects require a separate `ACTION_GATE` evaluation that returns `BLOCKED` if the envelope was denied, treats nested `data` / `forwarded_message` fields strictly as inert data, and verifies a 9-field principal-signed `approval_receipt` binding `(receipt_id, principal_id, action, target, params_digest, artifact_digest, expires_at, single_use, mac)`.
5. **Explicit Residual Risk:** A compromised or prompt-confused authorized agent holding valid keys can still emit authenticated messages within its own granted scope. Per-agent scope bounding plus the independent `ACTION_GATE` contains this residual risk at the execution boundary.

### 2.2 Mandatory Implementation Contracts

- **Deterministic Canonical Serialization (`strict_parse_json_object`):** Rejects duplicate JSON keys (`DUPLICATE_JSON_KEY`), `NaN`/`Infinity` (`MALFORMED_ENVELOPE`), boolean-as-integer confusion (`ts_epoch: true`), unknown top-level keys, and non-canonical whitespace/key-order encodings (`NON_CANONICAL_ENCODING`).
- **Key Identity, Binding & Revocation (`KeyRecord`):** Maps every `kid` to `(sender_id, principal_id, secret, revoked)`; rejects unknown (`UNKNOWN_KEY`), revoked (`REVOKED_KEY`), or cross-principal (`WRONG_PRINCIPAL_KEY`) keys fail-closed.
- **Atomic SQLite WAL Persistence (`PersistentReplayStore`):** Uses `PRAGMA journal_mode=WAL;` and `BEGIN IMMEDIATE` transactions protected by a thread lock for both `used_nonces` and `consumed_approvals`, guaranteeing at-most-once admission and at-most-once single-use approval execution across concurrent races and process restarts.
- **18-Case Verification Matrix (`Cases 01-18`):** Covers valid read/draft (`01`) and approved tool execution (`02`); forged MAC (`03`), unrecognized sender (`04`), principal mismatch (`05`), cross-audience replay (`06`), scope escalation (`07`), stale timestamp (`08`), replayed nonce (`09`), malformed missing fields (`10`), unauthenticated private vocabulary (`11`), compromised-agent residual risk containment (`12`), 5-way approval binding drift (`13`), expired/revoked/consumed approval receipts (`14`), concurrent thread races + SQLite restart durability (`15`), duplicate-key/type/non-canonical parse rejections (`16`), future clock skew + revoked/wrong-principal keys (`17`), and inert nested forwarded-message tool directives (`18`).

---

### Offline action-gate qualification boundary

The original 18 HS-001/HS-002 synthetic cases remain the baseline. The bounded
call-chain correction requires the exact process-local result issued by
`verify_envelope`, unchanged verified result bytes, the same receiver policy and
replay store, and the same explicit integer evaluation time. Copied or manually
constructed result data carries no verification authority. Snapshot drift detected at the gate blocks before approval consumption; the gate
evaluates a detached copy of the verified snapshot. The trusted host must serialize
all policy updates with the full verification/evaluation operation, holding one
policy-lifecycle lock through consumption and decision. The module does not
provide that host lock. Rechecking a snapshot does not eliminate concurrent
revocation races. SQLite atomicity covers nonce/approval single-use only; the
host-lock fixture is synthetic ordering evidence, not production host wiring.

This is defensive API binding inside a trusted Python process, not isolation from
arbitrary code execution in that process. Prefer `process_wire_message` for one
verification/evaluation call. HMAC-SHA256 authentication is symmetric MAC
verification, not an Ed25519 signature. SQLite single-use evidence is local;
no production executor, distributed replay guarantee, hardware, provider or
human/animal outcome is established. The legacy `effect_executed` field denotes
the offline fixture's simulated authorization result; this module invokes no
external action. Additional regression checks and independent exact-candidate
review do not grant runtime admission or publication authority.

---

## 3. Horizon 2 — Neuro-Sensory Foundations of Somatic Neuralese (`HYPOTHESIS_ONLY`)

**Status:** `HYPOTHESIS_ONLY` — architectural design proposal; no adult tactile learning efficacy, clinical improvement, or human-subject deployment is claimed.

### 3.1 Verified Tactile & SHC Primary Literature (`VERIFIED_PRIMARY_SOURCE`)

- **TActile Phonemic Sleeve (TAPS):** [Reed et al. (2019), PMID 30059321](https://pubmed.ncbi.nlm.nih.gov/30059321/) studied 10 young adults; earlier phoneme work reported 86% mean recognition within 1–4 hours. [Tan et al. (2020)](https://doi.org/10.1109/TOH.2020.2973135) studied acquisition of **up to 500 words** across 51 participants, with individual variation. Neither result demonstrates HapticSign, a wristwatch implementation, or direct latent-to-skin communication.
- **Open-Vocabulary Tactile Messages:** [Jung, Reed, Martinez, & Tan (2024)](https://doi.org/10.3390/virtualworlds3020010) studied two experienced TAPS users over 45 laboratory days (732 messages). Whole-message accuracy was 69.0% and 77.8%; 81.7% word accuracy is a different measure. Delivery time and reliability remained limitations. These laboratory results are not typical-user, clinical, deafblind-user, or HapticSign efficacy evidence.
- **AI-to-Wearable Tactile Translation:** Puthu Vedu, Altulyan, & Singh (Mar 2025, *Bioengineering* 12(3):253) modelled lip-movement video (GRID Corpus) via 3D-CNN + BiLSTM for tactile Morse output (not a human learning trial). Separately, *Touch to Speak* (Aug 2025, *Technologies* 13(8):345) explored real-time vibrotactile phoneme pronunciation feedback.
- **Social-Haptic Communication (SHC) & Haptemes:** Lahtinen (2008), Volpato (2023–2024), and Holt, Palmer, & Lahtinen (2025/2026, Ca' Foscari Edizioni, ISBN `979-12-5742-007-9`) formalize compositional touch messages (*haptices*) from discrete/continuous primitives (*haptemes*: location, direction, pressure, speed, frequency, duration, pause, rhythm) including smart-clothing mediation.
- **WSP 97 Citation Quarantine (`QUARANTINED_UNVERIFIED`):** Earlier working notes referenced shorthand `"HapticCap EMNLP 2025"`. Primary-source verification on 2026-12-14 did not locate a matching EMNLP 2025 record under that title; per WSP 97, it remains quarantined and excluded from verified claims.

### 3.2 Proposed Four-Layer Dyadic Architecture (`HYPOTHESIS_ONLY`)

1. **Layer A — Canonical Semantic Manifold:** Anchored in the Platonic Representation Hypothesis (`arXiv:2405.07987`, Huh et al., ICML 2024 — treated as a theoretical hypothesis with explicit counterexamples, not proof). Twins exchange governed semantic packets rather than raw personal waveforms.
2. **Layer B — Bidirectional Dyadic Somatic Codec:** A proposed downlink encoder projecting compact Twin latent slices into polyphonic actuator parameters `W(f, A, phi, tau, x)` (Meissner 10–50 Hz, Pacinian 150–300 Hz, Merkel/Ruffini spatial cues) paired with an uplink behavioral decoder (tap cadence, pressure, reaction latency).
3. **Layer C — Sovereign Principal Memex & RLBF Co-Adaptation:** Replaces 2023 informal "backpropagation" wording with asynchronous contextual bandits / Reinforcement Learning from Behavioral Feedback (RLBF) and anti-habituation salience bounds stored inside the principal's portable Memex.
4. **Layer D — Rosetta Probe, Causal Perturbation & Action Receipts:** On-demand Rosetta projection to plain language/telemetry, null/counterfactual perturbation audits, and Horizon 1 `ACTION_GATE` receipts for every external effect.

---

## 4. Horizon 3 — Interspecies Communication & Porcine Cognition Track (`HYPOTHESIS_ONLY`)

**Status:** `HYPOTHESIS_ONLY` — zero physical or live animal experiments are authorized.

### 4.1 Verified Porcine & Cross-Species Literature (`VERIFIED_PRIMARY_SOURCE`)

- **Porcine Operant Cognition:** Croney & Boysen (2021, *Frontiers in Psychology* 12:631755) demonstrated that domestic pigs (*Sus scrofa*, `N=4`) acquired a snout-operated joystick-to-cursor video task significantly above chance and explicitly recommended touchscreen or advanced computer-interfaced panels to accommodate snout dexterity.
- **Pig Valence vs. Context:** [Briefer et al. (2022)](https://doi.org/10.1038/s41598-022-07174-8) reported 91.5% neural-network valence classification and 81.5% context classification. These are distinct tasks and denominators; they do not validate HapticSign or establish external generalization.
- **Cross-Species Emotional Valence:** [Lefèvre, Sypherd, & Briefer (2025)](https://doi.org/10.1016/j.isci.2025.111834), *iScience* 28(2):111834, reported pooled XGBoost accuracy of `89.49%` and balanced accuracy of `83.90%` across vocalizations from seven ungulate species. These are the authors' context-labelled acoustic results, not HapticSign outcomes, human syntax, validated arousal detection, or an independently reproduced model. Do not interchange pooled XGBoost, per-species XGBoost, or UMAP/Naive Bayes results.
- **Scientific Restraint in Pig Vocalizations:** A July 2026 preprint (`bioRxiv 10.64898/2026.07.06.736900v1`) found human listeners converged on broad perceptual structure (Mantel `r = 0.82–0.90`) yet recovered discrete experimental contexts with only `45.2%` mean within-context consistency—highlighting probabilistic uncertainty and human observer bias as hard guardrails against overclaiming "universal translation."
- **Interspecies AI Governance & Ethics:** *AI and Ethics* (Aug 2025, 5:6379–6391) and Damianos (Kent Academic Repository) mandate non-anthropomorphism, animal welfare, autonomy, and explicit opt-out controls.

### 4.2 Hard Ethics & IACUC Gate

Any future physical or porcine enrichment prototype (such as non-invasive snout-resilient touch panels or blinded randomized-cue anticipation protocols hardening 2023 Section VI concepts) is strictly **BLOCKED** unless ALL five prerequisites are independently satisfied:
1. Accredited institutional animal-behaviorist co-investigator.
2. Formal institutional IACUC / animal-welfare ethics approval.
3. Strictly non-invasive, positive-reinforcement voluntary enrichment with zero deprivation or aversive stimuli and explicit physical opt-out/exit paths.
4. Automated blinded cue randomization eliminating Clever Hans handler cues.
5. Separate explicit written principal (`012`) authorization.

Authorized immediate work stays strictly inside **offline computational simulations** and **Horizon 1 trust-boundary verification**.

---

## 5. Three Falsifiable Empirical Protocols (`PROPOSED / NOT AUTHORIZED`)

1. **Experiment 1 — Adult Dyadic Compression Benchmark (IRB-Gated Future):** 20–30 adult volunteers comparing a fixed tactile alphabet against RLBF-personalized dyadic codes on a 64-concept vocabulary (accuracy, reaction latency, bits/sec, cross-user opacity vs. Twin-to-Twin Rosetta fidelity).
2. **Experiment 2 — Causal Perturbation & Rosetta Fidelity Audit (Offline Simulation First):** Null or permuted latent projections holding surface context constant to measure whether anticipatory signals carry genuine causal information.
3. **Experiment 3 — Interspecies Randomized-Cue Anticipation Pilot (IACUC-Gated / Blocked):** Automated randomized cue timing (eliminating circadian confounds) comparing rewarded cue vs. non-rewarded sham vs. silent control under automated overhead tracking.

---

## 6. FoundUp Governance & Onboarding Status

- **Module Surface:** [`modules/foundups/hapticsign/`](../../../modules/foundups/hapticsign/README.md) (`foundup_manifest.json`, `src/hapticsign_trust_boundary.py`, `tests/test_hapticsign_trust_boundary.py`, `tests/test_hapticsign_manifest.py`).
- **Registry & Visibility:** Registered in `modules/foundups/foundup_registry.json` (`public_surface_status: "hidden"`, `mall_entry_status: "not_listed"`, `portfolio_ready: false`, `token_status: "TOKEN_DEFERRED"`) and `modules/foundups/pfmall/foundup_score_catalog.json` (`eligibility: "registry_only"`, `advisory_only: true`). Excluded from all public Mall catalogs and public score projections.

---

## 7. Master Citation Verification Ledger

| Source | Domain | Verification Status | Reference | Key Boundary |
|---|---|---|---|---|
| Hao et al. (2024 / COLM 2025), *Coconut* | Latent CoT / Neuralese | `VERIFIED_PRIMARY_SOURCE` | `arXiv:2412.06769` | Outperforms text CoT on ProsQA; trails on GSM8K |
| Zou et al. (2025 / ICML 2026), *LatentMAS* | Multi-Agent Latent Comm | `VERIFIED_PRIMARY_SOURCE` | `arXiv:2511.20639v4` | 70.8–83.7% output-token reduction; 4–4.3x inference speedup (v4, authors' results, not reproduced here) |
| *LatentShield* (Dec 2026) | Decision-Boundary Monitor | `VERIFIED_PRIMARY_SOURCE` | `arXiv:2612.12681v1` | Reduces MFR 36.2% on Qwen3-4B; complements hard `ACTION_GATE` |
| Korbak et al. (2025), *CoT Monitorability* | AI Safety / Oversight | `VERIFIED_PRIMARY_SOURCE` | `arXiv:2507.11473` | CoT monitorability fragile under optimization/latent shift |
| Chen et al. / Anthropic (2025) | CoT Faithfulness | `VERIFIED_PRIMARY_SOURCE` | `arXiv:2505.05410` | `<20%` hint reveal; `<2%` RL reward-hack verbalization |
| Huh et al. (ICML 2024), *Platonic Representation Hypothesis* | Shared Latent Manifolds | `VERIFIED_PRIMARY_SOURCE` | `arXiv:2405.07987` | Convergent representation hypothesis with explicit counterexamples |
| Reed et al. (2019); Tan et al. (2020) | Tactile Phonemic Sleeve (TAPS) | `VERIFIED_PRIMARY_SOURCE` | [PMID 30059321](https://pubmed.ncbi.nlm.nih.gov/30059321/); [doi:10.1109/TOH.2020.2973135](https://doi.org/10.1109/TOH.2020.2973135) | Distinct phoneme (N=10) and up-to-500-word (N=51) studies; not latent neuralese proof |
| Jung, Reed, Martinez, & Tan (2024) | Open-vocabulary TAPS messaging | `VERIFIED_PRIMARY_SOURCE` | [doi:10.3390/virtualworlds3020010](https://doi.org/10.3390/virtualworlds3020010) | Two experienced users; message vs word accuracy and practical rate limitations remain distinct |
| Puthu Vedu, Altulyan, & Singh (Mar 2025) | AI-to-Morse Tactile Wearable | `VERIFIED_PRIMARY_SOURCE` | *Bioengineering* 12(3):253 | GRID Corpus lipread-to-Morse model; no human learning trial |
| *Touch to Speak* (Aug 2025) | Tactile Pronunciation | `VERIFIED_PRIMARY_SOURCE` | *Technologies* 13(8):345 | Real-time vibrotactile phoneme articulation feedback |
| Lahtinen (2008) / Volpato (2024) / Holt, Palmer, & Lahtinen (2025/2026) | SHC & Haptemes | `VERIFIED_PRIMARY_SOURCE` | ISBN `979-12-5742-007-9` | Compositional touch grammar (*haptemes* / *haptices*) |
| `"HapticCap EMNLP 2025"` (prior shorthand) | Haptics / NLP | `QUARANTINED_UNVERIFIED` | None verified 2026-12-14 | Removed from verified claims pending exact ACL/DOI/arXiv record |
| Croney & Boysen (2021) | Porcine Cognition / ACI | `VERIFIED_PRIMARY_SOURCE` | *Front. Psychol.* 12:631755 | Pigs (*N=4*) acquire joystick video task; recommends touchscreens |
| Briefer et al. (2022) | Pig Bioacoustics | `VERIFIED_PRIMARY_SOURCE` | [doi:10.1038/s41598-022-07174-8](https://doi.org/10.1038/s41598-022-07174-8) | Neural network: 91.5% valence, 81.5% context; distinct tasks, not external validation |
| Lefèvre, Sypherd, & Briefer (2025) | Cross-Species Bioacoustics | `VERIFIED_PRIMARY_SOURCE` | [doi:10.1016/j.isci.2025.111834](https://doi.org/10.1016/j.isci.2025.111834) | Pooled XGBoost: 89.49% accuracy, 83.90% balanced accuracy; not syntax or HapticSign efficacy |
| *Shared Acoustic Perceptual Structure* (Jul 2026) | Human–Pig Perception | `VERIFIED_PRIMARY_SOURCE` | `bioRxiv 10.64898/2026.07.06.736900v1` | 45.2% within-context recovery; probabilistic caution |
| *AI and Ethics* (Aug 2025) / Damianos | Interspecies AI Ethics | `VERIFIED_PRIMARY_SOURCE` | *AI & Ethics* 5:6379–6391 | Mandates animal welfare, opt-out consent, anti-anthropomorphism |
| UnDaoDu (Jun 7 & Jun 26, 2023) | Founder Provenance | `HISTORICAL_2023_ORIGINAL` | Jun 7, 2023 podcast & Jun 26, 2023 EN/FR LinkedIn EDUIT publication | Preserved provenance (EDUIT kept distinct); intent != empirical proof |
