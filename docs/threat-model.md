# LedgerLock – Threat Model

## 1. Purpose

This document identifies potential security threats to LedgerLock, the assets that require protection, possible attackers, trust boundaries and proposed mitigations.

It distinguishes local development, the guided demo, Floci verification and the active Render deployment.

The threat model describes risks to the intended system design. It does not claim that every mitigation has already been implemented or independently verified.

## 2. System Overview

LedgerLock is designed to maintain a tamper-evident audit trail.

It uses:

- Canonical audit records.
- SHA-256 hashing.
- Hash chaining.
- Trusted signed checkpoints.
- Backend-controlled storage operations.
- Integrity verification.
- Security logging.

The browser communicates with the backend API. It must not directly access protected storage or signing services.

The guided demo provides a separate demonstration environment with synthetic records and individual visitor sessions. Visitors can view and verify their records. An authenticated demo administrator can perform controlled modifications to demonstrate integrity failures.

Demo administrator permissions are separate from active-ledger checkpoint-signing authorization.

## 3. Assets to Protect

| Asset | Security importance |
|---|---|
| Audit records | Must retain integrity |
| Record sequence | Must preserve ordering |
| Record hashes | Must correctly represent records |
| Checkpoint data | Must be protected against unauthorized changes |
| Private signing key | Must remain confidential |
| Public verification key | Must remain trustworthy |
| Credentials and tokens | Must remain confidential |
| Demo session tokens | Must prevent unauthorized session access |
| Demo session records | Must remain isolated between visitors |
| Access permissions | Must prevent unauthorized operations |
| Security logs | Must not expose sensitive information |
| Deployment configuration | Must not expose secrets or weaken security |

## 4. Deployment and Verification Boundaries

### 4.1 Local Development

Local execution supports development and testing.

The current application defaults to mock mode. Synthetic browser preview behaviour must not be mistaken for live cryptographic verification.

The guided demo uses backend-managed sessions and synthetic records. These sessions are stored in process memory.

Local credentials and environment files must not be committed.

### 4.2 Floci Verification

Floci is used as a local emulator environment for testing LedgerLock's cloud integration adapters.

The following integration tests have successfully passed:

- `tests/test_floci_integration.py` — verifies Firestore record storage and retrieval, checkpoint persistence and recovery, Cloud KMS signing and verification, and Cloud Logging submission and retrieval.
- `tests/test_floci_runtime_api.py` — verifies cloud-mode FastAPI event creation, sequential record allocation, checkpoint authorization and verification, persistence across API process restarts, stale checkpoint detection, and security-log filtering.

These results demonstrate successful integration with the local Floci-GCP emulator for the operations covered by the executed tests.

Potential risks include:

- Testing a different source revision from the one deployed.
- Treating a successful test run as proof of production security.
- Reusing credentials or sensitive data across environments.
- Reporting untested cloud integrations as verified.

Mitigation:

- Record the source revision used for verification.
- Use synthetic test data.
- Record actual test commands and results.
- Keep verification claims limited to the tests performed.
- Confirm the exact Floci workflow with the integration owner.

Floci verification does not establish production Google Cloud deployment, production IAM configuration or production operational readiness.

### 4.3 Active Render Deployment

Render is identified by the team as the active application deployment.

Potential risks include:

- Incorrect API mode configuration.
- Exposure of secrets through environment configuration.
- Public access to operations that should require authorization.
- Unverified backend or cloud integration claims.
- Differences between the deployed revision and tested revision.
- Loss of in-memory data or sessions after process restarts.

Mitigation:

- Verify the deployed revision.
- Inspect deployment environment configuration without exposing secret values.
- Confirm the actual API mode and available routes.
- Restrict sensitive operations.
- Use synthetic records.
- Record deployment verification evidence.
- Document the storage and session persistence limitations.

An active Render deployment does not independently establish Firestore or KMS integration.

## 5. Trust Boundaries

### 5.1 Frontend Boundary

The frontend is outside the trusted backend environment.

All input received from the browser must be considered untrusted.

The browser must never access Firestore or Cloud KMS directly.

### 5.2 Backend Boundary

The backend validates requests and controls ledger operations.

