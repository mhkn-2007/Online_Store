from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.enums import CartStatus, enum_type
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.cart_item import CartItem
    from src.models.user import User


class Cart(TimestampMixin, Base):
    __tablename__ = "carts"
    __table_args__ = (
        Index(
            "uq_carts_active_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[CartStatus] = mapped_column(
        enum_type(CartStatus), default=CartStatus.ACTIVE, server_default="active"
    )

    user: Mapped[User] = relationship(back_populates="carts", lazy="raise_on_sql")
    items: Mapped[list[CartItem]] = relationship(
        back_populates="cart", cascade="all, delete-orphan", lazy="raise_on_sql"
    )
