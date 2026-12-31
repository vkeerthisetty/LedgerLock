# LedgerLock – Data Flow

## 1. Purpose

This document describes how audit-event data moves through LedgerLock and distinguishes the current implementation from the intended cloud architecture.

LedgerLock is designed to create a tamper-evident audit trail using canonical records, SHA-256 hashing, hash chaining and independently protected signed checkpoints.

The system contains three distinct data flows:

1. **Browser simulation:** disposable synthetic records and hashing maintained in the browser.
2. **FastAPI guided demo:** isolated, disposable per-visitor sessions with synthetic records and an unsigned reference checkpoint.
3. **Active ledger API:** backend-managed audit records, verification and checkpoint operations using the configured storage and signing adapters.

These flows have different storage locations, security boundaries and lifetimes. Their results must not be treated as interchangeable.

## 2. System Components

The intended system consists of:

1. Frontend – accepts user input and displays ledger information.
2. Backend API – validates requests and controls access to system operations.
3. Record Processor – creates canonical audit records.
4. Hashing Component – calculates SHA-256 hashes and links records.
5. Storage Adapter – stores and retrieves audit records.
6. Checkpoint Component – maintains trusted checkpoint information.
7. Signing Service – signs checkpoints using a protected signing key.
8. Verification Component – checks record and checkpoint integrity.
9. Security Logger – records relevant security events without exposing secrets.

The guided demo has a separate session-management component. It creates synthetic records, associates them with a visitor session and allows authorized demo administrators to demonstrate tampering.

The guided demo's reference checkpoint is an in-memory comparison against the original demo state. It is not a cryptographically signed checkpoint.

The browser simulation is separate from the FastAPI guided demo and active ledger API.

The complete cloud architecture remains a target design until deployment and integration evidence confirms it.

## 3. Deployment and Environment Boundaries

### 3.1 Local Development

The repository supports local execution using:

`uvicorn app.main:app --reload`

The application defaults to:

`LEDGERLOCK_API_MODE=mock`

The dashboard uses the API mode setting to select its frontend behaviour.

Two distinct frontend behaviours must be understood:

- Browser mock mode uses disposable browser-side synthetic data and hashing.
- API-backed mode communicates with FastAPI endpoints.

The FastAPI application configures its storage and signing adapters according to environment configuration. In the supplied configuration, cloud services are disabled by default.

The API-backed routes include:

- `GET /api/health`
- `POST /api/events`
- `GET /api/ledger`
- `POST /api/verify`
- `POST /api/checkpoints`

The guided demo uses a separate route group:

- `POST /api/demo/start`
- `GET /api/demo/ledger`
- `POST /api/demo/login`
- `POST /api/demo/logout`
- `PATCH /api/demo/records/{sequence}`
- `DELETE /api/demo/records/{sequence}`
- `POST /api/demo/swap`
- `POST /api/demo/verify`
- `POST /api/demo/reset`

The active ledger API and guided demo must not be confused.

The `LEDGERLOCK_API_MODE=live` setting selects API-backed frontend behaviour. It does not independently activate live cloud integrations.

`USE_CLOUD_SERVICES=false` is configured in the supplied Render configuration. The existence of cloud adapters does not establish that they are active.

### 3.2 Browser Simulation

Browser mock mode is a self-contained demonstration path.

Its flow is:

1. The user interacts with the frontend.
2. The browser creates or updates synthetic records.
3. The browser performs the simulation's hashing and verification.
4. The frontend displays the resulting ledger and verification status.

The browser simulation does not establish backend ledger persistence, Firestore storage, Cloud KMS signing or Cloud Logging integration.

Browser-side records are not authoritative backend records.

The browser must never receive private signing keys or directly access Firestore or Cloud KMS.

### 3.3 FastAPI Guided Demo

The guided demo is a separate FastAPI-backed demonstration path.

Its flow is:

1. A visitor starts a demo.
2. The backend creates five synthetic audit records.
3. The backend stores the demo state in an isolated server-side session.
4. The visitor views and verifies their own demo ledger.
5. The visitor may authenticate as a demo administrator using the configured demo credentials.
6. The demo administrator may edit, delete, swap or reset records within that session.
7. The verification endpoint checks the current hash chain and compares the final state with the original reference checkpoint.

The session uses a server-generated random token stored in an HTTP-only cookie. The cookie is configured with `SameSite=Strict`, a path scoped to `/api/demo`, and `Secure` when the request uses HTTPS.

Successful login and logout rotate the session token.

The current session store is an in-memory process-level dictionary. Consequently:

- Sessions are lost when the application process restarts.
- Sessions are not automatically shared between multiple workers or instances.
- Session state is not durable storage.
- Concurrent modifications require further testing.

Demo administrators can modify only their own session's records. These operations intentionally preserve stored hashes so that verification can demonstrate integrity failures.

The guided demo's reference checkpoint is not signed and is not equivalent to the active ledger API's cryptographic checkpoint mechanism.

### 3.4 Floci Verification

Floci-GCP is used as a local emulator environment for testing LedgerLock's cloud integration adapters.

The following integration tests have successfully passed:

- `tests/test_floci_integration.py` — verifies Firestore record storage and retrieval, checkpoint persistence and recovery, Cloud KMS signing and verification, and Cloud Logging submission and retrieval.
- `tests/test_floci_runtime_api.py` — verifies cloud-mode FastAPI event creation, sequential record allocation, checkpoint authorization and verification, persistence across API process restarts, stale checkpoint detection, and security-log filtering.

**Verification results:**

- Firestore integration: Passed.
- Checkpoint persistence: Passed.
- Cloud KMS signing and verification: Passed.
- Cloud Logging submission and retrieval: Passed.
- FastAPI cloud-mode runtime integration: Passed.

These results demonstrate successful integration with the local Floci-GCP emulator for the operations covered by the executed tests.

The verification results must be associated with the exact source revision, test commands and environment used.

Floci verification does not establish production Google Cloud deployment, production IAM configuration or production operational readiness.

The relationship between the Floci environment and Render deployment must be documented separately.

### 3.5 Render Deployment

The repository contains a `render.yaml` configuration.

The configuration specifies:

- Python runtime.
- `uvicorn app.main:app` as the start command.
- `/api/health` as the health-check path.
- `LEDGERLOCK_API_MODE=live`.
- `USE_CLOUD_SERVICES=false`.
- A configured deployment branch of `main`.

In this configuration, `live` refers to API-backed frontend behaviour, not live Firestore, Cloud KMS or Cloud Logging integration.

The active backend configuration must be checked against the deployed environment before making claims about its storage lifetime or signing mechanism.

The supplied configuration disables cloud services. The application therefore must not be presented as using production Firestore or Cloud KMS solely because the adapters exist.

The actual deployed source revision, deployment health and runtime behaviour must be independently verified.

### 3.6 Cloud Run Deployment

The repository contains a Cloud Run deployment script.

The script configures a Cloud Run service account and proposes IAM permissions for Firestore, Cloud KMS and Cloud Logging before deployment.

However, the script does not establish complete cloud readiness. Firestore provisioning, KMS key configuration, API enablement, runtime environment configuration and application adapter wiring require further work and verification.

The configured Cloud Run deployment uses `--no-allow-unauthenticated`. The frontend and API authentication design must account for this restriction.

Cloud Run must remain labelled prepared or unverified until a successful deployment and integration evidence are available.

## 4. Audit Event Submission

A user submits an audit event through the frontend.

The intended event fields are:

- `event_type`
- `actor_id`
- `action`
- `resource_id`
- `outcome`

Only synthetic identities and test data are permitted during demonstrations and testing.

In API-backed mode, the browser communicates with the FastAPI backend.

The browser must never access Firestore or Cloud KMS directly.

Browser mock mode is a separate demonstration path and does not establish backend ledger persistence or cloud integration.

The guided demo creates its own synthetic records and does not depend on the active ledger API's event-submission flow.

## 5. Backend Validation

The FastAPI backend receives active ledger event submissions and validates the submitted fields.

The current event input model uses constrained event types and outcomes, validates relevant string fields and rejects unexpected extra fields.

The backend generates authoritative metadata, including:

- Record ID
- Timestamp
- Sequence number
- Request ID
- Previous hash
- Current hash

The sequence number and hash are generated by the configured ledger implementation.

The current local in-memory implementation uses process-local sequence allocation. It is not a concurrency-safe distributed sequence allocator for multiple application instances.

The guided demo uses a separate session-specific record set. Its records are synthetic and are not the active ledger's authoritative records.

Authentication and authorization must be reviewed separately. The existence of an API route or an administrative token check does not establish complete role-based access control across all operations.

## 6. Canonical Record Creation

The backend converts an active ledger event into a deterministic representation before hashing.

The current ledger implementation uses canonical JSON serialization with sorted keys and compact separators for hash calculation.

Canonicalization ensures consistent representation of the data being hashed.

The implementation and API contract should remain aligned on:

- Field ordering
- Timestamp format
- Character encoding
- Number representation
- Handling of missing and optional fields