It must enforce authentication and authorization and prevent unauthorized modifications.

The guided demo uses cookie-based session identification. Demo editing operations require an authenticated demo administrator session.

### 5.3 Demo Session Boundary

Each guided demo visitor receives a separate session token and a separate copy of the synthetic records.

The session token is stored in an HTTP-only cookie.

The current implementation stores sessions in a process-level in-memory dictionary. This provides isolation within the current single-process implementation but does not establish shared session storage across multiple backend workers.

### 5.4 Storage Boundary

The storage service contains audit records and checkpoint information.

Access must be restricted to authorized service identities.

The guided demo's disposable records and reference checkpoint must remain separate from the active-ledger storage and checkpoint.

### 5.5 Signing Boundary

The signing service protects the private key used to sign active-ledger checkpoints.

Only authorized backend operations should be permitted to request signatures.

The guided demo reference checkpoint is an unsigned comparison against the original demo records. It must not be represented as a cryptographically signed checkpoint.

### 5.6 Logging Boundary

Security logs must be protected against unauthorized access.

Only allowlisted, sanitized fields should be accepted. Complete event payloads and secret material must not be logged unnecessarily.

### 5.7 Deployment Boundary

Local development, Floci verification and Render deployment must have clearly documented responsibilities.

Credentials and test evidence must not be assumed to be interchangeable across environments.

## 6. Threat Actors

Potential threat actors include:

1. Unauthorized external users.
2. Malicious authenticated users.
3. Users submitting malformed or manipulated input.
4. Attackers who obtain compromised application credentials.
5. Insiders with excessive permissions.
6. Attackers attempting to modify stored audit records.
7. Attackers attempting to misuse checkpoint-signing operations.
8. Attackers attempting to steal or reuse demo session tokens.
9. Attackers attempting to interfere with concurrent backend operations.

## 7. Threat Identification and Mitigation

### T1 – Unauthorized Audit Event Submission

**Threat:**

An attacker submits unauthorized or malformed audit events.

**Impact:**

False or misleading audit records may be created.

**Mitigation:**

- Validate all input on the backend.
- Enforce authentication and authorization where required.
- Restrict allowed event types and field lengths.
- Reject invalid requests safely.

### T2 – Audit Record Modification

**Threat:**

An attacker modifies a previously stored audit record.

**Impact:**

The integrity of the audit trail may be compromised.

**Mitigation:**

- Recalculate record hashes during verification.
- Check previous-hash relationships.
- Compare the chain state with a trusted checkpoint.

### T3 – Record Deletion or Reordering

**Threat:**

An attacker deletes or reorders records.

**Impact:**

Sequence gaps or broken hash relationships may occur.

**Mitigation:**

- Assign server-controlled sequence numbers.
- Verify sequence continuity.
- Verify previous-hash relationships.
- Compare the chain against a trusted checkpoint.

In the guided demo, record deletion and swapping intentionally preserve the original stored sequence and hash values so that verification can demonstrate tampering.

Deleting the final demo record can leave the remaining hash chain valid while causing the original demo reference-checkpoint comparison to fail.

### T4 – Checkpoint Manipulation

**Threat:**

An attacker modifies or replaces checkpoint information.

**Impact:**

The system may lose its independent reference for verifying the ledger.

**Mitigation:**

- Sign active-ledger checkpoints using a protected signing key.
- Verify checkpoint signatures.
- Restrict checkpoint creation to authorized identities.
- Protect checkpoint storage and signing permissions independently.
- Keep the unsigned guided-demo reference checkpoint separate from trusted signed checkpoints.

### T5 – Private Key Exposure

**Threat:**

A private signing key is exposed through source code, logs, frontend assets or unauthorized access.

**Impact:**

An attacker may create fraudulent checkpoint signatures.

**Mitigation:**

- Keep private keys in a protected signing service.
- Apply least-privilege IAM permissions.
- Restrict KMS access to required signing and public-key retrieval operations.
- Never expose private keys to the browser.
- Never commit credentials or key material.

### T6 – Unauthorized Storage Access

**Threat:**

An attacker obtains excessive access to the ledger storage service.

**Impact:**

Audit records or checkpoint data may be read or modified without authorization.

