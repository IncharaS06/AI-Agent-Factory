from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError
from app.core.security import decode_access_token
from app.db.models import User
from app.db.repositories.users import UserRepository
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_db)]
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


async def get_current_user(
    credentials: BearerCredentials,
    session: DbSession,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise APIError(code="missing_token", message="Missing bearer token", status_code=401)

    payload = decode_access_token(credentials.credentials)
    user_id = payload["sub"]

    user = await UserRepository(session).get(user_id)
    if user is None or not user.is_active:
        raise APIError(code="invalid_token", message="Invalid or expired token", status_code=401)

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
