from datetime import datetime, timedelta, timezone
from typing import List
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

SECRET_KEY = "rahasia-super-aman-bank-kalbar-2026"
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 5

security = HTTPBearer()


def create_access_token(email: str, abilities: List[str], expire_minutes: int = TOKEN_EXPIRE_MINUTES) -> dict:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=expire_minutes)

    payload = {
        "sub": email,
        "abilities": abilities,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }

    encoded_jwt = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {
        "access_token": encoded_jwt,
        "token_type": "Bearer",
        "expires_in": expire_minutes * 60,
        "expires_at": expire.isoformat(),
    }


def get_current_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sudah kedaluwarsa (lebih dari 5 menit). Silakan login ulang.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token tidak valid.",
        )


def require_ability(required_ability: str):
    def dependency(payload: dict = Depends(get_current_token)) -> dict:
        abilities = payload.get("abilities", [])
        if required_ability not in abilities and "*" not in abilities:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tidak diizinkan. Membutuhkan hak akses: {required_ability}",
            )
        return payload

    return dependency