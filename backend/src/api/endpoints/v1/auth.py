from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Cookie,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)

from src.api.cookies import clear_auth_cookies, set_auth_cookies
from src.api.dependencies import (
    get_auth_service,
    get_current_user,
    get_password_reset_service,
    get_registration_service,
)
from src.models.user import User
from src.repositories.user import DuplicateUserError
from src.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    PasswordChangeRequest,
    ResetPasswordRequest,
    UserPublic,
    UserRegister,
    VerifyEmailRequest,
)
from src.services.auth import (
    AuthService,
    InvalidCredentialsError,
    InvalidTokenError,
    TooManyAttemptsError,
    WrongPasswordError,
)
from src.services.email_delivery import EmailDeliveryError
from src.services.email_verification import (
    InvalidVerificationCodeError,
    VerificationAttemptsExceededError,
)
from src.services.password_reset import PasswordResetService, TooManyResetRequestsError
from src.services.registration import RegistrationService

router = APIRouter(prefix="/auth", tags=["Authentication"])

Service = Annotated[AuthService, Depends(get_auth_service)]
Registration = Annotated[RegistrationService, Depends(get_registration_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]
PasswordReset = Annotated[PasswordResetService, Depends(get_password_reset_service)]
RefreshCookie = Annotated[str | None, Cookie(alias="refresh_token")]


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
async def register(data: UserRegister, service: Registration) -> dict[str, str]:
    try:
        await service.start(data)
    except DuplicateUserError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email, username or phone already exists."
        ) from exc
    except EmailDeliveryError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Verification email could not be sent."
        ) from exc
    return {
        "message": "Verification code sent. Confirm your email to complete registration."
    }


@router.post(
    "/verify-email", response_model=UserPublic, status_code=status.HTTP_201_CREATED
)
async def verify_email(data: VerifyEmailRequest, service: Registration) -> User:
    try:
        return await service.confirm(data.email, data.code)
    except (InvalidVerificationCodeError, VerificationAttemptsExceededError) as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Invalid, expired, or exhausted verification code.",
        ) from exc
    except DuplicateUserError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email, username or phone already exists."
        ) from exc


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
async def login(
    data: LoginRequest, request: Request, response: Response, service: Service
) -> None:
    client = request.client.host if request.client else "unknown"
    try:
        tokens = await service.login(data, client)
    except TooManyAttemptsError as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many login attempts. Try again later.",
        ) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Incorrect username, email or password."
        ) from exc
    set_auth_cookies(response, tokens)


@router.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
async def refresh(
    response: Response, service: Service, token: RefreshCookie = None
) -> None:
    error = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token.")
    if token is None:
        raise error
    try:
        tokens = await service.refresh(token)
    except InvalidTokenError as exc:
        raise error from exc
    set_auth_cookies(response, tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response, service: Service, token: RefreshCookie = None
) -> None:
    # no access token required: an expired session must still be able to log out
    if token is not None:
        await service.logout(token)
    clear_auth_cookies(response)


@router.patch("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: PasswordChangeRequest,
    response: Response,
    user: CurrentUser,
    service: Service,
) -> None:

    try:
        await service.change_password(user, data)
    except WrongPasswordError as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Current password is incorrect."
        ) from exc
    clear_auth_cookies(response)


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    data: ForgotPasswordRequest, background: BackgroundTasks, service: PasswordReset
) -> dict[str, str]:
    try:
        registered = await service.check_request(data.email)
    except TooManyResetRequestsError as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Try again later."
        ) from exc
    if registered:
        background.add_task(service.send_code, data.email)
    # same answer either way, so this cannot be used to discover accounts
    return {"message": "If this email is registered, a reset code has been sent."}


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    data: ResetPasswordRequest, response: Response, service: PasswordReset
) -> None:
    try:
        await service.reset(data.email, data.code, data.new_password)
    except (InvalidVerificationCodeError, VerificationAttemptsExceededError) as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Invalid, expired, or exhausted verification code.",
        ) from exc
    clear_auth_cookies(response)
