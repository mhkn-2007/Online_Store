from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.dependencies import get_auth_service, get_current_user
from src.models.user import User
from src.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    RefreshTokenRequest,
    TokenPair,
    UserPublic,
    UserRegister,
)
from src.services.auth import (
    AuthService,
    InvalidCredentialsError,
    InvalidTokenError,
    TooManyAttemptsError,
    UserAlreadyExistsError,
    WrongPasswordError,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

Service = Annotated[AuthService, Depends(get_auth_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED
)
async def register(data: UserRegister, service: Service) -> User:
    try:
        return await service.register(data)
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email or username already exists."
        ) from exc


@router.post("/login", response_model=TokenPair)
async def login(data: LoginRequest, request: Request, service: Service) -> TokenPair:
    client = request.client.host if request.client else "unknown"
    try:
        return await service.login(data, client)
    except TooManyAttemptsError as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many login attempts. Try again later.",
        ) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Incorrect email or password."
        ) from exc


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshTokenRequest, service: Service) -> TokenPair:
    try:
        return await service.refresh(data.refresh_token)
    except InvalidTokenError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Invalid refresh token."
        ) from exc


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    data: RefreshTokenRequest, user: CurrentUser, service: Service
) -> None:
    try:
        await service.logout(user, data.refresh_token)
    except InvalidTokenError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Invalid refresh token."
        ) from exc


@router.patch("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: PasswordChangeRequest, user: CurrentUser, service: Service
) -> None:
    try:
        await service.change_password(user, data)
    except WrongPasswordError as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Current password is incorrect."
        ) from exc
