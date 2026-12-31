from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import get_current_user, get_user_service
from src.models.user import User
from src.repositories.user import DuplicateUserError
from src.schemas.auth import UserPublic
from src.schemas.user import EmailChangeConfirm, EmailChangeRequest, UserUpdate
from src.services.email_delivery import EmailDeliveryError
from src.services.email_verification import (
    InvalidVerificationCodeError,
    VerificationAttemptsExceededError,
)
from src.services.user import (
    EmailAlreadyInUseError,
    EmailChangeNotRequestedError,
    UserService,
)

router = APIRouter(prefix="/users", tags=["Users"])

Service = Annotated[UserService, Depends(get_user_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("/me", response_model=UserPublic)
async def get_my_profile(user: CurrentUser) -> User:
    return user


@router.patch("/me", response_model=UserPublic)
async def update_my_profile(
    data: UserUpdate, user: CurrentUser, service: Service
) -> User:
    try:
        return await service.update(user, data)
    except DuplicateUserError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Username or phone already exists."
        ) from exc


@router.post("/me/email-change", status_code=status.HTTP_202_ACCEPTED)
async def request_email_change(
    data: EmailChangeRequest, user: CurrentUser, service: Service
) -> dict[str, str]:
    try:
        sent = await service.request_email_change(user, str(data.new_email))
    except EmailAlreadyInUseError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email is already in use."
        ) from exc
    except EmailDeliveryError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Verification email could not be sent.",
        ) from exc

    if not sent:
        return {"message": "The supplied email is already your current email."}
    return {"message": "A verification code was sent to the new email address."}


@router.post("/me/email-change/verify", response_model=UserPublic)
async def confirm_email_change(
    data: EmailChangeConfirm, user: CurrentUser, service: Service
) -> User:
    try:
        return await service.confirm_email_change(user, data.code)
    except (InvalidVerificationCodeError, VerificationAttemptsExceededError) as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Invalid, expired, or exhausted verification code.",
        ) from exc
    except EmailChangeNotRequestedError as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "No pending email change was found."
        ) from exc
    except (EmailAlreadyInUseError, DuplicateUserError) as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email is already in use."
        ) from exc
