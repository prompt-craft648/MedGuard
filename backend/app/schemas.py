"""Pydantic v2 request and response schemas."""

from datetime import date, datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ---------- Family Member ----------
class FamilyMemberBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    role: str = Field(default="member")  # admin / member / care
    age_group: str = Field(default="adult")  # adult / child / elder / pregnant
    allergies: List[str] = Field(default_factory=list)
    chronic_diseases: List[str] = Field(default_factory=list)
    notes: str = Field(default="")


class FamilyMemberCreate(FamilyMemberBase):
    pass


class FamilyMemberUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    age_group: Optional[str] = None
    allergies: Optional[List[str]] = None
    chronic_diseases: Optional[List[str]] = None
    notes: Optional[str] = None


class FamilyMemberOut(FamilyMemberBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------- Ingredient & Medicine ----------
class IngredientBrief(BaseModel):
    id: int
    name: str
    category: str
    max_daily_dose_mg: Optional[float] = None
    dose_per_unit_mg: float
    unit_desc: str


class MedicineOut(BaseModel):
    id: int
    barcode: str
    approval_number: str
    name: str
    generic_name: str
    specification: str
    symptoms: List[str]
    dosage_guide: str
    contraindicated_groups: List[str]
    contraindicated_diseases: List[str]
    ingredients: List[IngredientBrief] = Field(default_factory=list)


class BarcodeScanOut(BaseModel):
    found: bool
    barcode: str
    medicine: Optional[MedicineOut] = None
    message: str


class OCRDraftOut(BaseModel):
    matched_medicine_id: Optional[int] = None
    name: str
    generic_name: str = ""
    approval_number: str = ""
    barcode: str = ""
    expiry_date: Optional[date] = None
    confidence: float
    needs_manual_confirm: bool = True
    note: str


# ---------- Inventory ----------
class InventoryCreate(BaseModel):
    medicine_id: int
    batch_no: str = ""
    quantity: int = Field(default=1, ge=0)
    unit: str = "盒"
    expiry_date: date
    location: str = "客厅药箱"


class InventoryUpdate(BaseModel):
    batch_no: Optional[str] = None
    quantity: Optional[int] = Field(default=None, ge=0)
    unit: Optional[str] = None
    expiry_date: Optional[date] = None
    location: Optional[str] = None


class InventoryItemOut(BaseModel):
    id: int
    medicine_id: int
    batch_no: str
    quantity: int
    unit: str
    expiry_date: date
    location: str
    status: str
    days_left: int
    created_at: datetime
    medicine: MedicineOut


class BatchClearExpiredOut(BaseModel):
    deleted_count: int
    deleted_ids: List[int] = Field(default_factory=list)


# ---------- Safety / Conflict Engine ----------
class ConflictCheckRequest(BaseModel):
    member_id: Optional[int] = None
    inventory_item_ids: List[int] = Field(..., min_length=1)


class ConflictWarning(BaseModel):
    layer: str  # EXPIRY / DUPLICATE_INGREDIENT / DDI / PATIENT_CONTRAINDICATION
    severity: str  # HIGH / MEDIUM
    title: str
    detail: str
    involved_medicines: List[str] = Field(default_factory=list)
    advice: str


class IngredientDoseSummary(BaseModel):
    ingredient_name: str
    total_unit_dose_mg: float
    max_daily_dose_mg: float
    single_dose_ratio_pct: float
    daily_3x_ratio_pct: float
    is_duplicate: bool
    involved_medicines: List[str] = Field(default_factory=list)


class ConflictCheckResponse(BaseModel):
    overall_level: str  # HIGH / MEDIUM / SAFE
    member_name: Optional[str] = None
    checked_medicines: List[str]
    warnings: List[ConflictWarning]
    dose_summaries: List[IngredientDoseSummary] = Field(default_factory=list)
    disclaimer: str


class SafetyCheckLogOut(BaseModel):
    id: int
    member_name: str
    checked_medicines: List[str]
    overall_level: str
    warning_count: int
    summary: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class FilteredOutItem(BaseModel):
    inventory_item: InventoryItemOut
    reason: str


class SymptomRecommendResponse(BaseModel):
    symptom: str
    member_name: Optional[str] = None
    recommended: List[InventoryItemOut]
    filtered_out: List[FilteredOutItem]
    disclaimer: str


# ---------- Dashboard ----------
class DashboardSummaryOut(BaseModel):
    total_items: int
    normal_count: int
    expiring_count: int
    expired_count: int
    used_up_count: int
    member_count: int
    high_risk_intercept_count: int = 0
    alert_items: List[InventoryItemOut]
    recent_logs: List[SafetyCheckLogOut] = Field(default_factory=list)
    total_catalog_count: int = 0
    total_ddi_rules_count: int = 0
    expiring_7d_count: int = 0
    location_counts: Dict[str, int] = Field(default_factory=dict)