**Mitigation:**

- Apply least-privilege Firestore permissions.
- Use dedicated service identities.
- Restrict storage permissions.
- Review access logs.

### T7 – Sensitive Information Exposure

**Threat:**

Sensitive information is exposed through error messages, logs or API responses.

**Impact:**

Attackers may obtain credentials, internal system information or unnecessary personal data.

**Mitigation:**

- Return safe error messages.
- Redact sensitive log fields.
- Accept only allowlisted logging fields.
- Never log secrets or private keys.
- Avoid exposing internal stack traces and paths.
- Avoid logging complete event payloads unnecessarily.
- Ensure session tokens and credentials are not included in logs.

### T8 – False Confidence in Mock Mode

**Threat:**

A user mistakes frontend mock mode for a working cryptographic or cloud-integrated system.

**Impact:**

The security capabilities of the project may be incorrectly represented.

**Mitigation:**

- Clearly label mock mode.
- Distinguish simulated behaviour from verified implementation.
- Require integration evidence before claiming live functionality.
- Clearly identify the guided demo reference checkpoint as unsigned.

### T9 – Deployment and Verification Confusion

**Threat:**

A successful verification run is incorrectly presented as proof that the active deployment is secure, or an active deployment is incorrectly presented as proof of completed verification.

**Impact:**

Release decisions may rely on incorrect assumptions about the deployed system.

**Mitigation:**

- Identify Floci verification and Render deployment separately.
- Record source revisions and test results.
- Verify the active deployment independently.
- Document the actual API mode.
- Keep unverified integrations labelled as unverified.

### T10 – Unauthorized Demo Session Access

**Threat:**

An attacker obtains, reuses or attempts to guess a visitor's demo session token.

**Impact:**

The attacker may access another visitor's demo records or inherit that visitor's demo administrator permissions.

**Mitigation:**

- Generate unpredictable session tokens using a cryptographically secure random generator.
- Store tokens in HTTP-only cookies.
- Use secure cookie transmission over HTTPS.
- Apply appropriate SameSite and cookie path restrictions.
- Rotate session tokens after successful login and logout.
- Reject expired or invalid sessions.
- Avoid exposing session tokens through logs or frontend scripts.
- Review session handling against cross-site request forgery risks.

### T11 – Unauthorized Demo Administration and Login Abuse

**Threat:**

An attacker attempts to gain demo administrator privileges through incorrect credentials, repeated login attempts or unauthorized administrative requests.

**Impact:**

The attacker may edit, delete, swap or reset another user's demo records.

**Mitigation:**

- Require server-side credential validation.
- Protect edit, delete, swap and reset routes with administrator authorization.
- Reject unauthorized operations.
- Apply login retry restrictions.
- Keep demo administrator credentials separate from checkpoint-signing credentials.
- Test authorization before login and after logout.
- Do not treat demo login as permission to create active-ledger checkpoints.

### T12 – Concurrent Demo Session Modification

**Threat:**

Multiple simultaneous requests modify the same demo session without appropriate synchronization.

**Impact:**

Records may be lost, overwritten or left in an inconsistent state. Verification results may not represent a consistent ledger snapshot.

**Mitigation:**

- Introduce appropriate per-session synchronization.
- Validate record state before modifying it.
- Make concurrent modifications safe and predictable.
- Test simultaneous edit, delete, swap and reset operations.
- Verify that concurrent requests do not produce inconsistent record sequences.

The current session implementation modifies in-memory records without an explicit per-session lock. Concurrent modification safety requires further testing and implementation.

### T13 – Demo Session Loss and Multi-Worker Inconsistency

**Threat:**

A backend restart, process replacement or request routed to another worker makes an existing demo session unavailable.

**Impact:**

Visitors may lose their demo progress or receive session-expiration errors even when their cookie has not reached its configured expiry.

**Mitigation:**

- Document the current in-memory session limitation.
- Test session behaviour after backend restart.
- Test requests across multiple workers.
- Consider shared session storage if multi-instance deployment is required.
- Ensure expired sessions are rejected safely.
- Do not claim durable session persistence until it is implemented and verified.

## 8. Important Security Limitations

Hash chaining alone does not make records immutable.

