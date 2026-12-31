from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, Text, text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.category import Category
    from src.models.product_image import ProductImage
    from src.models.review import Review
    from src.models.shop import Shop


class Product(TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price"),
        CheckConstraint("stock >= 0", name="ck_products_stock"),
        CheckConstraint("sales_count >= 0", name="ck_products_sales_count"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    stock: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    sales_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())

    shop: Mapped[Shop] = relationship(back_populates="products", lazy="raise_on_sql")
    category: Mapped[Category] = relationship(
        back_populates="products", lazy="raise_on_sql"
    )
    images: Mapped[list[ProductImage]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.sort_order",
        lazy="raise_on_sql",
    )
    reviews: Mapped[list[Review]] = relationship(
        back_populates="product", lazy="raise_on_sql"
    )