Changes to canonical serialization must be tested because they can affect existing record hashes and verification results.

## 7. Hash Generation and Chaining

The backend calculates a SHA-256 hash for each canonical record.

Each record is linked to the previous record through its previous-hash field.

Conceptually:

`Current Hash = SHA-256(Canonical Record Data Including Previous Hash)`

The first record uses a defined initial previous-hash value.

The active `AuditLedger` implementation verifies sequence ordering, previous-hash relationships and recalculated hashes.

The guided demo also verifies its synthetic record chain. Its edit, delete and swap operations intentionally preserve the original stored hashes to demonstrate tampering detection.

Hash chaining alone does not prevent an attacker with sufficient storage access from rewriting an entire chain and recalculating its hashes.

A separately protected checkpoint is required to provide a trusted reference to a previously established chain state.

## 8. Record Storage

The active FastAPI runtime selects its storage implementation through application configuration.

The supplied default local configuration uses `LocalLedgerStorage()`.

Its behaviour is:

- Ledger records are maintained in an in-memory `AuditLedger`.
- Ledger records are lost when the application process restarts.
- Checkpoints are maintained in memory and can optionally be persisted to a local JSON file using `LEDGERLOCK_LOCAL_CHECKPOINT_PATH`.
- Checkpoint persistence does not make ledger records durable.
- The current local sequence allocation is process-local and is not a distributed sequence allocator for multiple application instances.

## 9. Trusted Checkpoint

A checkpoint records a trusted state of the active ledger.

It should identify the checkpointed chain state through information such as:

- Latest sequence number
- Chain-head hash
- Checkpoint metadata
- Signing key version or identifier

The current active API checkpoint implementation uses HMAC-SHA256 with a configured local secret.

This local checkpoint mechanism is not Cloud KMS evidence.

When cloud services are enabled, the application selects the configured KMS signing adapter. Floci integration tests are intended to exercise this path locally.

The guided demo does not create a cryptographically signed checkpoint. Its reference checkpoint is based on the original demo record state held in memory.

The intended cloud implementation must:

- Restrict checkpoint creation to separately authorized operations.
- Use Cloud KMS for signing.
- Keep private signing keys non-exportable.
- Retrieve the appropriate public key for verification.
- Protect signing and verification permissions.
- Maintain a verifiable relationship between checkpoint metadata and the stored chain state.

The checkpoint administrator must remain distinct from the demo administrator.

The active checkpoint endpoint currently checks a configured `X-Admin-Token`. This shared-token check must not be represented as a complete production identity or role-management system.

The private signing key must never be exposed to the browser, included in records or committed to the repository.

## 10. Verification Process

The active API supports hash-chain verification using the configured ledger implementation.

The intended complete cloud verification process should check:

1. Record sequence integrity.
2. Previous-hash relationships.
3. Recalculated record hashes.
4. The latest chain state against the trusted checkpoint.
5. Checkpoint signature validity using the appropriate verification key.

The current local HMAC checkpoint can be verified when its configured secret is available.

The Floci integration workflow is intended to exercise public-key verification through FastAPI.

The guided demo has a separate verification flow:

1. Verify the current synthetic record chain.
2. Compare the current final sequence and hash with the original reference state.
3. Report chain integrity and reference-checkpoint status separately.

For example, deleting the final demo record may leave the remaining chain internally valid while the original reference comparison detects that the expected ending is missing.

An edit or swap may invalidate the current hash chain. The original reference checkpoint remains unchanged because it represents the initial demo state, allowing verification to compare the modified ledger against that original state.

This distinction demonstrates why chain verification and checkpoint verification are separate checks.

The verification process does not prove that an event was truthful when it was originally created.

## 11. Verification Result

The backend returns a verification result to the frontend.

The result communicates:

- Whether hash-chain verification passed.
- Number of records checked, where provided.
- Failed sequence number or position, if applicable.
- Expected and observed sequence information, where applicable.
- Checkpoint verification status.
- A safe explanatory message.

The active API distinguishes hash-chain verification from checkpoint verification.

The guided demo separately reports its chain result and unsigned reference-checkpoint comparison.

A successful local HMAC checkpoint verification must not be described as successful Cloud KMS verification.

A successful demo reference comparison must not be described as cryptographic signature verification.

Sensitive data, private keys, credentials and internal stack traces must not be exposed.

## 12. Trust Boundaries

### 12.1 Browser to Backend

All browser input is untrusted and must be validated by the backend.

The browser must not access Firestore or Cloud KMS directly.

