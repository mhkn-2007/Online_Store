from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.enums import OrderStatus, enum_type
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.payment import Payment
    from src.models.shop_order import ShopOrder
    from src.models.user import User
    from src.models.wallet_transaction import WalletTransaction


class Order(TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_orders_total_amount"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[OrderStatus] = mapped_column(
        enum_type(OrderStatus),
        default=OrderStatus.PENDING_PAYMENT,
        server_default="pending_payment",
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    recipient_name: Mapped[str] = mapped_column(String(150))
    recipient_phone: Mapped[str] = mapped_column(String(20))
    province: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100))
    full_address: Mapped[str] = mapped_column(String(500))
    postal_code: Mapped[str] = mapped_column(String(20))

    user: Mapped[User] = relationship(back_populates="orders", lazy="raise_on_sql")
    shop_orders: Mapped[list[ShopOrder]] = relationship(
        back_populates="order", lazy="raise_on_sql"
    )
    payments: Mapped[list[Payment]] = relationship(
        back_populates="order", lazy="raise_on_sql"
    )
    wallet_transactions: Mapped[list[WalletTransaction]] = relationship(
        back_populates="order", lazy="raise_on_sql"
    )
