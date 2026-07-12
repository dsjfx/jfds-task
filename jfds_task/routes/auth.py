from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jfds_task.database import execute_query, execute_insert, transaction
from jfds_task.queries import *
from jfds_task.models import (
    UserLogin, UserRegister, UserInfo, TokenResponse, LoginResponse,
    ApiResponse, success, error
)
from jfds_task.auth import hash_password, verify_password, create_access_token, decode_token

router = APIRouter(prefix="/auth", tags=["Authentication and Authorization"])

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Get the current logged-in user based on the provided JWT token.
    Args:
        credentials (HTTPAuthorizationCredentials): The HTTP Authorization 
        credentials containing the JWT token.
    Returns:
        dict: The current logged-in user's information.
    Raises:
        HTTPException: If the token is invalid, expired, or the user does not exist.
    """
    token = credentials.credentials
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
    except Exception as e:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")
    
    user = await execute_query(GET_USER_BY_ID, (user_id,), fetch_one=True)
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    
    if user.get("status") == 0:
        raise HTTPException(status_code=401, detail="账户已被禁用")
    
    return user


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[dict]:
    """
    Get the current logged-in user based on the provided JWT token.
    Args:
        credentials (HTTPAuthorizationCredentials): The HTTP Authorization 
        credentials containing the JWT token.
    Returns:
        Optional[dict]: The current logged-in user's information or None if 
        not logged in.
    """
    if credentials is None:
        return None
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(request: Request, login_data: UserLogin):
    """
    User login endpoint. Validates the provided username and password, updates 
    the user's last login information, and returns a JWT token along with user information.
    Args:
        request (Request): The FastAPI request object, used to retrieve the client's IP address.
        login_data (UserLogin): The login data containing the username and password.
    Returns:
        ApiResponse[LoginResponse]: A response containing the JWT token and user information 
        if login is
    """
    try:
        async with transaction() as cursor:
            # First, retrieve the user by username
            # user = await execute_query(GET_USER_BY_USERNAME, (login_data.username,), fetch_one=True)
            await cursor.execute(GET_USER_BY_USERNAME, (login_data.username,))
            user = await cursor.fetchone()
        
            if not user:
                return error(msg="用户名或密码错误", code=401)
        
            # Check if the user account is disabled
            if user.get("status") == 0:
                return error(msg="账户已被禁用，请联系管理员", code=403)
        
            # 3. 验证密码
            if not verify_password(login_data.password, user.get("password")):
                return error(
                    msg="用户名或密码错误",
                    code=401
                )
        
            # 4. 更新登录信息
            client_ip = request.client.host if request.client else "127.0.0.1"
            # await execute_query(UPDATE_USER_LOGIN, (client_ip, user["id"]))
            await cursor.execute(UPDATE_USER_LOGIN, (client_ip, user["id"]))
        
            # 5. 生成 Token
            token = create_access_token(user["id"], user["username"])
            
            # 6. 构建用户信息
            user_info = UserInfo(
                id=user["id"],
                username=user["username"],
                nickname=user.get("nickname"),
                email=user.get("email"),
                avatar=user.get("avatar"),
                role=user.get("role", 1),
            )
            
            return success(
                data=LoginResponse(
                    token=TokenResponse(
                        access_token=token,
                        token_type="bearer",
                        expires_in=1440 * 60  # 24小时
                    ),
                    user=user_info
                ),
                msg="登录成功"
            )
        
    except Exception as e:
        return error(
            msg=f"登录失败: {str(e)}",
            code=500
        )


@router.post("/register", response_model=ApiResponse[UserInfo])
async def register(register_data: UserRegister):
    """
    User registration endpoint. Validates the provided registration data, checks for 
    existing usernames, hashes the password, inserts the new user into the database, 
    and returns the created user's information.
    Args:
        register_data (UserRegister): The registration data containing the username, 
                                      password, and optional fields like nickname and email.
    Returns:
        ApiResponse[UserInfo]: A response containing the created user's information if 
                                registration is successful.
    """
    try:
        async with transaction() as cursor:
            # Check if the username already exists
            await cursor.execute(GET_USER_BY_USERNAME, (register_data.username,))
            existing = await cursor.fetchone()
            # existing = await execute_query(GET_USER_BY_USERNAME, (register_data.username,), fetch_one=True)
            if existing:
                return error(msg="用户名已存在", code=400)
          
            # Hash the password before storing it
            hashed_password = hash_password(register_data.password)
          
            # Insert the new user into the database
            await cursor.execute(
                CREATE_USER,
                (register_data.username, hashed_password, register_data.nickname, register_data.email)
            )
            await cursor.execute("SELECT LAST_INSERT_ID() AS id")
            result = await cursor.fetchone()
            user_id = result["id"] if result else None
            # user_id = await execute_insert(
            #     CREATE_USER,
            #     (register_data.username, hashed_password, register_data.nickname, register_data.email)
            # )
          
            if not user_id:
                return error(msg="注册失败，请稍后重试", code=500)
          
            # Query the newly created user to return their information
            # user = await execute_query(GET_USER_BY_ID, (user_id,), fetch_one=True)
            await cursor.execute(GET_USER_BY_ID, (user_id,))
            user = await cursor.fetchone()
            if not user:
                return error(msg="注册成功但获取用户信息失败", code=500)
          
            user_info = UserInfo(
                id=user["id"],
                username=user["username"],
                nickname=user.get("nickname"),
                email=user.get("email"),
                avatar=user.get("avatar"),
                role=user.get("role", 1),
            )
          
            return success(data=user_info, msg="注册成功")
        
    except Exception as e:
        return error(
            msg=f"注册失败: {str(e)}",
            code=500
        )


@router.get("/userinfo", response_model=ApiResponse[UserInfo])
async def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """
    Get the current logged-in user's information.
    Args:
        current_user (dict): The current logged-in user's information, obtained from the JWT token.
    Returns:
        ApiResponse[UserInfo]: A response containing the current user's information.
    """
    user_info = UserInfo(
        id=current_user["id"],
        username=current_user["username"],
        nickname=current_user.get("nickname"),
        email=current_user.get("email"),
        avatar=current_user.get("avatar"),
        role=current_user.get("role", 1),
    )
    
    return success(
        data=user_info,
        msg="获取用户信息成功"
    )


@router.post("/logout", response_model=ApiResponse)
async def logout():
    """
    Logout endpoint. Since JWT is stateless, this endpoint simply returns a success message. In a real-world application, you might want to implement token blacklisting or other mechanisms to invalidate tokens.
    Returns:
        ApiResponse: A response indicating that the logout was successful.
    """
    return success(
        msg="登出成功"
    )


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh_token(
    current_user: dict = Depends(get_current_user)
):
    """
    Refresh the JWT token for the current logged-in user.
    Args:
        current_user (dict): The current logged-in user's information, obtained 
                              from the JWT token.
    Returns:
        ApiResponse[TokenResponse]: A response containing the new JWT token.
    """
    token = create_access_token(current_user["id"], current_user["username"])
    
    return success(
        data=TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=1440 * 60
        ),
        msg="Token 刷新成功"
    )