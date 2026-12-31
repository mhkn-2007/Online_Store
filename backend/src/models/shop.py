from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.product import Product
    from src.models.shop_order import ShopOrder
    from src.models.user import User


class Shop(TimestampMixin, Base):
    __tablename__ = "shops"
    __table_args__ = (
        CheckConstraint("orders_count >= 0", name="ck_shops_orders_count"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String(150))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())
    orders_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    description: Mapped[str | None] = mapped_column(Text)

    owner: Mapped[User] = relationship(back_populates="shop", lazy="raise_on_sql")
    products: Mapped[list[Product]] = relationship(
        back_populates="shop", lazy="raise_on_sql"
    )
    shop_orders: Mapped[list[ShopOrder]] = relationship(
        back_populates="shop", lazy="raise_on_sql"
    )
