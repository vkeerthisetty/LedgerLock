
"""Disposable audit examples. Each browser holds an opaque session cookie."""

import os
import secrets
import time
from copy import deepcopy
from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

from app.ledger_core import AuditLedger, calculate_hash

demo_router = APIRouter(prefix="/api/demo")
COOKIE = "ledgerlock_demo"
TTL = 1800


@dataclass
class Session:
    original: list
    records: list
    expires: float
    admin: bool = False
    failures: int = 0
    retry_at: float = 0


sessions: dict[str, Session] = {}


def bind(request: Request, response: Response, session: Session):
    old_token = request.cookies.get(COOKIE)
    if old_token:
        sessions.pop(old_token, None)

    token = secrets.token_urlsafe(32)
    sessions[token] = session

    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/api/demo",
        max_age=TTL,
    )


async def current(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"

    token = request.cookies.get(COOKIE)
    session = sessions.get(token)

    if not session or session.expires <= time.monotonic():
        if token:
            sessions.pop(token, None)
        raise HTTPException(
            status_code=401,
            detail="Demo expired. Start a fresh demo.",
        )

    return session


async def admin(session: Session = Depends(current)):
    if not session.admin:
        raise HTTPException(
            status_code=403,
            detail="Sign in as demo admin first.",
        )

    return session


def snapshot(session: Session):
    return {
        "records": session.records,
        "admin": session.admin,
    }


@demo_router.post("/start")
async def start(request: Request, response: Response):
    # Remove expired sessions.
    for key, value in list(sessions.items()):
        if value.expires <= time.monotonic():
            sessions.pop(key, None)

    old_token = request.cookies.get(COOKIE)

    if len(sessions) >= 256 and old_token not in sessions:
        raise HTTPException(
            status_code=503,
            detail="Demo session limit reached.",
        )

    ledger = AuditLedger()

    actions = [
        "Signed in",
        "Opened invoice",
        "Requested payment",
        "Approved invoice",
        "Signed out",
    ]

    for action in actions:
        ledger.add_event(
            {
                "event_type": "DEMO",
                "actor_id": "demo-01",
                "action": action,
                "resource_id": "invoice-42",
                "outcome": "SUCCESS",
            }
        )

    records = ledger.get_records()

    # Add a synthetic amount and rebuild the hash chain.
    for index, record in enumerate(records):
        if index == 2:
            record["amount"] = 500

        if index == 0:
            record["previous_hash"] = "0" * 64
        else:
            record["previous_hash"] = records[index - 1]["current_hash"]

        record["current_hash"] = calculate_hash(record)

    session = Session(
        original=deepcopy(records),
        records=deepcopy(records),
        expires=time.monotonic() + TTL,
    )

    bind(request, response, session)

    response.headers["Cache-Control"] = "no-store"

    return snapshot(session)


@demo_router.get("/ledger")
async def ledger_view(session: Session = Depends(current)):
    return snapshot(session)


class Login(BaseModel):
    username: str
    password: SecretStr


@demo_router.post("/login")
async def login(
    body: Login,
    request: Request,
    response: Response,
    session: Session = Depends(current),
):
    password = os.getenv("LEDGERLOCK_DEMO_PASSWORD")

    if not password:
        raise HTTPException(
            status_code=503,
            detail="Demo login needs server configuration.",
        )

    if time.monotonic() < session.retry_at:
        raise HTTPException(
            status_code=429,
            detail="Wait one minute before trying again.",
        )

    supplied_password = body.password.get_secret_value()

    valid = (
        body.username == "admin"
        and secrets.compare_digest(
            supplied_password.encode(),
            password.encode(),
        )
    )

    if not valid:
        session.failures += 1

        if session.failures >= 5:
            session.retry_at = time.monotonic() + 60

        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password.",
        )

    session.admin = True
    session.failures = 0
    session.retry_at = 0

    # Rotate the session token after successful login.
    bind(request, response, session)

    return snapshot(session)


@demo_router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    session: Session = Depends(current),
):
    session.admin = False
    session.failures = 0
    session.retry_at = 0

    # Rotate the session token after logout.
    bind(request, response, session)

    return snapshot(session)


