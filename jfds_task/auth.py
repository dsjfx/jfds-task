import os
import bcrypt
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt
from typing import Optional

from jfds_task.database import execute_query
from jfds_task.queries.user import GET_USER_BY_ID

# ============================================================
# JWT configuration
# ============================================================

DEFAULT_KEY="4328F7D38BC68D1806A058CC5A22E18A486B49E9A0FE6AAFDD3189964CD25AFD"
DEFAULT_ALGORITHM="HS256"
DEFAULT_MINUTES=1440  # 1 day
SECRET_KEY = os.getenv("SECRET_KEY", DEFAULT_KEY)
ALGORITHM = os.getenv("ALGORITHM", DEFAULT_ALGORITHM)
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", DEFAULT_MINUTES))

security = HTTPBearer()


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    Args:
        password (str): The plain text password to hash.
    Returns:
        str: The hashed password.
    """
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.
    Args:
        plain_password (str): The plain text password to verify.
        hashed_password (str): The hashed password to compare against.
    Returns:
        bool: True if the passwords match, False otherwise.
    """
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )


def create_access_token(user_id: int, username: str, expires_delta: Optional[timedelta] = None) -> str:
    """
    CReate a JWT Token for a user with an optional expiration time.
    Args:
        user_id (int): The user's ID.
        username (str): The user's username.
        expires_delta (Optional[timedelta]): The expiration delta for the token.
    Returns:
        str: The created JWT Token.
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    payload = {
        "sub": str(user_id),
        "username": username,
        "exp": datetime.utcnow() + expires_delta,
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    """
    Decode a JWT Token and return its payload.
    Args:
        token (str): The JWT Token to decode.
    Returns:
        dict: The decoded token payload.
    """
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Get the currently logged-in user
    """
    token = credentials.credentials
    
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
        username = payload.get("username")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 无效"
        )
    
    # query user from database
    user = await execute_query(GET_USER_BY_ID, (user_id,), fetch_one=True)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在"
        )
    
    if user.get("status") == 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账户已被禁用"
        )
    
    return user


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[dict]:
    """
    Get the ...
    """
    if credentials is None:
        return None
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None
    

async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """
    ...
    """
    if current_user.get("role") != 2:  # 2 = 管理员
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    return current_user