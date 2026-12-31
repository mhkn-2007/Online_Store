from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from src.models.product import Product
    from src.models.review import Review
    from src.models.shop_order import ShopOrder


class OrderItem(CreatedAtMixin, Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_quantity"),
        CheckConstraint("unit_price >= 0", name="ck_order_items_unit_price"),
        CheckConstraint(
            "subtotal = quantity * unit_price", name="ck_order_items_subtotal"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_order_id: Mapped[int] = mapped_column(ForeignKey("shop_orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    product_name: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[int] = mapped_column()
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    subtotal: Mapped[Decimal] = mapped_column(Numeric(18, 2))

    shop_order: Mapped[ShopOrder] = relationship(
        back_populates="items", lazy="raise_on_sql"
    )
    product: Mapped[Product] = relationship(lazy="raise_on_sql")
    review: Mapped[Review | None] = relationship(
        back_populates="order_item", lazy="raise_on_sql"
    )
