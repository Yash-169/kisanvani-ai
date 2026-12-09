from fastapi import APIRouter, Depends, Form, Header, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from integrations.twilio_adapter import build_incoming_twiml
from src.config import settings
from src.db.database import get_db
from src.db.models import CallSession, Farmer
from src.services.auth_service import (
    authenticate_user,
    register_user,
    verify_session_token,
)
from src.services.memory_service import farmer_to_dict

router = APIRouter()


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str = "judge"


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/api/auth/register")
async def auth_register(
    body: RegisterRequest, db: AsyncSession = Depends(get_db)
) -> dict:
    """Register a new user and persist to SQLite + database/users.csv."""
    if not body.name.strip() or not body.email.strip() or len(body.password) < 4:
        raise HTTPException(
            status_code=400,
            detail="Name, valid email, and password (min 4 characters) are required.",
        )
    try:
        return await register_user(db, body.name, body.email, body.password, body.role)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/api/auth/login")
async def auth_login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> dict:
    """Authenticate an existing user against SQLite + database/users.csv."""
    auth_res = await authenticate_user(db, body.email, body.password)
    if not auth_res:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return auth_res


@router.get("/api/auth/me")
async def auth_me(authorization: str = Header(default="")) -> dict:
    """Return the currently authenticated user from Bearer token."""
    token = authorization.removeprefix("Bearer ").strip()
    user = verify_session_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return {"user": user}


@router.get("/health")
async def health() -> dict[str, str]:
    """Service healthcheck endpoint."""
    return {"status": "ok", "service": "KisanVani AI"}


@router.post("/api/telephony/incoming")
async def twilio_incoming_call(From: str = Form(default="anonymous")) -> Response:
    """Twilio Voice webhook returning TwiML to connect Media Streams."""
    twiml = build_incoming_twiml(settings.PUBLIC_HOST, caller_number=From)
    return Response(content=twiml, media_type="application/xml")


@router.get("/api/farmers")
async def list_farmers(db: AsyncSession = Depends(get_db)) -> list[dict]:
    """List remembered farmer profiles."""
    res = await db.execute(select(Farmer).order_by(desc(Farmer.updated_at)).limit(25))
    return [farmer_to_dict(f) for f in res.scalars().all()]


@router.get("/api/calls")
async def list_calls(db: AsyncSession = Depends(get_db)) -> list[dict]:
    """List recent call sessions."""
    res = await db.execute(
        select(CallSession).order_by(desc(CallSession.started_at)).limit(25)
    )
    calls = res.scalars().all()
    return [
        {
            "id": c.id,
            "channel": c.channel,
            "caller_number": c.caller_number,
            "detected_language": c.detected_language,
            "summary": c.summary,
            "started_at": c.started_at.isoformat() if c.started_at else None,
            "ended_at": c.ended_at.isoformat() if c.ended_at else None,
        }
        for c in calls
    ]
