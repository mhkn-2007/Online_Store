from typing import TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.address import Address
    from src.models.cart import Cart
    from src.models.order import Order
    from src.models.payment import Payment
    from src.models.review import Review
    from src.models.shop import Shop
    from src.models.wallet import Wallet


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(20), unique=True)
    avatar_key: Mapped[str | None] = mapped_column(String(500))

    shop: Mapped["Shop | None"] = relationship(back_populates="owner", lazy="raise_on_sql")
    wallet: Mapped["Wallet | None"] = relationship(back_populates="user", lazy="raise_on_sql")
    addresses: Mapped[list["Address"]] = relationship(back_populates="user", lazy="raise_on_sql")
    carts: Mapped[list["Cart"]] = relationship(back_populates="user", lazy="raise_on_sql")
    orders: Mapped[list["Order"]] = relationship(back_populates="user", lazy="raise_on_sql")
    payments: Mapped[list["Payment"]] = relationship(back_populates="user", lazy="raise_on_sql")
    reviews: Mapped[list["Review"]] = relationship(back_populates="user", lazy="raise_on_sql")
