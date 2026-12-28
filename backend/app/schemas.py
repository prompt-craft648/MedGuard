"""Pydantic v2 request and response schemas."""

from datetime import date, datetime
from typing import Annotated, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AgeGroup = Literal["adult", "child", "elder", "pregnant"]

MIN_EXPIRY_DATE = date(2000, 1, 1)
MAX_EXPIRY_DATE = date(2099, 12, 31)
MAX_INT32 = 2_147_483_647
MAX_TAG_ITEMS = 30
MAX_TAG_LEN = 32


def _validate_expiry_range(v: Optional[date]) -> Optional[date]:
    if v is None:
        return v
    if v < MIN_EXPIRY_DATE or v > MAX_EXPIRY_DATE:
        raise ValueError("有效期必须在 2000-01-01 至 2099-12-31 之间")
    return v


def _validate_trimmed_non_empty(v: Optional[str], field_label: str, max_len: int) -> Optional[str]:
    if v is None:
        return v
    stripped = v.strip()
    if not stripped:
        raise ValueError(f"{field_label}不能为空或全为空白字符")
    if len(stripped) > max_len:
        raise ValueError(f"{field_label}长度不能超过 {max_len} 个字符")
    return stripped


def _validate_tag_list(v: Optional[List[str]], field_label: str) -> Optional[List[str]]:
    if v is None:
        return v
    if len(v) > MAX_TAG_ITEMS:
        raise ValueError(f"{field_label}最多不能超过 {MAX_TAG_ITEMS} 项")
    for item in v:
        if not isinstance(item, str):
            raise ValueError(f"{field_label}中的每一项必须是字符串")
        if len(item) > MAX_TAG_LEN * 2 or len(item.strip()) > MAX_TAG_LEN:
            raise ValueError(f"{field_label}单项长度不能超过 {MAX_TAG_LEN} 个字符")
    return v


# ---------- Family Member ----------
class FamilyMemberBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    role: str = Field(default="member", min_length=1, max_length=32)  # admin / member / care
    age_group: AgeGroup = Field(default="adult")  # adult / child / elder / pregnant
    allergies: List[str] = Field(default_factory=list, max_length=MAX_TAG_ITEMS)
    chronic_diseases: List[str] = Field(default_factory=list, max_length=MAX_TAG_ITEMS)
    notes: str = Field(default="", max_length=500)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return _validate_trimmed_non_empty(v, "成员姓名", 64)

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        return _validate_trimmed_non_empty(v, "成员角色", 32)

    @field_validator("allergies")
    @classmethod
    def validate_allergies(cls, v: List[str]) -> List[str]:
        return _validate_tag_list(v, "过敏史")

    @field_validator("chronic_diseases")
    @classmethod
    def validate_chronic_diseases(cls, v: List[str]) -> List[str]:
        return _validate_tag_list(v, "慢病史")


class FamilyMemberCreate(FamilyMemberBase):
    pass


class FamilyMemberUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    role: Optional[str] = Field(default=None, min_length=1, max_length=32)
    age_group: Optional[AgeGroup] = None
    allergies: Optional[List[str]] = Field(default=None, max_length=MAX_TAG_ITEMS)
    chronic_diseases: Optional[List[str]] = Field(default=None, max_length=MAX_TAG_ITEMS)
    notes: Optional[str] = Field(default=None, max_length=500)

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_nulls(cls, data):
        if isinstance(data, dict):
            non_nullable = {"name", "role", "age_group", "allergies", "chronic_diseases", "notes"}
            for field in non_nullable:
                if field in data and data[field] is None:
                    raise ValueError(f"字段 {field} 不允许设置为 null")
        return data

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        return _validate_trimmed_non_empty(v, "成员姓名", 64)

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: Optional[str]) -> Optional[str]:
        return _validate_trimmed_non_empty(v, "成员角色", 32)

    @field_validator("allergies")
    @classmethod
    def validate_allergies(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        return _validate_tag_list(v, "过敏史")

    @field_validator("chronic_diseases")
    @classmethod
    def validate_chronic_diseases(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        return _validate_tag_list(v, "慢病史")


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
    expiry_date_unverified: bool = False
    expiry_date_is_past: bool = False
    ambiguous_candidates: List[str] = Field(default_factory=list)
    confidence: float
    needs_manual_confirm: bool = True
    note: str


# ---------- Inventory ----------
class InventoryCreate(BaseModel):
    medicine_id: int = Field(..., ge=1, le=MAX_INT32)
    batch_no: str = Field(default="", max_length=64)
    quantity: int = Field(default=1, ge=0, le=9999)
    unit: str = Field(default="盒", min_length=1, max_length=16)
    expiry_date: date
    location: str = Field(default="客厅药箱", max_length=64)

    @field_validator("expiry_date")
    @classmethod
    def validate_expiry_date(cls, v: date) -> date:
        return _validate_expiry_range(v)

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: str) -> str:
        return _validate_trimmed_non_empty(v, "包装单位", 16)


class InventoryUpdate(BaseModel):
    batch_no: Optional[str] = Field(default=None, max_length=64)
    quantity: Optional[int] = Field(default=None, ge=0, le=9999)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=16)
    expiry_date: Optional[date] = None
    location: Optional[str] = Field(default=None, max_length=64)

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_nulls(cls, data):
        if isinstance(data, dict):
            non_nullable = {
                "batch_no",
                "quantity",
                "unit",
                "expiry_date",
                "location",
                "medicine_id",
            }
            for field in non_nullable:
                if field in data and data[field] is None:
                    raise ValueError(f"字段 {field} 不允许设置为 null")
        return data

    @field_validator("expiry_date")
    @classmethod
    def validate_expiry_date(cls, v: Optional[date]) -> Optional[date]:
        return _validate_expiry_range(v)

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: Optional[str]) -> Optional[str]:
        return _validate_trimmed_non_empty(v, "包装单位", 16)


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
    member_id: Optional[int] = Field(default=None, ge=1, le=MAX_INT32)
    inventory_item_ids: List[Annotated[int, Field(ge=1, le=MAX_INT32)]] = Field(
        ..., min_length=1, max_length=50
    )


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
    adjusted_max_daily_dose_mg: Optional[float] = None
    estimated_doses_per_day: int = 3
    single_dose_ratio_pct: float
    daily_3x_ratio_pct: float
    is_duplicate: bool
    involved_medicines: List[str] = Field(default_factory=list)


class ConflictCheckResponse(BaseModel):
    overall_level: str  # HIGH / MEDIUM / SAFE
    member_name: Optional[str] = None
    member_layer_skipped: bool = False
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
