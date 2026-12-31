from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: str = "admin"
    institution_name: Optional[str] = "National Institute Demo Canteen"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    institution_id: int
    is_active: bool

    class Config:
        from_attributes = True


class CategoryOut(BaseModel):
    id: int
    name: str
    description: str
    meal_period: str

    class Config:
        from_attributes = True


class RecipeIngredientIn(BaseModel):
    ingredient_id: int
    quantity_per_serving: float = Field(..., gt=0)


class RecipeIngredientOut(BaseModel):
    id: int
    ingredient_id: int
    ingredient_name: str
    unit: str
    quantity_per_serving: float


class MenuItemBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str = ""
    category_id: int
    selling_price: float = Field(..., gt=0)
    cost_price: float = Field(0.0, ge=0)
    is_available: bool = True
    is_vegetarian: bool = True
    prep_time_mins: int = 15
    image_url: str = ""


class MenuItemCreate(MenuItemBase):
    recipe_ingredients: List[RecipeIngredientIn] = []


class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    selling_price: Optional[float] = Field(None, gt=0)
    cost_price: Optional[float] = Field(None, ge=0)
    is_available: Optional[bool] = None
    is_vegetarian: Optional[bool] = None
    prep_time_mins: Optional[int] = None
    image_url: Optional[str] = None
    recipe_ingredients: Optional[List[RecipeIngredientIn]] = None


class MenuItemOut(MenuItemBase):
    id: int
    category_name: str = ""
    created_at: datetime
    recipe_ingredients: List[RecipeIngredientOut] = []
    total_sold_30d: int = 0
    revenue_30d: float = 0.0

    class Config:
        from_attributes = True


class IngredientBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    unit: str = Field(..., min_length=1, max_length=30)
    current_stock: float = Field(..., ge=0)
    min_threshold: float = Field(..., ge=0)
    max_threshold: float = Field(200.0, gt=0)
    cost_per_unit: float = Field(..., ge=0)
    supplier: str = ""


class IngredientCreate(IngredientBase):
    pass


class IngredientAdjust(BaseModel):
    tx_type: str  # purchase, consumption, adjustment, waste
    quantity: float = Field(..., gt=0)
    unit_cost: Optional[float] = None
    notes: str = ""


class IngredientOut(IngredientBase):
    id: int
    status: str = "Healthy"
    last_updated: datetime

    class Config:
        from_attributes = True


class InventoryTxOut(BaseModel):
    id: int
    ingredient_id: int
    ingredient_name: str
    tx_type: str
    quantity: float
    unit_cost: float
    notes: str
    created_at: datetime


class SaleItemIn(BaseModel):
    menu_item_id: int
    quantity: int = Field(..., gt=0)


class SaleCreate(BaseModel):
    items: List[SaleItemIn]
    payment_method: str = "UPI"
    sold_at: Optional[datetime] = None


class SaleItemOut(BaseModel):
    menu_item_id: int
    menu_item_name: str
    quantity: int
    unit_price: float
    line_total: float


class SaleOut(BaseModel):
    id: int
    transaction_ref: str
    sold_at: datetime
    total_amount: float
    payment_method: str
    status: str
    items: List[SaleItemOut] = []


class WasteCreate(BaseModel):
    menu_item_id: int
    waste_date: date
    prepared_qty: int = Field(..., ge=0)
    sold_qty: int = Field(..., ge=0)
    leftover_qty: int = Field(..., ge=0)
    discarded_qty: int = Field(..., ge=0)
    reason: str = "Overpreparation"


class WasteOut(BaseModel):
    id: int
    menu_item_id: int
    menu_item_name: str
    category_name: str
    waste_date: date
    prepared_qty: int
    sold_qty: int
    leftover_qty: int
    discarded_qty: int
    waste_pct: float
    estimated_cost: float
    reason: str


class PrepCreate(BaseModel):
    menu_item_id: int
    prep_date: date
    actual_prepared: int = Field(..., ge=0)
    notes: str = ""
    status: str = "Confirmed"


class WhatIfInput(BaseModel):
    menu_item_id: Optional[int] = None
    demand_change_pct: float = 0.0
    prep_change_pct: float = 0.0
    price_change_pct: float = 0.0
    ingredient_cost_change_pct: float = 0.0
    safety_buffer_pct: float = 10.0


class SettingsUpdate(BaseModel):
    institution_name: Optional[str] = None
    safety_buffer_pct: Optional[float] = Field(None, ge=0, le=50)
