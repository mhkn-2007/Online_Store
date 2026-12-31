from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.user import User
    from src.models.wallet_transaction import WalletTransaction


class Wallet(TimestampMixin, Base):
    __tablename__ = "wallets"
    __table_args__ = (CheckConstraint("balance >= 0", name="ck_wallets_balance"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), default=0, server_default=text("0")
    )

    user: Mapped[User] = relationship(back_populates="wallet", lazy="raise_on_sql")
    transactions: Mapped[list[WalletTransaction]] = relationship(
        back_populates="wallet", lazy="raise_on_sql"
    )
