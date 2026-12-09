"""B-Power platform: SQLAlchemy models.

One model layer serves both SQLite (local dev) and PostgreSQL (Supabase deploy).
Only Postgres-compatible constructs are used: Numeric for money, Enum stored as
VARCHAR+CHECK on SQLite and native enum on Postgres, timezone-aware datetimes.
"""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text,
    UniqueConstraint, func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


ROLE_CUSTOMER = "customer"
ROLE_VENDOR = "vendor"
ROLE_ADMIN = "admin"
ROLES = (ROLE_CUSTOMER, ROLE_VENDOR, ROLE_ADMIN)

VENDOR_PENDING = "pending"
VENDOR_APPROVED = "approved"
VENDOR_REJECTED = "rejected"

ORDER_PLACED = "placed"
ORDER_CONFIRMED = "confirmed"
ORDER_SHIPPED = "shipped"
ORDER_DELIVERED = "delivered"
ORDER_CANCELLED = "cancelled"
ORDER_STATUSES = (ORDER_PLACED, ORDER_CONFIRMED, ORDER_SHIPPED, ORDER_DELIVERED, ORDER_CANCELLED)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(Enum(*ROLES, name="user_role"), default=ROLE_CUSTOMER, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    vendor = relationship("Vendor", back_populates="user", uselist=False)
    orders = relationship("Order", back_populates="user")


class Vendor(Base):
    """Vendor profile: 1:1 with a vendor-role user. Status gates listing."""
    __tablename__ = "vendors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    store_name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(4, 3), default=Decimal("0.10"))  # 10%
    status: Mapped[str] = mapped_column(
        Enum(VENDOR_PENDING, VENDOR_APPROVED, VENDOR_REJECTED, name="vendor_status"),
        default=VENDOR_PENDING, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    user = relationship("User", back_populates="vendor")
    products = relationship("Product", back_populates="vendor")


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")

    products = relationship("Product", back_populates="category")


class Product(Base):
    """Catalogue product. vendor_id NULL = compare-only product (not sold here);
    set = marketplace product owned by that vendor."""
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vendor_id: Mapped[int | None] = mapped_column(ForeignKey("vendors.id"), nullable=True, index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(100), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    unit: Mapped[str] = mapped_column(String(50), default="")  # e.g. "500ml", "1kg"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    vendor = relationship("Vendor", back_populates="products")
    category = relationship("Category", back_populates="products")
    inventory = relationship("Inventory", back_populates="product", uselist=False,
                             cascade="all, delete-orphan")
    prices = relationship("ProductPrice", back_populates="product", cascade="all, delete-orphan")


class Inventory(Base):
    """Stock kept apart from Product so stock updates don't touch the product row."""
    __tablename__ = "inventory"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), unique=True, nullable=False)
    stock_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    low_stock_at: Mapped[int] = mapped_column(Integer, default=5)

    product = relationship("Product", back_populates="inventory")


class Platform(Base):
    """Quick-commerce platform whose prices we compare (Blinkit, Zepto, ...)."""
    __tablename__ = "platforms"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    delivery_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    avg_delivery_min: Mapped[int] = mapped_column(Integer, default=15)

    prices = relationship("ProductPrice", back_populates="platform")


class ProductPrice(Base):
    """One price observation: product X on platform Y at a point in time.

    source: "mock" (seed data) or "live" (verified by a real read — see
    app/extraction/live_prices_2026_12_09.py). variant_note records exactly
    which variant was found when the platform does not sell the canonical
    pack (e.g. Maggi only as a 280g pack). comparable=False when the observed
    pack cannot be expressed per canonical unit (e.g. bananas sold per 3 pcs,
    not per kg) — such rows are shown but excluded from lowest-price maths.
    """
    __tablename__ = "product_prices"
    __table_args__ = (UniqueConstraint("product_id", "platform_id", name="uq_product_platform"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    mrp: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    discount_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0"))
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True)
    delivery_eta_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    source: Mapped[str] = mapped_column(String(10), default="mock", nullable=False)
    variant_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    comparable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    product = relationship("Product", back_populates="prices")
    platform = relationship("Platform", back_populates="prices")


class Order(Base):
    """Customer-facing order: one checkout, one payment, possibly many vendors."""
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(Enum(*ORDER_STATUSES, name="order_status"),
                                        default=ORDER_PLACED, nullable=False)
    payment_method: Mapped[str] = mapped_column(String(20), default="cod")
    address: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    user = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    vendor_orders = relationship("VendorOrder", back_populates="order", cascade="all, delete-orphan")
    payment = relationship("Payment", back_populates="order", uselist=False, cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), nullable=False, index=True)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product")


class VendorOrder(Base):
    """Sub-order: one per vendor inside a customer order (order splitting)."""
    __tablename__ = "vendor_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False, index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), nullable=False, index=True)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(Enum(*ORDER_STATUSES, name="order_status"),
                                        default=ORDER_PLACED, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    order = relationship("Order", back_populates="vendor_orders")
    vendor = relationship("Vendor")
    commission = relationship("Commission", back_populates="vendor_order", uselist=False,
                              cascade="all, delete-orphan")


class Payment(Base):
    """Mock payment record — no real money moves in this assignment build."""
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), unique=True, nullable=False)
    method: Mapped[str] = mapped_column(String(20), default="cod")
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    txn_ref: Mapped[str] = mapped_column(String(100), default="")

    order = relationship("Order", back_populates="payment")


class Commission(Base):
    """Platform commission on one vendor sub-order. Settled by admin on payout."""
    __tablename__ = "commissions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vendor_order_id: Mapped[int] = mapped_column(ForeignKey("vendor_orders.id"), unique=True, nullable=False)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), nullable=False, index=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | settled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    vendor_order = relationship("VendorOrder", back_populates="commission")
    vendor = relationship("Vendor")
