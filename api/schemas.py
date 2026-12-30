"""Pydantic request schemas for the BizPilot AI FastAPI server."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class LaunchRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=120)
    idea: str = Field(..., min_length=3, max_length=1000)
    category: str = Field(..., min_length=2, max_length=80)
    location: str = Field(default="Delhi", min_length=2, max_length=80)
    budget_inr: float = Field(..., gt=0)
    age_group: str = Field(default="18-25")
    gender: str = Field(default="All")
    platform: str = Field(default="Instagram")
    business_model: str = Field(default="auto")
    # Optional financial overrides at launch time
    selling_price_inr: Optional[float] = Field(default=None, gt=0)
    gst_rate_pct: Optional[float] = Field(default=None, ge=0, le=100)
    price_includes_gst: bool = True
    gst_registered: bool = True


class FinanceSimulateRequest(BaseModel):
    category: str = "Skincare"
    platform: str = "Instagram"
    budget_inr: float = Field(default=200000.0, gt=0)
    idea: str = ""
    business_model: str = "auto"
    benchmark_price_inr: Optional[float] = Field(default=None, gt=0)
    # Live React slider overrides
    selling_price_inr: Optional[float] = Field(default=None, gt=0)
    gst_rate_pct: Optional[float] = Field(default=None, ge=0, le=100)
    price_includes_gst: bool = True
    gst_registered: bool = True
    cogs_per_unit_inr: Optional[float] = Field(default=None, ge=0)
    cogs_pct: Optional[float] = Field(default=None, ge=0, le=100)
    packaging_per_unit_inr: Optional[float] = Field(default=None, ge=0)
    shipping_per_unit_inr: Optional[float] = Field(default=None, ge=0)
    platform_fee_pct: Optional[float] = Field(default=None, ge=0, le=100)
    platform_fee_fixed_inr: Optional[float] = Field(default=None, ge=0)
    platform_fee_base: Optional[str] = None
    platform_fee_includes_gateway: Optional[bool] = None
    payment_gateway_fee_pct: Optional[float] = Field(default=None, ge=0, le=100)
    monthly_fixed_cost_inr: Optional[float] = Field(default=None, ge=0)
    monthly_ad_spend_inr: Optional[float] = Field(default=None, ge=0)
    estimated_cac_inr: Optional[float] = Field(default=None, ge=0)
    estimated_new_customer_pct: Optional[float] = Field(default=None, ge=0, le=100)
    repeat_order_acquisition_cost_inr: Optional[float] = Field(default=None, ge=0)
    initial_monthly_orders: Optional[int] = Field(default=None, ge=0)
    monthly_growth_rate_pct: Optional[float] = Field(default=None, ge=-100, le=500)
    input_tax_credit_eligible: bool = True
    input_tax_credit_eligible_pct: Optional[float] = Field(default=None, ge=0, le=100)
    inventory_days: Optional[int] = Field(default=None, ge=0)
    receivable_days: Optional[int] = Field(default=None, ge=0)
    payable_days: Optional[int] = Field(default=None, ge=0)
    customer_payment_collection_delay_days: Optional[float] = Field(default=None, ge=0)
    supplier_payment_delay_days: Optional[float] = Field(default=None, ge=0)
    refunds_pct: Optional[float] = Field(default=None, ge=0, le=100)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class ProjectRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)


class RoadmapToggleRequest(BaseModel):
    completed: bool


class PricePredictRequest(BaseModel):
    category: str = "skincare"
    subcategory: str = "serum"
    website: str = "Amazon"
    form: str = "liquid"
    product_type: str = "Unknown"
    rating: float = Field(default=4.3, ge=1.0, le=5.0)
    review_count: int = Field(default=50, ge=0)
    has_ingredients: bool = True
