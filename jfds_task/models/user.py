from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)


class UserRegister(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)
    nickname: Optional[str] = None
    email: Optional[str] = None


class TokenResponse(BaseModel):
    """Token 响应"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserInfo(BaseModel):
    """用户信息（不含密码）"""
    id: int
    username: str
    nickname: Optional[str] = None
    email: Optional[str] = None
    avatar: Optional[str] = None
    role: int


class LoginResponse(BaseModel):
    """登录响应"""
    token: TokenResponse
    user: UserInfo