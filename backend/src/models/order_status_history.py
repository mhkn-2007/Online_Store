from typing import TYPE_CHECKING
from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.enums import OrderStatus, ShopOrderStatus, enum_type
from src.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from src.models.shop_order import ShopOrder
    from src.models.user import User


class OrderStatusHistory(CreatedAtMixin, Base):
    __tablename__ = "order_status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_order_id: Mapped[int] = mapped_column(ForeignKey("shop_orders.id"), index=True)
    status: Mapped[ShopOrderStatus] = mapped_column(enum_type(ShopOrderStatus))
    changed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(Text)

    shop_order: Mapped["ShopOrder"] = relationship(back_populates="status_history", lazy="raise_on_sql")
    changed_by_user: Mapped["User | None"] = relationship(lazy="raise_on_sql")
