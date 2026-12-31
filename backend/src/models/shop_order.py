from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.enums import ShopOrderStatus, enum_type
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.order import Order
    from src.models.order_item import OrderItem
    from src.models.order_status_history import OrderStatusHistory
    from src.models.settlement import Settlement
    from src.models.shop import Shop
    from src.models.wallet_transaction import WalletTransaction


class ShopOrder(TimestampMixin, Base):
    __tablename__ = "shop_orders"
    __table_args__ = (
        UniqueConstraint("order_id", "shop_id", name="uq_shop_orders_order_shop"),
        CheckConstraint("items_total >= 0", name="ck_shop_orders_items_total"),
        CheckConstraint("shipping_cost >= 0", name="ck_shop_orders_shipping_cost"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"), index=True)
    status: Mapped[ShopOrderStatus] = mapped_column(
        enum_type(ShopOrderStatus),
        default=ShopOrderStatus.PENDING,
        server_default="pending",
    )
    items_total: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    shipping_cost: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), default=0, server_default=text("0")
    )
    tracking_code: Mapped[str | None] = mapped_column(String(100))

    order: Mapped[Order] = relationship(
        back_populates="shop_orders", lazy="raise_on_sql"
    )
    shop: Mapped[Shop] = relationship(back_populates="shop_orders", lazy="raise_on_sql")
    items: Mapped[list[OrderItem]] = relationship(
        back_populates="shop_order", lazy="raise_on_sql"
    )
    status_history: Mapped[list[OrderStatusHistory]] = relationship(
        back_populates="shop_order",
        order_by="OrderStatusHistory.id",
        lazy="raise_on_sql",
    )
    settlement: Mapped[Settlement | None] = relationship(
        back_populates="shop_order", lazy="raise_on_sql"
    )
    wallet_transactions: Mapped[list[WalletTransaction]] = relationship(
        back_populates="shop_order", lazy="raise_on_sql"
    )