The backend must enforce authentication and authorization before protected operations are performed.

Browser simulation data is not authoritative backend ledger data.

### 12.2 Visitor to Guided Demo Session

Each guided demo visitor must operate on an isolated server-side session.

The session token identifies the visitor's demo state.

A visitor must not be able to view or modify another visitor's records by changing request data or sequence numbers.

Demo administrator privileges apply only to the associated session.

Session expiration, token rotation and unauthorized access must be tested.

The current in-memory session implementation does not establish shared session state across multiple workers or durable session persistence.

### 12.3 Backend to Storage

Only authorized backend operations should access ledger storage.

The cloud implementation must use appropriately restricted Firestore permissions and concurrency-safe record creation.

The guided demo session store and active ledger storage must remain separate.

### 12.4 Backend to Signing Service

Signing operations must be restricted to authorized backend identities.

Cloud KMS must protect non-exportable private signing keys. The backend must not receive private key material.

Demo administrator permissions must not grant checkpoint-signing authority.

### 12.5 Backend to Logging

The application supports local sanitized Python security logging and a configurable cloud logging adapter.

When cloud services are disabled, security events are written to a local JSON Lines file. When cloud services are enabled, sanitized and allowlisted events are sent to the configured Floci endpoint, if provided, or to Google Cloud Logging otherwise.

Logs must use allowlisted and sanitized fields. Credentials, private keys, tokens and unnecessary complete event payloads must not be logged.

The Floci integration tests verify the endpoint-based logging path in a local test environment; they do not establish a production Google Cloud Logging deployment.

### 12.6 Deployment Boundaries

Local development, Floci verification, Render deployment and Cloud Run deployment must be treated as separate environments or processes.

Evidence from one environment must not automatically be used to claim functionality in another.

## 13. Implementation Status and Limitations

The repository currently provides a dashboard, browser mock mode, an API-backed FastAPI implementation and an isolated guided demo.

The active ledger API includes:

- `GET /api/health`
- `POST /api/events`
- `GET /api/ledger`
- `POST /api/verify`
- `POST /api/checkpoints`

The guided demo includes:

- `POST /api/demo/start`
- `GET /api/demo/ledger`
- `POST /api/demo/login`
- `POST /api/demo/logout`
- `PATCH /api/demo/records/{sequence}`
- `DELETE /api/demo/records/{sequence}`
- `POST /api/demo/swap`
- `POST /api/demo/verify`
- `POST /api/demo/reset`

The active ledger uses the configured storage adapter and server-generated sequence numbers and SHA-256 hashes.

The supplied default local configuration uses an in-memory ledger and local HMAC-SHA256 checkpoint signing.

The guided demo uses in-memory per-visitor sessions, synthetic records and an unsigned reference checkpoint. It is intentionally separate from the active ledger checkpoint mechanism.

The Floci integration workflow is intended to exercise Firestore, KMS and Logging adapters locally. Claims about successful integration must be supported by test evidence for the exact revision.

The `LEDGERLOCK_API_MODE` setting selects frontend mock or API-backed behaviour. It does not independently activate cloud integrations.

The Render configuration specifies API-backed frontend behaviour while setting `USE_CLOUD_SERVICES=false`.

Cloud Run deployment configuration exists, but complete cloud provisioning, runtime integration and deployment verification remain outstanding.

The guided demo's process-local session dictionary is not durable and is not shared automatically across multiple workers or instances. Concurrent session modifications also require further testing.

Run `scripts/run_floci_integration.ps1` with Docker for the documented local Floci verification workflow, subject to the script's current requirements and successful execution.

All implementation and deployment claims must be supported by evidence for the exact source revision and environment being assessed.

## 14. Conclusion

LedgerLock is designed to provide tamper evidence for stored audit records by combining deterministic record creation, server-generated sequence numbers, SHA-256 hash chaining and independently protected signed checkpoints.

The browser simulation, FastAPI guided demo and active ledger API are separate data flows with different storage and verification properties.

The guided demo demonstrates isolated visitor sessions, controlled tampering and the difference between chain integrity and comparison against an original reference state. Its reference checkpoint is not cryptographically signed.

The supplied Render configuration uses API-backed frontend behaviour with cloud services disabled. The local Floci workflow provides integration evidence only for the operations successfully tested there.

The browser must never directly access Firestore or Cloud KMS. The backend remains the authoritative control point for validation, record creation, storage access, checkpoint operations and verification.

Only synthetic records are permitted in demonstrations and test evidence.

Deployment and verification claims must always match the evidence collected for the corresponding environment.
