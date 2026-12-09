"""Pydantic schemas: every request/response body is validated here."""
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

# ---------- auth ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=100)
    role: str = "customer"

    @field_validator("role")
    @classmethod
    def _role(cls, v):
        if v not in ("customer", "vendor"):
            raise ValueError("role must be customer or vendor (admin is seeded, never self-registered)")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str

    class Config:
        from_attributes = True


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- compare ----------
class PlatformPriceOut(BaseModel):
    platform: str
    price: Decimal
    mrp: Optional[Decimal] = None
    discount_pct: Decimal
    in_stock: bool
    delivery_eta_min: Optional[int] = None
    fetched_at: datetime


class CompareProductOut(BaseModel):
    id: int
    name: str
    brand: str
    unit: str
    image_url: str
    category: Optional[str] = None
    prices: list[PlatformPriceOut]
    lowest_price: Optional[Decimal] = None
    lowest_platform: Optional[str] = None
    last_updated: Optional[datetime] = None


# ---------- shop ----------
class CategoryOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str = ""

    class Config:
        from_attributes = True


class CategoryIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = ""


class ShopProductOut(BaseModel):
    id: int
    name: str
    brand: str
    unit: str
    description: str
    image_url: str
    category: Optional[str] = None
    vendor: Optional[str] = None
    vendor_id: Optional[int] = None
    price: Decimal
    mrp: Optional[Decimal] = None
    stock_qty: int
    in_stock: bool

    class Config:
        from_attributes = True


class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    brand: str = ""
    description: str = ""
    image_url: str = ""
    unit: str = ""
    category_id: Optional[int] = None
    price: Decimal = Field(gt=0)
    mrp: Optional[Decimal] = Field(default=None, gt=0)
    stock_qty: int = Field(default=0, ge=0)


# ---------- orders ----------
class CheckoutItemIn(BaseModel):
    product_id: int
    qty: int = Field(ge=1, le=10)


class CheckoutIn(BaseModel):
    items: list[CheckoutItemIn] = Field(min_length=1)
    address: str = Field(min_length=5, max_length=500)
    payment_method: str = "cod"

    @field_validator("payment_method")
    @classmethod
    def _pm(cls, v):
        if v not in ("cod", "upi", "card"):
            raise ValueError("payment_method must be cod, upi or card")
        return v


# ---------- vendor ----------
class VendorRegisterIn(BaseModel):
    store_name: str = Field(min_length=2, max_length=150)
    description: str = ""


class VendorOut(BaseModel):
    id: int
    store_name: str
    description: str
    commission_rate: Decimal
    status: str
    owner_name: str = ""
    owner_email: str = ""

    class Config:
        from_attributes = True


class OrderStatusIn(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def _st(cls, v):
        from .models import ORDER_STATUSES
        if v not in ORDER_STATUSES:
            raise ValueError(f"status must be one of {ORDER_STATUSES}")
        return v