An attacker who can rewrite every record and recompute every hash may construct a different internally consistent chain.

An independently protected signed checkpoint helps detect changes to the checkpointed history.

A compromised event-producing application may also create false events before they are recorded. Hashing cannot prove that the original event was truthful.

The guided demo uses a separate reference comparison rather than a cryptographically signed checkpoint. Its purpose is to demonstrate the difference between hash-chain integrity and checking against an original reference.

The current guided demo session store is process-local and in memory. It does not provide durable sessions or automatic session sharing between backend workers.

Checkpoint frequency and protection of signing keys are important to the overall security design.

## 9. Security Assumptions

The design assumes:

1. Backend validation is correctly implemented.
2. Signing keys are protected.
3. The verification key used to validate signatures is trustworthy.
4. Storage access is appropriately restricted.
5. Checkpoints are protected independently from ordinary ledger modifications.
6. Test evidence uses synthetic data.
7. Cloud configuration and security permissions are reviewed.
8. Deployment evidence corresponds to the source revision being assessed.
9. Floci verification and Render deployment are not treated as interchangeable.
10. Demo session tokens remain confidential.
11. Session authorization is checked on every protected operation.
12. Concurrent session modifications are handled safely before claiming concurrency support.

These assumptions must be checked during implementation and testing.

## 10. Cloud Integration Threats and Risks

The following are target-architecture risks. Mitigations listed here are requirements, not claims that all controls are already implemented.

### Firestore

- Excessive IAM permissions could allow unauthorized reading, modification or deletion of ledger records.
- Concurrent API instances could allocate duplicate sequences or overwrite records if sequence allocation is not atomic.
- Replayed or modified records could undermine ledger integrity if verification and checkpoint consistency are not enforced.
- Compromised service credentials could expose synthetic test data and ledger operations.

**Required controls:** least-privilege service identities, transactional sequence allocation, integrity verification, controlled retention and audit logging.

### Cloud KMS

- Unauthorized signing permissions could allow forged checkpoints.
- Incorrect key versions or algorithms could cause verification failures or trust confusion.
- Key deletion, disabling or rotation could affect checkpoint verification.
- Local HMAC output could be incorrectly presented as Cloud KMS evidence.

**Required controls:** non-exportable private keys, restricted signing permissions, explicit key-version identification, public-key signature verification and auditable key operations. Keep local HMAC clearly separated from KMS.

### Cloud Logging

- Sensitive data could leak through logs.
- Log injection or forged events could mislead incident investigation.
- Excessive permissions could allow unauthorized log access or deletion.
- Logging outages or an unwired adapter could leave security events unavailable.
- Redaction rules may not detect every secret format.

**Required controls:** allowlisted and sanitized fields, restricted access, appropriate retention, delivery monitoring and tests using synthetic data.

### Deployment and Identity

- Cloud Run service identity may have excessive project-level permissions.
- A service deployed with unauthenticated access disabled will require an appropriate authenticated client flow; the browser must not be assumed to provide a Google identity token automatically.
- Render, Floci and Cloud Run configurations may differ and must be verified independently.
- Demo administrator authentication must not be confused with cloud service identity or checkpoint-signing authorization.
- The active API's shared `X-Admin-Token` check must not be represented as a complete production identity-management system.

**Required controls:** least-privilege IAM, explicit API authentication and authorization, and environment-specific deployment evidence.

### Current Implementation Limitations

- Guided demo sessions are stored in process memory.
- Sessions are not demonstrated to be shared between multiple backend workers.
- Concurrent modifications to a single demo session require further testing and synchronization.
- The Floci integration workflow exercises Firestore, KMS and Logging adapters locally for the operations covered by the executed tests.
- Runtime IAM, durable cloud deployment and concurrent writes still require separate evidence.

## 11. Conclusion

LedgerLock aims to detect unauthorized changes to stored audit records.

Its security depends on the combined use of hash chaining, trusted checkpoints, protected signing operations, backend authorization and reliable verification.

The guided demo additionally demonstrates session isolation, restricted administrative operations and tamper detection using synthetic records.

Local development, Floci verification and the active Render deployment must be assessed separately.

The system must be tested against the identified threats before release.