import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta
from typing import List

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ApiToken, User

TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "5"))
security = HTTPBearer()


def hash_token(plain_token: str) -> str:
    return hashlib.sha256(plain_token.encode("utf-8")).hexdigest()


def create_db_token(
    db: Session,
    user: User,
    device_name: str,
    abilities: List[str],
    expire_minutes: int = TOKEN_EXPIRE_MINUTES,
) -> dict:
    plain_token = f"bk_{secrets.token_hex(32)}"
    token_hashed = hash_token(plain_token)

    now = datetime.utcnow()
    expires_at = now + timedelta(minutes=expire_minutes)

    db_token = ApiToken(
        user_id=user.id,
        name=device_name,
        token_hash=token_hashed,
        abilities=json.dumps(abilities),
        expires_at=expires_at,
    )
    db.add(db_token)
    db.commit()
    db.refresh(db_token)

    return {
        "access_token": plain_token,
        "token_type": "Bearer",
        "expires_in": expire_minutes * 60,
        "expires_at": expires_at.isoformat() + "Z",
    }


def get_current_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> dict:
    raw_token = credentials.credentials.strip()
    hashed = hash_token(raw_token)

    token_record = db.query(ApiToken).filter(ApiToken.token_hash == hashed).first()
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token tidak valid.",
        )

    now = datetime.utcnow()
    if token_record.expires_at and now > token_record.expires_at:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sudah kedaluwarsa (lebih dari 5 menit). Silakan login ulang.",
        )

    token_record.last_used_at = now
    db.commit()

    user = db.query(User).filter(User.id == token_record.user_id).first()
    abilities = json.loads(token_record.abilities)

    return {
        "token_id": token_record.id,
        "sub": user.email if user else None,
        "abilities": abilities,
    }


def require_ability(required_ability: str):
    def dependency(context: dict = Depends(get_current_token)) -> dict:
        abilities = context.get("abilities", [])
        if required_ability not in abilities and "*" not in abilities:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tidak diizinkan. Membutuhkan hak akses: {required_ability}",
            )
        return context

    return dependency