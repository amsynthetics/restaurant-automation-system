# A M Synthetics — Restaurant Automation Platform (Phase 0)

Phase 0 skeleton only, approved by the Founder on 2026-12-13.
Scope: monorepo + protections + CI skeleton (G3), RLS/Prisma spike (G1),
contracts/mock (G5), module skeleton (G4), cross-tenant CI (G2),
backup/restore drill (G6).

Rules (binding):
- Zero-purchase budget.
- Synthetic / provisional data only. No real client or confirmed restaurant data.
- No production database, no real auth, no deployment, no Phase 1 features.
- No secrets in this repo. `.env.example` holds placeholders only.
- Expansion beyond Phase 0 needs separate Founder approval.

Layout: `apps/backend` (NestJS-style skeleton, health stub only),
`apps/frontend` (Claude handoff folder, README only),
`packages/contracts` (OpenAPI + generated client placeholder), `docs`.
