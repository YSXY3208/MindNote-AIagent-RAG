import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.failed_response import logger
from app.db.redis_config import connect_redis, set_redis_cache

load_dotenv()

# Django JWT配置
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

# 创建Bearer认证方案
security = HTTPBearer()


def decode_django_jwt(token: str) -> dict[str, Any] | None:
    """解析Django生成的JWT token

    Args:
        token: JWT token字符串

    Returns:
        解析后的payload，如果解析失败返回None
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """从Django JWT中获取当前用户UUID

    Args:
        credentials: HTTP认证凭据

    Returns:
        用户的UUID

    Raises:
        HTTPException: 认证失败时抛出
    """
    token = credentials.credentials
    payload = decode_django_jwt(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 检查JWT是否在黑名单中
    jti = payload.get("jti")
    if jti:
        redis_client = await connect_redis()
        # Django cache 写入 Redis 的 key 格式为 ":1:blacklist:{jti}"
        # 同时检查不带前缀的格式，兼容不同配置
        blacklist_keys = [
            f":1:blacklist:{jti}",
            f"blacklist:{jti}",
        ]
        for key in blacklist_keys:
            if await redis_client.exists(key):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has been revoked",
                    headers={"WWW-Authenticate": "Bearer"},
                )

    # 从Django JWT中提取user_id（uuid）
    user_id: str = payload.get("user_id")

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not find user ID in token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user_id


async def fetch_user_info_from_django_api(token: str, url: str) -> dict[str, Any] | None:
    """从Django API获取用户信息

    Args:
        token: JWT token字符串

    Returns:
        用户信息字典，如果获取失败返回None
    """

    try:
        # 构建请求头
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        # 使用 httpx 异步调用 Django API，避免阻塞事件循环
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url=url, headers=headers)

        if response.status_code == 200:
            user_data = response.json()
            logger.info("从Django API获取用户信息成功", extra={"path": "auth_utils.fetch_user_info_from_django_api"})
            return user_data
        else:
            logger.error(
                f"从Django API获取用户信息失败，status_code: {response.status_code}",
                extra={"path": "auth_utils.fetch_user_info_from_django_api"},
            )
            return None
    except Exception as e:
        logger.error(f"调用Django API时出错: {str(e)}", extra={"path": "auth_utils.fetch_user_info_from_django_api"})
        return None


async def _fetch_and_cache_user_info(
    user_id: str, credentials: HTTPAuthorizationCredentials, redis_client
) -> dict[str, Any] | None:
    """从 Django API 获取用户信息并缓存到 Redis。

    Args:
        user_id: 用户ID
        credentials: HTTP认证凭据
        redis_client: Redis 客户端

    Returns:
        用户信息字典，获取失败返回 None
    """
    key = f":1:user:{user_id}"
    user_data = await fetch_user_info_from_django_api(
        credentials.credentials, os.getenv("DJANGO_API_URL") + "/user/detail/"
    )
    if user_data:
        await set_redis_cache(key, user_data, expire=3600)
    return user_data


async def get_user_info_from_redis(user_id: str, credentials: HTTPAuthorizationCredentials):
    """从Redis中获取用户信息，缓存未命中时降级到 Django API。

    Args:
        user_id: 用户ID
        credentials: HTTP认证凭据

    Returns:
        用户信息字典，获取失败返回 None
    """
    redis_client = await connect_redis()
    key = f":1:user:{user_id}"

    try:
        user_info = await redis_client.get(key)
        if user_info is None:
            return await _fetch_and_cache_user_info(user_id, credentials, redis_client)

        # 尝试解析 JSON
        try:
            return json.loads(user_info)
        except json.JSONDecodeError:
            pass
    except UnicodeDecodeError:
        pass

    # 解析失败或解码错误，删除旧缓存后重新获取
    await redis_client.delete(key)
    return await _fetch_and_cache_user_info(user_id, credentials, redis_client)
