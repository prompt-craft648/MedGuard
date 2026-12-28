"""Canonical 7-table SQLAlchemy ORM models."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now() -> datetime:
    """Return current UTC timestamp (naive UTC for SQLite DateTime compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class FamilyMember(Base):
    """家庭成员健康档案表 (family_members)."""

    __tablename__ = "family_members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), nullable=False)
    role = Column(String(20), nullable=False, default="member")  # admin / member / care
    age_group = Column(String(20), nullable=False, default="adult")  # adult / child / elder / pregnant
    allergies = Column(JSON, nullable=False, default=list)
    chronic_diseases = Column(JSON, nullable=False, default=list)
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utc_now)


class Medicine(Base):
    """标准药品知识库表 (medicines)."""

    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True)
    barcode = Column(String(32), unique=True, index=True, nullable=False)
    approval_number = Column(String(64), nullable=False, default="")
    name = Column(String(128), nullable=False)
    generic_name = Column(String(128), nullable=False, default="")
    specification = Column(String(64), nullable=False, default="")
    symptoms = Column(JSON, nullable=False, default=list)
    dosage_guide = Column(Text, nullable=False, default="")
    contraindicated_groups = Column(JSON, nullable=False, default=list)
    contraindicated_diseases = Column(JSON, nullable=False, default=list)

    ingredient_links = relationship(
        "MedicineIngredient",
        back_populates="medicine",
        cascade="all, delete-orphan",
    )
    inventory_items = relationship(
        "InventoryItem",
        back_populates="medicine",
        cascade="all, delete-orphan",
    )


class Ingredient(Base):
    """标准有效成分表 (ingredients)."""

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), unique=True, nullable=False, index=True)
    category = Column(String(64), nullable=False, default="")
    max_daily_dose_mg = Column(Float, nullable=True)
    risk_note = Column(Text, nullable=False, default="")

    medicine_links = relationship(
        "MedicineIngredient",
        back_populates="ingredient",
        cascade="all, delete-orphan",
    )


class MedicineIngredient(Base):
    """药品-成分多对多关联表 (medicine_ingredients)."""

    __tablename__ = "medicine_ingredients"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(Integer, ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    dose_per_unit_mg = Column(Float, nullable=False, default=0.0)
    unit_desc = Column(String(32), nullable=False, default="每片")

    medicine = relationship("Medicine", back_populates="ingredient_links")
    ingredient = relationship("Ingredient", back_populates="medicine_links")


class DDIRule(Base):
    """成分配伍禁忌规则表 (ddi_rules)."""

    __tablename__ = "ddi_rules"

    id = Column(Integer, primary_key=True, index=True)
    ingredient_a_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    ingredient_b_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    severity = Column(String(16), nullable=False, default="HIGH")  # HIGH / MEDIUM
    reaction_name = Column(String(128), nullable=False)
    advice = Column(Text, nullable=False)

    ingredient_a = relationship("Ingredient", foreign_keys=[ingredient_a_id])
    ingredient_b = relationship("Ingredient", foreign_keys=[ingredient_b_id])


class InventoryItem(Base):
    """家庭药箱实物库存表 (inventory_items)."""

    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(Integer, ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False)
    batch_no = Column(String(64), nullable=False, default="")
    quantity = Column(Integer, nullable=False, default=1)
    unit = Column(String(16), nullable=False, default="盒")
    expiry_date = Column(Date, nullable=False)
    location = Column(String(64), nullable=False, default="客厅药箱")
    status = Column(String(16), nullable=False, default="NORMAL")  # NORMAL / EXPIRING / EXPIRED / USED_UP
    created_at = Column(DateTime, nullable=False, default=utc_now)

    medicine = relationship("Medicine", back_populates="inventory_items")


class SafetyCheckLog(Base):
    """用药安全检测留痕记录表 (safety_check_logs)."""

    __tablename__ = "safety_check_logs"

    id = Column(Integer, primary_key=True, index=True)
    member_name = Column(String(64), nullable=False, default="未指定成员")
    checked_medicines = Column(JSON, nullable=False, default=list)
    overall_level = Column(String(16), nullable=False, default="SAFE")  # HIGH / MEDIUM / SAFE
    warning_count = Column(Integer, nullable=False, default=0)
    summary = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utc_now)
