from typing import TYPE_CHECKING
from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.cart import Cart
    from src.models.product import Product


class CartItem(TimestampMixin, Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "product_id", name="uq_cart_items_cart_product"),
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cart_id: Mapped[int] = mapped_column(ForeignKey("carts.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    quantity: Mapped[int] = mapped_column()

    cart: Mapped["Cart"] = relationship(back_populates="items", lazy="raise_on_sql")
    product: Mapped["Product"] = relationship(lazy="raise_on_sql")