class Edit(BaseModel):
    action: str | None = Field(
        default=None,
        min_length=1,
        max_length=80,
    )

    amount: int | None = Field(
        default=None,
        strict=True,
        ge=0,
        le=999999999,
    )


def position(session: Session, sequence: int):
    for index, record in enumerate(session.records):
        if record["sequence"] == sequence:
            return index

    raise HTTPException(
        status_code=404,
        detail="Record missing. Reset the demo.",
    )


@demo_router.patch("/records/{sequence}")
async def edit(
    sequence: int,
    body: Edit,
    session: Session = Depends(admin),
):
    if body.action is None and body.amount is None:
        raise HTTPException(
            status_code=422,
            detail="Provide an action or amount to update.",
        )

    record = session.records[position(session, sequence)]

    if body.action is not None:
        if not body.action.strip():
            raise HTTPException(
                status_code=422,
                detail="Enter a valid action.",
            )

        record["action"] = body.action.strip()

    if body.amount is not None:
        record["amount"] = body.amount

    # Do not recalculate the hash.
    # The unchanged hash allows verification to detect tampering.

    return snapshot(session)


@demo_router.delete("/records/{sequence}")
async def remove(
    sequence: int,
    session: Session = Depends(admin),
):
    index = position(session, sequence)
    session.records.pop(index)

    # Preserve the original sequence numbers of remaining records.
    return snapshot(session)


class Swap(BaseModel):
    first_sequence: int
    second_sequence: int


@demo_router.post("/swap")
async def swap(
    body: Swap,
    session: Session = Depends(admin),
):
    if body.first_sequence == body.second_sequence:
        raise HTTPException(
            status_code=422,
            detail="Choose two different records.",
        )

    first = position(session, body.first_sequence)
    second = position(session, body.second_sequence)

    session.records[first], session.records[second] = (
        session.records[second],
        session.records[first],
    )

    return snapshot(session)


@demo_router.post("/reset")
async def reset(session: Session = Depends(admin)):
    session.records = deepcopy(session.original)

    return snapshot(session)



@demo_router.post("/verify")
async def verify(session: Session = Depends(current)):
    rows = session.records
    original = session.original

    result = AuditLedger.verify_records(rows)

    chain_valid = bool(result.get("valid", False))
    chain_message = result.get("message", "Verification completed.")

    failed_position = None
    expected_sequence = None
    observed_sequence = None

    if not chain_valid:
        # checked_records is already a 1-based position
        failed_position = result.get("checked_records", 1)
        expected_sequence = failed_position

        if 1 <= failed_position <= len(rows):
            record = rows[failed_position - 1]
            observed_sequence = record.get("sequence")
            if observed_sequence != expected_sequence:
                chain_message = f"Expected #{expected_sequence} but found #{observed_sequence}."
            elif calculate_hash(record) != record["current_hash"]:
                chain_message = f"Record #{observed_sequence} no longer matches its stored hash."
            else:
                chain_message = f"Record #{observed_sequence} has a broken previous hash link."

    # Empty ledgers are invalid.
    if not rows:
        chain_valid = False
        chain_message = "The ledger is empty."
        failed_position = 1
        expected_sequence = 1
        observed_sequence = None

    # Compare against the original demo reference checkpoint.
    original_last = original[-1] if original else None
    current_last = rows[-1] if rows else None

    checkpoint_valid = bool(
        original_last
        and current_last
        and len(rows) == len(original)
        and current_last.get("sequence") == original_last.get("sequence")
        and current_last.get("current_hash") == original_last.get("current_hash")
    )

    return {
        "valid": chain_valid,
        "chain_valid": chain_valid,
        "chain_message": chain_message,
        "checkpoint_status": (
            "valid" if checkpoint_valid else "invalid"
        ),
        "checkpoint_type": "demo_reference",
        "failed_position": failed_position,
        "expected_sequence": expected_sequence,
        "observed_sequence": observed_sequence,
        "message": (
            "Hash chain verified; demo reference checkpoint is valid."
            if chain_valid and checkpoint_valid
            else (
                "Hash chain verified, but demo reference checkpoint is invalid."
                if chain_valid
                else chain_message
            )
        ),
    }

