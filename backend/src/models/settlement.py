from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.enums import SettlementStatus, enum_type
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.shop_order import ShopOrder


class Settlement(TimestampMixin, Base):
    __tablename__ = "settlements"
    __table_args__ = (
        CheckConstraint("commission_amount >= 0", name="ck_settlements_commission"),
        CheckConstraint("net_amount >= 0", name="ck_settlements_net"),
        CheckConstraint(
            "net_amount = gross_amount - commission_amount", name="ck_settlements_calc"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_order_id: Mapped[int] = mapped_column(
        ForeignKey("shop_orders.id"), unique=True
    )
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    net_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    status: Mapped[SettlementStatus] = mapped_column(
        enum_type(SettlementStatus),
        default=SettlementStatus.PENDING,
        server_default="pending",
    )
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    shop_order: Mapped[ShopOrder] = relationship(
        back_populates="settlement", lazy="raise_on_sql"
    )
