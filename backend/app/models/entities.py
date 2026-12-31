from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Text, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    kitchen_manager = "kitchen_manager"
    management = "management"
    student = "student"


class PaymentMethod(str, enum.Enum):
    upi = "UPI"
    cash = "Cash"
    card = "Card"
    campus_wallet = "Campus Wallet"


class InventoryTxType(str, enum.Enum):
    purchase = "purchase"
    consumption = "consumption"
    adjustment = "adjustment"
    waste = "waste"


class Institution(Base):
    __tablename__ = "institutions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    currency = Column(String(10), default="INR")
    safety_buffer_pct = Column(Float, default=10.0)
    is_demo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    full_name = Column(String(150), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.admin, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    institution = relationship("Institution")


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255), default="")
    meal_period = Column(String(50), default="All Day")  # Breakfast, Lunch, Snacks, Beverages


class MenuItem(Base):
    __tablename__ = "menu_items"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    name = Column(String(150), nullable=False, index=True)
    description = Column(Text, default="")
    selling_price = Column(Float, nullable=False)
    cost_price = Column(Float, nullable=False, default=0.0)
    is_available = Column(Boolean, default=True)
    is_vegetarian = Column(Boolean, default=True)
    prep_time_mins = Column(Integer, default=15)
    image_url = Column(String(500), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    category = relationship("Category")
    recipe_ingredients = relationship("RecipeIngredient", back_populates="menu_item", cascade="all, delete-orphan")


class Ingredient(Base):
    __tablename__ = "ingredients"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    name = Column(String(150), nullable=False, index=True)
    unit = Column(String(30), nullable=False)  # kg, L, pcs, g
    current_stock = Column(Float, nullable=False, default=0.0)
    min_threshold = Column(Float, nullable=False, default=10.0)
    max_threshold = Column(Float, nullable=False, default=200.0)
    cost_per_unit = Column(Float, nullable=False, default=0.0)
    supplier = Column(String(200), default="")
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    id = Column(Integer, primary_key=True, index=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    quantity_per_serving = Column(Float, nullable=False)

    menu_item = relationship("MenuItem", back_populates="recipe_ingredients")
    ingredient = relationship("Ingredient")


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"
    id = Column(Integer, primary_key=True, index=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    tx_type = Column(SAEnum(InventoryTxType), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_cost = Column(Float, default=0.0)
    notes = Column(String(300), default="")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    ingredient = relationship("Ingredient")


class Sale(Base):
    __tablename__ = "sales"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    transaction_ref = Column(String(50), unique=True, index=True, nullable=False)
    sold_at = Column(DateTime, default=datetime.utcnow, index=True)
    total_amount = Column(Float, nullable=False)
    payment_method = Column(String(50), default="UPI")
    status = Column(String(30), default="Completed")
    is_demo = Column(Boolean, default=False)

    items = relationship("SaleItem", back_populates="sale", cascade="all, delete-orphan")


class SaleItem(Base):
    __tablename__ = "sale_items"
    id = Column(Integer, primary_key=True, index=True)
    sale_id = Column(Integer, ForeignKey("sales.id", ondelete="CASCADE"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)

    sale = relationship("Sale", back_populates="items")
    menu_item = relationship("MenuItem")


class PreparationRecord(Base):
    __tablename__ = "preparation_records"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    prep_date = Column(Date, nullable=False, index=True)
    predicted_demand = Column(Integer, default=0)
    recommended_qty = Column(Integer, default=0)
    actual_prepared = Column(Integer, nullable=False)
    actual_sold = Column(Integer, default=0)
    notes = Column(String(300), default="")
    status = Column(String(30), default="Confirmed")  # Planned, Confirmed, Completed
    created_at = Column(DateTime, default=datetime.utcnow)

    menu_item = relationship("MenuItem")


class WasteRecord(Base):
    __tablename__ = "waste_records"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    waste_date = Column(Date, nullable=False, index=True)
    prepared_qty = Column(Integer, nullable=False)
    sold_qty = Column(Integer, nullable=False)
    leftover_qty = Column(Integer, nullable=False)
    discarded_qty = Column(Integer, nullable=False)
    estimated_cost = Column(Float, nullable=False, default=0.0)
    reason = Column(String(200), default="Overpreparation")
    created_at = Column(DateTime, default=datetime.utcnow)

    menu_item = relationship("MenuItem")


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    forecast_date = Column(Date, nullable=False, index=True)
    predicted_demand = Column(Float, nullable=False)
    lower_bound = Column(Float, nullable=True)
    upper_bound = Column(Float, nullable=True)
    historical_avg = Column(Float, default=0.0)
    recommended_prep = Column(Integer, nullable=False)
    model_used = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    menu_item = relationship("MenuItem")
