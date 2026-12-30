# Project Board Status

## Workflow

Backlog → Ready → In progress → Review → Integration testing → Done

An item is Done only when its code, tests, documentation, evidence and review are complete.

## Current status - 28 November 2026

| Work item | Owner | State | Next action |
|---|---|---|---|
| Architecture, data flow and threat model | Jyoshitha | Integrated | Review deployment changes if the hosting configuration changes |
| Hash chain, API and checkpoint | Syed | Done for local and Floci scope | Firestore and KMS runtime integration merged and restart-tested |
| Floci-GCP setup and service verification | Keerthi | Done | Firestore, KMS and Logging round trip verified; CI automation added |
| IAM and Cloud Run review | Jaanvi | Static checks integrated | Runtime enforcement and deployment remain open |
| Safe errors, logging and data handling | Omar | Done for local scope | Review live IAM/logging later |
| Frontend, Render deployment and integration | Keerthi | Integrated locally | Confirm the deployed revision after CI |
| T01-T08 local evidence | Keerthi and owners | Done for implemented scope | Repeat after cloud integration |
| Assessment report and demo | Keerthi and team | Review | Timed rehearsal and final IAM/Cloud Run decision pending |

## Remaining acceptance gates

- Least-privilege IAM enforcement test.
- Cloud Run runtime test if required.
- Full regression on the final cloud revision.
- Final five-member demonstration rehearsal.
