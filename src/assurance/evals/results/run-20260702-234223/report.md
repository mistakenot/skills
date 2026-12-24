# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 4309825
- **Timestamp**: 2026-07-02 23:47:54 UTC

## Verdict

- **Winner**: baseline

Strategy A is better calibrated to the actual risk profile of this specific project. The most consequential gap in Strategy B is the complete absence of real-browser (E2E) testing. For a static Next.js page deployed to a CDN, the gap between jsdom/happy-dom behavior and what a real browser renders is precisely where marketing-page regressions hide — layout collapses, Next.js hydration quirks, image loading failures, and modal interaction bugs all require a real browser to surface. Strategy A runs Playwright against the built static output, which is the actual artifact users receive. For this project, that layer is not optional. Strategy A also correctly identifies two surfaces that are genuinely high-value on a marketing page and are entirely absent from B: SEO and Open Graph meta tag assertions (a broken og:image silently destroys every social share on launch day) and a Lighthouse CI performance budget (LCP and CLS directly affect conversion rate, and the product screenshot plus logo images are live offenders). Both of these are low-maintenance, high-signal checks that pay rent immediately. Strategy A's visual regression policy — non-blocking report on PRs, blocking gate only for CSS/layout PRs — is exactly the right calibration given copy volatility. Strategy B's explicit 'no visual regression at launch' is defensible, but its reasoning (defer until copy stabilizes) ignores the fact that layout breaks from structural changes, not copy changes, are the actual visual regression risk. On the copy-volatility problem, both strategies reach the same correct decision (never assert on marketing strings, select by role/testid), so that does not differentiate them. Strategy A's data-testid convention table and MSW webhook contract type are practical artifacts that implementing engineers can act on immediately.

## Weakness diagnosis — weaker arm (withskill)

The most significant weakness is the absence of any E2E or real-browser test layer. A marketing page whose primary function is a form-to-CRM conversion flow, served as a static CDN build, needs at minimum a smoke test that the built artifact loads in a real browser and the form submits successfully against the test webhook. The jsdom/happy-dom component tests are valuable but do not substitute for this. Strategy B also omits SEO and Open Graph meta tag validation entirely, which is a meaningful miss for a marketing page where social sharing and search indexing are first-class concerns. There is no performance budget or Core Web Vitals gate; for a conversion-oriented landing page, a regressed LCP is a business problem, not just a technical one. The property-based testing for email validation is technically sound but slightly over-engineered for this scope — the three properties prescribed (idempotence, no false negatives on structurally valid, no false positives on no-@) are low-yield for the effort, and the seed-pinning and regression seed file infrastructure adds maintenance surface for a validator that is unlikely to change. The explicit 'no CRM webhook integration test' decision is defensible, but the rationale (third-party, needs credentials) doesn't acknowledge that an MSW-mocked integration test of the full form-to-webhook flow — which Strategy A covers in Layer 2 — is achievable without touching the real CRM.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
