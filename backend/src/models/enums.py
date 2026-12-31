from enum import StrEnum

from sqlalchemy import Enum


def enum_type(cls: type[StrEnum]) -> Enum:
    return Enum(
        cls,
        native_enum=False,
        create_constraint=True,
        length=30,
        values_callable=lambda items: [item.value for item in items],
    )


class UserRole(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"
    SELLER = "seller"


class CartStatus(StrEnum):
    ACTIVE = "active"
    ORDERED = "ordered"
    ABANDONED = "abandoned"


class OrderStatus(StrEnum):
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ShopOrderStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class TransactionType(StrEnum):
    DEPOSIT = "deposit"
    PAYMENT = "payment"
    REFUND = "refund"
    SALE = "sale"
    WITHDRAWAL = "withdrawal"


class SettlementStatus(StrEnum):
    PENDING = "pending"
    SETTLED = "settled"
    CANCELLED = "cancelled"
