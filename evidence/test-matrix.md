# LedgerLock Test Evidence Matrix

## Team integration review

[GitHub Actions run 116](https://github.com/vkeerthisetty/LedgerLock/actions/runs/52776170836) passed foundation checks and Floci integration on 302b9d0. Chrome passed the combined walkthrough in desktop and mobile layouts for both live and mock dashboards. The walkthrough exercised the disposable server session. Docker was unavailable locally. Simultaneous writes, a Floci container restart and hosted IAM enforcement require additional evidence.

Baseline 2192de3 with runtime 08379fb, architecture bca6d2d (includes 5389c22), IAM be48475 and security cccf579. The combined local pytest run passed 46 tests with three opt-in skips. Reproduce with `python -m pytest -q`. The demo permission cases in tests/test_demo_session.py cover incorrect login, visitor write denial, independent sessions, admin edits and denial after logout. IAM checks inspect configuration. Floci execution is tracked separately by CI.

## Guided walkthrough — local working copy based on 6e68aa1

Headless Chrome exercised mock and live FastAPI pages at 1366×900 and 390×844. Each run used the local demo API, verified five records, rejected incorrect credentials, signed in, changed the amount, deleted a middle record, swapped two records, deleted the last record, reset and signed out. Local pytest recorded 38 passes and two skips. The captures below use local live mode.

| Result | Desktop | Mobile |
|---|---|---|
| Original | [Valid](1366-verify.png) | [Valid](390-verify.png) |
| Amount changed | [Mismatch](1366-edit.png) | [Mismatch](390-edit.png) |
| Missing record | [Gap](1366-delete.png) | [Gap](390-delete.png) |
| Reordered records | [Order](1366-swap.png) | [Order](390-swap.png) |
| Last record removed | [Ending](1366-end.png) | [Ending](390-end.png) |
| Restored | [Reset](1366-reset.png) | [Reset](390-reset.png) |

- Evidence date: 28 November 2026
- Tested source baseline: Floci integration revision based on parent `a0e9cdc`
- Environment: Python 3.12.14 on Windows; Render public deployment; Floci-GCP 0.13.0
- Evidence owner: Keerthi, Project Coordinator
- Data classification: synthetic demonstration records only

| ID | Test | Status | Evidence | Limitation / next action |
|---|---|---|---|---|
| T01 | Untouched chain verifies | PASS | `evidence/T01/verification-output.txt` | Available in-memory chain |
| T02 | Changed event is detected | PASS | `evidence/T02/verification-output.txt` | Controlled disposable copy |
| T03 | Missing or reordered event is detected | PASS | `evidence/T03/verification-output.txt` | Local removal and reversal cases |
| T04 | Private-key material is absent | PASS | `evidence/T04/key-material-scan.txt`; `evidence/floci/integration-output.txt` | Floci KMS keeps the private key inside the local emulator; real GCP not inspected |
| T05 | Report distinguishes tamper evidence from immutability | PASS | `evidence/T05/claim-boundary.md` | Cloud durability remains pending |
| T06 | Controlled unexpected error is safe and logged | PASS | `evidence/T06/verification-output.txt` | Local handler/log only |
| T07 | Source, output and local logs contain no observed secrets | PASS WITH LIMITATIONS | `evidence/T07/repository-scan.txt`; `evidence/floci/integration-output.txt` | Floci Logging write/read verified; real GCP retention and access not inspected |
| T08 | Complete implemented test set is reproducible | PASS FOR IMPLEMENTED SCOPE | `evidence/T08/regression-output.txt`; `evidence/floci/integration-output.txt` | Cloud Run runtime, IAM enforcement and real GCP excluded |
| IAM-01 | Least-privilege IAM & Cloud Run deployment configuration | CONFIGURED / UNVERIFIED LIVE | `evidence/IAM-01/iam-cloudrun-verification.txt`; `infra/deploy_cloud_run.sh` | Static script/config verified only; runtime IAM enforcement requires authorised GCP project |

## Interpretation

PASS applies only to the stated scope and evidence. Local Floci-GCP tests establish Firestore persistence through a FastAPI restart, active KMS checkpoint signing/verification, checkpoint freshness, and sanitized runtime security-log write/read. They do not establish a real GCP deployment, Cloud Run runtime or IAM enforcement.
