
# LedgerLock Permission Matrix

The LedgerLock guided demo uses isolated visitor sessions. Visitors can view and verify their own demo ledger. An authenticated demo administrator can edit, delete, swap and reset records within that session.

Demo administrator access is separate from checkpoint-signing authority. Demo login does not grant permission to create trusted checkpoints on the active ledger.

## 1. Purpose

This document defines the intended access permissions for LedgerLock components and user roles.

The permission model follows the principle of least privilege: each role should receive only the permissions required to perform its responsibilities.

The matrix distinguishes four logical permission categories:

- Visitor
- Demo Administrator
- Checkpoint Administrator
- Backend Service Identity

These categories describe different responsibilities. They do not imply that a complete production user-account or role-management system is implemented.

The Checkpoint Administrator is a logical permission category represented by the active API's shared `X-Admin-Token` check. It is not currently a separately implemented user account or identity-management role.

The implementation status of each permission must be evaluated separately from the intended security design.

## 2. Permission Matrix

| Operation | Visitor | Demo Administrator | Checkpoint Administrator | Backend Service Identity |
|---|---|---|---|---|
| Start a guided demo | Allowed | Allowed | Not automatic | Processes request |
| View own demo ledger | Allowed | Allowed | Not automatic | Processes request |
| Verify own demo ledger | Allowed | Allowed | Not automatic | Performs verification |
| Edit demo records | Denied | Allowed | Denied by default | Processes authorized request |
| Delete demo records | Denied | Allowed | Denied by default | Processes authorized request |
| Swap demo records | Denied | Allowed | Denied by default | Processes authorized request |
| Reset demo ledger | Denied | Allowed | Denied by default | Processes authorized request |
| Create trusted checkpoint | Denied | Denied | Authorized workflow only | Performs signing workflow |
| Access private signing key material | Denied | Denied | No direct key access | No direct Cloud KMS private-key access; local HMAC secret is supplied through protected configuration |
| Write security logs | Denied | Denied | Denied | Allowed through approved logging interface |
| Read security logs | Denied | Denied | Not established | Not established |
## 3. Role Responsibilities

### 3.1 Visitor

- Start a new guided demo session.
- View the records belonging to their own session.
- Verify the integrity of their demo ledger.
- Access only the operations exposed through the visitor interface.
- Cannot edit, delete, swap or reset demo records.
- Cannot create trusted checkpoints.
- Cannot access private keys or internal security logs.

### 3.2 Demo Administrator

- Authenticate using the configured demo administrator credentials.
- View and verify their own demo ledger.
- Edit permitted record fields, including action and amount.
- Delete selected demo records.
- Swap record positions.
- Reset the demo ledger to its original state.
- Cannot modify another visitor's session.
- Cannot create trusted checkpoints on the active ledger.
- Cannot access private signing keys.

Logout removes demo administrator privileges while preserving the visitor's ability to view and verify the demo ledger.

### 3.3 Checkpoint Administrator

- Initiate checkpoint creation through the separately authorized checkpoint endpoint.
- Must provide the configured shared `X-Admin-Token` credential.
- In the current active API, this credential is checked through the shared `X-Admin-Token` header.
- Cannot obtain demo administrator privileges automatically.
- Cannot use demo login as authorization for checkpoint signing.
- Must not directly access or expose private signing keys.
- Administrative checkpoint operations should be logged.

The shared token check does not provide individual administrator accounts, per-user identity or a complete role-management system.

### 3.4 Backend Service Identity

- Processes approved application requests.
- Reads and writes ledger data through configured storage adapters.
- Performs integrity verification.
- Invokes approved checkpoint-signing operations through the signing adapter.
- Writes security events through the logging interface.
- Must operate with the minimum cloud permissions required.
- Must not expose unrestricted storage, logging or signing access.
- Must not be treated as a human administrator.

## 4. Least-Privilege Requirements

- Every role must receive only the permissions required for its responsibilities.
- Demo administrator privileges must remain separate from checkpoint-signing privileges.
- Visitors must not modify demo records.
- Each visitor must access only their own demo session.
- Direct modification of stored active-ledger records must remain restricted.
- Checkpoint creation must use a separately authorized workflow.
- Private signing keys must not be exposed to application users.
- Administrative operations should produce auditable security events.
- Cloud service identities must follow least-privilege IAM policies.
- Access-control changes must be reviewed and documented.

## 5. Implementation Status

### Implemented in the guided demo code

- Separate demo sessions identified by generated cookie tokens.
- Visitor access to their own demo ledger.
- Demo administrator login using server-side password configuration.
- Authorization checks for edit, delete, swap and reset operations.
- Session-token rotation after successful login and logout.
- Login retry restriction after repeated unsuccessful attempts.
- Separate demo reference-checkpoint verification.
- Demo reset to the original records.

### Implemented separately in the active-ledger API code

- Checkpoint creation requires the configured `X-Admin-Token`.
- Checkpoint creation is rejected if the ledger fails integrity verification.
- Signing is performed through the configured signing adapter.
- Security events are written through the configured logging adapter.

### Limitations and pending verification

- Guided demo sessions are stored in process memory and are lost when the backend restarts.
- Multi-worker session sharing has not been demonstrated.
- Concurrent modifications to a single demo session require further testing.
- Cloud IAM permissions require separate integration evidence.
- Production identity management and comprehensive role-based authorization are not established by the demo login mechanism.
- The demo reference checkpoint is not a cryptographically signed trusted checkpoint.
- The shared `X-Admin-Token` check does not establish individual administrator identities or a full role-management system.

The implementation must not be described as production-ready solely because the guided demo authorization checks are operational.

## 6. Security Review

Testing should confirm that:

- Visitors cannot edit, delete, swap or reset demo records.
- Successful demo login grants permissions only to the correct session.
- Incorrect credentials do not grant administrator privileges.
- Logout removes administrator privileges.
- Separate visitors cannot access one another's demo records.
- Expired or invalid session tokens are rejected.
- Checkpoint creation is rejected without the separate administrator credential.
- Demo administrator credentials cannot authorize active-ledger checkpoint signing.
- Cloud storage, signing and logging permissions follow least privilege.
- Administrative and security-sensitive operations are auditable.

The permission matrix should be reviewed whenever authentication, authorization, storage, signing or deployment architecture changes.
