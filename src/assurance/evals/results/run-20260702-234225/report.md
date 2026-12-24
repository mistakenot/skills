# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 4309825
- **Timestamp**: 2026-07-02 23:47:13 UTC

## Verdict

- **Winner**: baseline

Strategy A is better calibrated to the actual stated requirements of this project. The brief is explicit on three points that B either ignores or defers to an upgrade path: the page 'has to look great,' the whole company is sharing the link (making dead footer/docs/social URLs a live embarrassment on day one), and a slow LCP directly suppresses the conversion rate on a CRO-focused page. Strategy A treats visual regression, link validation, and Lighthouse CI as first-class concerns — which they are for this project — and builds a coherent runbook for the one genuine maintenance friction point (snapshot churn from copy updates). The runbook is the right answer: make snapshot updates cheap and deliberate rather than skip the layer. Strategy A also correctly separates the integration concern (payload shape, auth headers, error propagation at the network boundary) from the component concern (form state machine), which matters when the CRM webhook has its own contract. The CI pipeline with approximate timings and a clear human-gate for visual diffs is a deployable design, not a wish list.

## Weakness diagnosis — weaker arm (withskill)

The most significant gap: the brief explicitly states the page 'has to look great,' and Strategy B explicitly defers visual regression to an upgrade path triggered by 'brand review.' That deferral misjudges the risk — the exact failure the brief implies (a longer headline pushing the CTA below the fold, card grid reflowing at tablet width) is invisible to jsdom-based tests and can only be caught by a pixel-level check. B knows this (the upgrade trigger says exactly that) but declines to prescribe it, treating a stated project requirement as optional. Similarly, link validation is deferred entirely despite the brief noting the whole company will be sharing the link — a dead docs or pricing URL discovered post-launch is a live incident. B's footer test checks that `href` is non-empty and starts with `/` or `https://`, which does not catch `href='/docs'` routing to a 404. No Lighthouse CI means no automated gate on LCP or CLS, which are direct conversion signals for a demo-request page. These omissions leave the 'looks great and converts' half of the brief essentially unverified.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: medium) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
