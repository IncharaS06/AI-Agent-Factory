from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.errors import APIError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.repositories.users import UserRepository
from app.db.session import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])

DbSession = Annotated[AsyncSession, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def to_user_response(user) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, is_active=user.is_active)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, session: DbSession) -> UserResponse:
    repo = UserRepository(session)
    existing_user = await repo.get_by_email(payload.email)
    if existing_user is not None:
        raise APIError(
            code="email_already_registered",
            message="Email is already registered",
            status_code=409,
        )

    user = await repo.create_user(
        email=str(payload.email),
        password_hash=hash_password(payload.password),
    )
    await session.commit()
    return to_user_response(user)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, session: DbSession, settings: AppSettings) -> TokenResponse:
    repo = UserRepository(session)
    user = await repo.get_by_email(payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise APIError(
            code="invalid_credentials",
            message="Invalid email or password",
            status_code=401,
        )

    token = create_access_token(subject=user.id, settings=settings)
    return TokenResponse(
        access_token=token,
        expires_in_seconds=settings.jwt_access_token_expire_minutes * 60,
        user=to_user_response(user),
    )
