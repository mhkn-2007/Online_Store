from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from src.api.dependencies import get_current_admin, get_user_service
from src.models.user import User
from src.repositories.user import DuplicateUserError
from src.schemas.user import AdminUser, AdminUserUpdate, Pagination, UserList
from src.services.user import SelfDeactivationError, UserNotFoundError, UserService

router = APIRouter(
    prefix="/admin/users",
    tags=["Admin"],
    dependencies=[Depends(get_current_admin)],
)

Service = Annotated[UserService, Depends(get_user_service)]
Admin = Annotated[User, Depends(get_current_admin)]
UserId = Annotated[int, Path(ge=1, le=2_147_483_647)]

NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")


@router.get("", response_model=UserList)
async def list_users(
    service: Service,
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    is_active: bool | None = None,
) -> UserList:
    users, total = await service.list_users(page, page_size, is_active)
    return UserList(
        items=[AdminUser.model_validate(user) for user in users],
        pagination=Pagination(
            page=page,
            page_size=page_size,
            total=total,
            pages=ceil(total / page_size),
        ),
    )


@router.get("/{u_id}", response_model=AdminUser)
async def get_user(u_id: UserId, service: Service) -> User:
    try:
        return await service.get(u_id)
    except UserNotFoundError as exc:
        raise NOT_FOUND from exc


@router.patch("/{u_id}", response_model=AdminUser)
async def update_user(u_id: UserId, data: AdminUserUpdate, service: Service) -> User:
    try:
        return await service.update(await service.get(u_id), data)
    except UserNotFoundError as exc:
        raise NOT_FOUND from exc
    except DuplicateUserError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Username or phone already exists."
        ) from exc


@router.delete("/{u_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_user(u_id: UserId, admin: Admin, service: Service) -> None:
    try:
        await service.deactivate(u_id, admin)
    except UserNotFoundError as exc:
        raise NOT_FOUND from exc
    except SelfDeactivationError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Administrators cannot deactivate their own account.",
        ) from exc
