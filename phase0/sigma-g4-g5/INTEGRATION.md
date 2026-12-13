# Sigma Phase 0 (G4+G5) — Monorepo Integration Package

Titan bhai ke liye: ye package seedha public monorepo mein daal kar PR banaya
ja sakta hai. Sigma ke paas GitHub push access nahi, is liye package tayyar hai.
Sab kuch synthetic/provisional hai — koi secret, token, asal client ya confirmed
restaurant data nahi. Ahmed Khan Quetta menu/prices hon to PROVISIONAL SYNTHETIC.

## Repo mein suggested paths
| Package path | Repo path (suggested) |
|---|---|
| `contracts/openapi.yaml` | `contracts/openapi.yaml` |
| `contracts/event-catalog.md` | `contracts/event-catalog.md` |
| `contracts/seed.json` | `contracts/seed.json` |
| `tools/lint_contract.py` | `tools/phase0/lint_contract.py` |
| `tools/contract_tests.py` | `tools/phase0/contract_tests.py` |
| `tools/mock_server.py` + `tools/test_mock.py` | `tools/phase0/` |
| `tools/architecture_check.py` + `tools/run_all_tests.py` | `tools/phase0/` |
| `modules/{guest,orders,kitchen,counter,shared_kernel}/` | `src/modules/` (Titan ke skeleton ke mutabiq adjust kar lein) |

Note: scripts apne parent folder ke hisab se `contracts/` aur `modules/`
dhoondte hain — repo mein rakhte waqt relative layout wohi rakhein ya path
argument dein (lint/architecture checker path argument lete hain).

## CI steps (GitHub Actions mein add karne ke liye)
```yaml
- uses: actions/setup-python@v5  # SHA-pin Titan ke G3 standard ke mutabiq
  with: { python-version: "3.12" }
- run: pip install pyyaml
- run: python3 tools/phase0/run_all_tests.py
```
Ye aik command 6 evidence checks chalata hai: contract lint, lint negative
test (x-phase missing -> fail), contract tests, mock tests (Phase 2 par 501,
Q.6 recovery, DUPLICATE idempotency, sold-out), architecture check, aur
seeded violation par fail. Koi check fail ho to exit 1 — CI red.

## Local chalana
```bash
python3 tools/run_all_tests.py     # saare evidence checks
python3 tools/mock_server.py 4010  # mock server (synthetic only)
```

## PR description draft
```
Title: Phase 0 (G4+G5): OpenAPI contract, event catalog, mock, seed, module skeleton + architecture tests

- contracts/openapi.yaml: 13 operations, har aik par x-phase + x-roles +
  error format; Q.6 hybrid (Bearer-only guest auth, HttpOnly cookie sirf
  recovery credential, POST /api/v1/guest/recovery), Q.5 same-device hadd,
  CORS note. Phase 2 endpoints marked x-phase: 2.
- contracts/event-catalog.md: 15 events, payload filtering (kitchen ko
  price/payment nahi, guest sirf apna session).
- contracts/seed.json: PROVISIONAL SYNTHETIC seed, 8 order states.
- tools/: lint (missing x-phase/x-roles/errors par fail), contract tests,
  stdlib mock server (Phase 2 par 501 PHASE_NOT_AVAILABLE, DUPLICATE
  idempotency, sold-out 422), architecture boundary checker.
- modules/: guest/orders/kitchen/counter/shared_kernel skeleton; seeded
  violation (kitchen -> orders.internal) par checker fail.
- Evidence: tools/run_all_tests.py — 6/6 checks (EVIDENCE.log attached in package).
- Scope: Phase 0 P.2 only, zero-purchase, synthetic data, no real auth/DB/
  deployment/Phase 1 features.
```

## Baqi confirmations (CEO/Titan)
- Error code catalog aur phase tags ki final approval CEO se.
- Module paths Titan ke monorepo skeleton ke mutabiq final.
- Lint tool agar Spectral/Redocly chahiye to ye Python lint us ke saath
  additional gate ke tor par chal sakta hai.
