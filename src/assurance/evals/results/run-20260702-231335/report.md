# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/admin-bulk-delete-cli
- **Model**: claude-sonnet-4-6
- **Skill version**: 8ac13d5
- **Timestamp**: 2026-07-02 23:20:19 UTC

## Verdict

- **Winner**: baseline

Strategy B is better calibrated to the actual risk of this project because it correctly identifies and tests the failure modes most likely to cause catastrophic real-world damage. Most critically, it names 'runaway filter' as a top failure mode — a valid but overly broad filter accidentally selecting thousands of accounts instead of dozens — and addresses it with two concrete defenses: a hard count threshold that gates on operator confirmation, and an explicit interactive confirmation prompt (requiring 'yes', not 'y'). Strategy A completely omits both of these. For a tool run by hand against live production data, the most likely catastrophe is not a subtle cascade bug but a filter typo causing mass unintended deletion; the human-facing safety guards are as important as test correctness, and B covers them. B also tests dry-run vs. live equivalence in the most direct and trustworthy way possible — seed two identical fixtures, run dry-run on one and live on the other, and assert the operation sets are identical and the dry-run fixture is untouched. This directly verifies the shared code path. B further tests atomicity (mid-transaction failure leaves zero partial state), idempotency (already-deleted IDs produce no error), and the operator audit log (important for GDPR/account-deletion-request compliance). These are all concrete, actionable, and calibrated to the actual failure modes the brief describes. Strategy A's property-based testing for cascade completeness (P4/P5) is more rigorous than B's integration-test approach for the same concern, and its three-level dry-run verification is thorough — but those advantages do not outweigh A's blindness to the runaway-filter risk, which is the most plausible path to a mass-delete incident.

## Weakness diagnosis — weaker arm (withskill)

Strategy A entirely misses the runaway filter failure mode — a valid but overly broad filter (e.g., all accounts by status) silently selecting far more accounts than intended. It also proposes no interactive confirmation gate before live deletion and no operator audit log, both of which are practically important for a tool that handles GDPR deletion requests and runs against live production. The requirement that 'implementing agents self-verify' and produce evidence artifacts in .evidence/ is heavy process for a small internal ops script and signals the document was calibrated to an AI-implementation workflow rather than to the actual risk profile. Seven property-based testing properties is likely more testing investment than the volatility and scope of the project warrant. SI-2 (reject bare invocation with no filter) is good, but it does not address the much more dangerous case of a valid filter that matches far too many accounts.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
