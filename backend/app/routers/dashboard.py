"""Dashboard summary endpoint."""

from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.engine.conflict_engine import serialize_inventory_item
from app.models import (
    DDIRule,
    FamilyMember,
    InventoryItem,
    Medicine,
    MedicineIngredient,
    SafetyCheckLog,
)
from app.schemas import DashboardSummaryOut, SafetyCheckLogOut

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryOut)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Return inventory status counts, member count, catalog stats, recent logs, and alerts."""
    items = (
        db.query(InventoryItem)
        .options(
            joinedload(InventoryItem.medicine)
            .joinedload(Medicine.ingredient_links)
            .joinedload(MedicineIngredient.ingredient)
        )
        .all()
    )
    serialized = [serialize_inventory_item(it) for it in items]

    normal_count = sum(1 for x in serialized if x.status == "NORMAL")
    expiring_count = sum(1 for x in serialized if x.status == "EXPIRING")
    expired_count = sum(1 for x in serialized if x.status == "EXPIRED")
    used_up_count = sum(1 for x in serialized if x.status == "USED_UP")
    expiring_7d_count = sum(
        1 for x in serialized if x.status == "EXPIRING" and x.days_left <= 7
    )

    member_count = db.query(FamilyMember).count()
    high_risk_intercept_count = (
        db.query(SafetyCheckLog).filter(SafetyCheckLog.overall_level == "HIGH").count()
    )
    total_catalog_count = db.query(Medicine).count()
    total_ddi_rules_count = db.query(DDIRule).count()

    recent_log_rows = (
        db.query(SafetyCheckLog)
        .order_by(SafetyCheckLog.id.desc())
        .limit(5)
        .all()
    )
    recent_logs = [SafetyCheckLogOut.model_validate(log) for log in recent_log_rows]

    location_counter = Counter(
        (x.location or "").strip() or "未分类位置" for x in serialized
    )
    location_counts = dict(location_counter.most_common())

    alert_items = [x for x in serialized if x.status in ("EXPIRED", "EXPIRING")]
    alert_items.sort(key=lambda x: x.days_left)

    return DashboardSummaryOut(
        total_items=len(serialized),
        normal_count=normal_count,
        expiring_count=expiring_count,
        expired_count=expired_count,
        used_up_count=used_up_count,
        member_count=member_count,
        high_risk_intercept_count=high_risk_intercept_count,
        alert_items=alert_items,
        recent_logs=recent_logs,
        total_catalog_count=total_catalog_count,
        total_ddi_rules_count=total_ddi_rules_count,
        expiring_7d_count=expiring_7d_count,
        location_counts=location_counts,
    )
