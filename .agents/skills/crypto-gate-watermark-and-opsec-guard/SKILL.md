---
name: crypto-gate-watermark-and-opsec-guard
description: Separate identity, authorization, SHA-256 integrity, Ed25519 signature checks, non-destructive deterrence watermarking, and supplemental OPSEC pattern screening.
---

# crypto-gate-watermark-and-opsec-guard

Governs cryptographic separation, gate boundary reuse, deterrence watermarking, and OPSEC screening for `classaction`.

## Contract Rules
1. Keep identity (`ClerkIntakePolicy`), authorization (`ClassActionGateAdapter`), content integrity (`sha256_digest`), and key-possession (`sign_ed25519` / `verify_ed25519`) strictly separated. SHA-256 and Ed25519 neither grant access nor prove licensure.
2. Never store private keys in source code, browser bundles, logs, or verification receipts.
3. Watermark records (`create_watermark_record`) are non-destructive deterrence metadata only: never mutate evidentiary text, never embed claimant identifiers, and never claim copy prevention, leaker proof, or screenshot survival.
4. Display the OPSEC warning: "Do not submit classified, controlled, privileged, or sensitive personal information."
5. Supplemental pattern screening (`screen_sensitive_patterns`) carries false positives and false negatives; passing establishes no classification or safety determination. Flagged content halts the flow (`halt_flow = True`). Describe connected storage as `logical_segregation`, never a physical air gap.
6. Reference implementation: `modules/foundups/classaction/src/crypto_watermark_opsec.py`.
