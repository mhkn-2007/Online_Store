from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.connections.postgresql import Base
from src.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from src.models.product import Product


class ProductImage(CreatedAtMixin, Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    object_key: Mapped[str] = mapped_column(String(500))
    sort_order: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    product: Mapped[Product] = relationship(
        back_populates="images", lazy="raise_on_sql"
    )
