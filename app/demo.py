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
    sessions.pop(request.cookies.get(COOKIE), None)
    token = secrets.token_urlsafe(32)
    sessions[token] = session
    response.set_cookie(COOKIE, token, httponly=True, secure=request.url.scheme == "https",
                        samesite="strict", path="/api/demo", max_age=TTL)


async def current(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    session = sessions.get(request.cookies.get(COOKIE))
    if not session or session.expires <= time.monotonic():
        raise HTTPException(401, "Demo expired. Start a fresh demo.")
    return session


async def admin(session: Session = Depends(current)):
    if not session.admin:
        raise HTTPException(403, "Sign in as demo admin first.")
    return session


def snapshot(session):
    return {"records": session.records, "admin": session.admin}


@demo_router.post("/start")
async def start(request: Request, response: Response):
    for key, value in list(sessions.items()):
        if value.expires <= time.monotonic():
            sessions.pop(key)
    if len(sessions) >= 256 and request.cookies.get(COOKIE) not in sessions:
        raise HTTPException(503, "Demo session limit reached.")
    ledger = AuditLedger()
    for action in ["Signed in", "Opened invoice", "Requested payment", "Approved invoice", "Signed out"]:
        ledger.add_event(dict(event_type="DEMO", actor_id="demo-01", action=action,
                              resource_id="invoice-42", outcome="SUCCESS"))
    records = ledger.get_records()
    for index, record in enumerate(records):
        if index == 2:
            record["amount"] = 500
        if index:
            record["previous_hash"] = records[index - 1]["current_hash"]
        record["current_hash"] = calculate_hash(record)
    session = Session(records, deepcopy(records), time.monotonic() + TTL)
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
async def login(body: Login, request: Request, response: Response, session: Session = Depends(current)):
    password = os.getenv("LEDGERLOCK_DEMO_PASSWORD")
    if not password:
        raise HTTPException(503, "Demo login needs server configuration.")
    if time.monotonic() < session.retry_at:
        raise HTTPException(429, "Wait one minute before trying again.")
    if body.username != "admin" or not secrets.compare_digest(
        body.password.get_secret_value().encode(), password.encode()
    ):
        session.failures += 1
        if session.failures >= 5:
            session.retry_at = time.monotonic() + 60
        raise HTTPException(401, "Incorrect username or password.")
    session.admin = True
    session.failures = 0
    bind(request, response, session)
    return snapshot(session)


@demo_router.post("/logout")
async def logout(request: Request, response: Response, session: Session = Depends(current)):
    session.admin = False
    bind(request, response, session)
    return snapshot(session)


class Edit(BaseModel):
    action: str = Field(min_length=1, max_length=80)
    amount: int | None = Field(default=None, strict=True, ge=0, le=999999999)


def position(session, sequence):
    for i, row in enumerate(session.records):
        if row["sequence"] == sequence:
            return i
    raise HTTPException(404, "Record missing. Reset the demo.")


@demo_router.patch("/records/{sequence}")
async def edit(sequence: int, body: Edit, session: Session = Depends(admin)):
    record = session.records[position(session, sequence)]
    if not body.action.strip():
        raise HTTPException(422, "Enter an action.")
    record["action"] = body.action.strip()
    if body.amount is not None:
        record["amount"] = body.amount
    return snapshot(session)


@demo_router.delete("/records/{sequence}")
async def remove(sequence: int, session: Session = Depends(admin)):
    session.records.pop(position(session, sequence))
    return snapshot(session)


class Swap(BaseModel):
    first_sequence: int
    second_sequence: int


@demo_router.post("/swap")
async def swap(body: Swap, session: Session = Depends(admin)):
    rows = session.records
    a = position(session, body.first_sequence)
    b = position(session, body.second_sequence)
    rows[a], rows[b] = rows[b], rows[a]
    return snapshot(session)


@demo_router.post("/reset")
async def reset(session: Session = Depends(admin)):
    session.records = deepcopy(session.original)
    return snapshot(session)


@demo_router.post("/verify")
async def verify(session: Session = Depends(current)):
    rows = session.records
    result = AuditLedger.verify_records(rows)
    original = session.original[-1]
    matches = len(rows) == original["sequence"] and rows[-1]["current_hash"] == original["current_hash"]
    result.update(checkpoint_status="valid" if matches else "invalid", failed_position=None,
                  expected_sequence=None, observed_sequence=None)
    if not result["valid"]:
        index = result["checked_records"]
        observed = rows[index - 1]["sequence"]
        result.update(failed_position=index, expected_sequence=index, observed_sequence=observed)
        result["message"] = (f"Expected #{index} but found #{observed}." if observed != index
                             else f"Record #{index} no longer matches its stored hash.")
    return result
