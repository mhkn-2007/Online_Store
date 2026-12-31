from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.enums import TransactionType, enum_type
from src.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from src.models.order import Order
    from src.models.shop_order import ShopOrder
    from src.models.wallet import Wallet


class WalletTransaction(CreatedAtMixin, Base):
    __tablename__ = "wallet_transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_wallet_transactions_amount"),
        Index(
            "uq_wallet_tx_order_payment",
            "order_id",
            unique=True,
            postgresql_where=text("type = 'payment'"),
        ),
        Index(
            "uq_wallet_tx_shop_order_type",
            "shop_order_id",
            "type",
            unique=True,
            postgresql_where=text("type IN ('refund', 'sale')"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), index=True)
    shop_order_id: Mapped[int | None] = mapped_column(
        ForeignKey("shop_orders.id"), index=True
    )
    type: Mapped[TransactionType] = mapped_column(enum_type(TransactionType))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    description: Mapped[str | None] = mapped_column(Text)

    wallet: Mapped[Wallet] = relationship(
        back_populates="transactions", lazy="raise_on_sql"
    )
    order: Mapped[Order | None] = relationship(
        back_populates="wallet_transactions", lazy="raise_on_sql"
    )
    shop_order: Mapped[ShopOrder | None] = relationship(
        back_populates="wallet_transactions", lazy="raise_on_sql"
    )
