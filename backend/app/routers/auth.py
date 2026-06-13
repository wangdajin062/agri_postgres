import time
from collections import defaultdict
from fastapi import APIRouter, HTTPException, Request, status
from app.schemas import LoginRequest, Token
from app.utils.auth import verify_password, hash_password, create_access_token
from app.config import get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()

# In production, users are stored in DB. This seed user bootstraps the system.
_SEED_USERS = {
    settings.admin_username: {
        "hashed_password": hash_password(settings.admin_password),
        "role": "admin",
    }
}

# Simple in-memory brute-force protection: max 10 failures per IP per 5 minutes
_FAIL_COUNTS: dict[str, list[float]] = defaultdict(list)
_MAX_FAILURES = 10
_WINDOW_SECONDS = 300


def _check_rate_limit(ip: str):
    now = time.time()
    window_start = now - _WINDOW_SECONDS
    attempts = [t for t in _FAIL_COUNTS[ip] if t > window_start]
    _FAIL_COUNTS[ip] = attempts
    if len(attempts) >= _MAX_FAILURES:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="登录失败次数过多，请5分钟后重试",
        )


@router.post("/login", response_model=Token)
async def login(body: LoginRequest, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    user = _SEED_USERS.get(body.username)
    if not user or not verify_password(body.password, user["hashed_password"]):
        _FAIL_COUNTS[client_ip].append(time.time())
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    # Clear failure count on success
    _FAIL_COUNTS.pop(client_ip, None)
    token = create_access_token({"sub": body.username, "role": user["role"]})
    return Token(access_token=token)