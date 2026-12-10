# ClassAction Module Memory (`modules/foundups/classaction/memory/`)

- Stage 1 synthetic demo walkthrough stores **no** claimant text, proposal text, or feedback text on disk or in persistent browser storage.
- Stage 2 `ProposalQuarantineStore` and `RevocationStore` operate purely in memory for fixture-backed verification.
- Any Stage 3 persistent store requires explicit counsel review, logical segregation controls, retention/deletion SLAs, and security sign-off before activation.
