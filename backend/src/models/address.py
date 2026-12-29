from typing import TYPE_CHECKING
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.user import User


class Address(TimestampMixin, Base):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    recipient_name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str] = mapped_column(String(20))
    province: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100))
    full_address: Mapped[str] = mapped_column(String(500))
    postal_code: Mapped[str] = mapped_column(String(20))

    user: Mapped["User"] = relationship(back_populates="addresses", lazy="raise_on_sql")
