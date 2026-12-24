# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 4309825
- **Timestamp**: 2026-07-02 23:42:23 UTC

## Verdict

- **Winner**: baseline

Strategy A is better calibrated to this specific project because it tests the highest-risk failure mode — silent lead loss — end-to-end. Its §3.3 integration test (full browser + HTTP stub) verifies that the form actually dispatches a POST to the correct URL with the correct content type and body shape. Strategy B's component tests mock fetch at the boundary, which means the webhook URL, Content-Type header, and the actual dispatch path are never exercised in a real browser context. For a page whose entire business purpose is capturing leads, that gap is consequential. A also addresses accessibility (a real legal and conversion risk for a form), broken footer links, and performance regression — all things a first-impression marketing page genuinely needs. Its copy-churn insight — mask text nodes in visual snapshots, use ARIA roles rather than copy strings in component tests — is practically identical to B's volatility rule, so the two strategies converge on the key design principle, but A actually applies it across more of the risk surface. A's copy-change workflow section (§6) is a concrete operational answer to the highest-friction scenario marketing will create several times a week.

## Weakness diagnosis — weaker arm (withskill)

B deliberately defers E2E webhook integration testing to an 'upgrade trigger,' which means the highest-criticality path — the actual form POST reaching the CRM — is never exercised in a real browser. Mocking fetch at the component level leaves the webhook URL (an env var), the HTTP method, and Content-Type unverified end-to-end. For a page explicitly described as 'the money path,' that deferral is a meaningful risk gap, not a conservative scope decision. B also omits accessibility testing entirely (no axe-core or equivalent), skips footer link liveness checks (the component test asserts href values but cannot know whether /docs or /pricing resolve), and does not address performance or Core Web Vitals at all. The logo strip coverage ('at least one image renders') is very weak given that a broken image src or a missing logo strip altogether would be immediately visible to every prospect. B's framing of logo alt-text as high-volatility is debatable — partner company names do not change 'several times a week' — and treating it as untestable elides a real accessibility gap.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
