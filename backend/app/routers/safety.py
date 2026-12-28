"""Medication safety conflict checking & symptom-based recommendation endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import case
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.engine.conflict_engine import check_conflicts, recommend_by_symptom
from app.models import DDIRule, FamilyMember, InventoryItem, SafetyCheckLog
from app.schemas import (
    ConflictCheckRequest,
    ConflictCheckResponse,
    SafetyCheckLogOut,
    SymptomRecommendResponse,
)

router = APIRouter(prefix="/api/safety", tags=["Medication Safety"])


class DDIRuleOut(BaseModel):
    id: int
    ingredient_a: str
    ingredient_b: str
    severity: str
    reaction_name: str
    advice: str


class SafetyLogsClearOut(BaseModel):
    deleted_count: int


def _ensure_member_exists(db: Session, member_id: Optional[int]) -> None:
    """Reject unknown member ids instead of silently degrading to anonymous check."""
    if member_id is None:
        return
    exists = db.query(FamilyMember.id).filter(FamilyMember.id == member_id).first()
    if not exists:
        raise HTTPException(status_code=404, detail=f"家庭成员不存在：{member_id}")


def _ensure_items_exist(db: Session, item_ids) -> None:
    """Reject unknown inventory ids; otherwise a typo would silently return SAFE."""
    unique_ids = list(dict.fromkeys(item_ids))
    found = {
        row[0]
        for row in db.query(InventoryItem.id).filter(InventoryItem.id.in_(unique_ids)).all()
    }
    missing = [i for i in unique_ids if i not in found]
    if missing:
        raise HTTPException(status_code=404, detail=f"药箱库存记录不存在：{missing}")


@router.post("/check-conflict", response_model=ConflictCheckResponse)
def api_check_conflict(payload: ConflictCheckRequest, db: Session = Depends(get_db)):
    """Run 4-layer deterministic safety check on selected household medicines and record log."""
    _ensure_member_exists(db, payload.member_id)
    _ensure_items_exist(db, payload.inventory_item_ids)
    result = check_conflicts(db, payload.member_id, payload.inventory_item_ids)

    summary_text = (
        result.warnings[0].title
        if result.warnings
        else "未发现已知规则冲突（请仍核对药品说明书）"
    )
    db.add(
        SafetyCheckLog(
            member_name=result.member_name or "未指定成员",
            checked_medicines=result.checked_medicines,
            overall_level=result.overall_level,
            warning_count=len(result.warnings),
            summary=summary_text,
        )
    )
    db.commit()
    return result


@router.get("/ddi-rules", response_model=List[DDIRuleOut])
def api_list_ddi_rules(db: Session = Depends(get_db)):
    """Return all DDI rules ordered by severity (HIGH first) then id asc."""
    severity_rank = case(
        (DDIRule.severity == "HIGH", 0),
        (DDIRule.severity == "MEDIUM", 1),
        else_=2,
    )
    rules = (
        db.query(DDIRule)
        .options(joinedload(DDIRule.ingredient_a), joinedload(DDIRule.ingredient_b))
        .order_by(severity_rank.asc(), DDIRule.id.asc())
        .all()
    )
    return [
        DDIRuleOut(
            id=rule.id,
            ingredient_a=rule.ingredient_a.name if rule.ingredient_a else "",
            ingredient_b=rule.ingredient_b.name if rule.ingredient_b else "",
            severity=rule.severity,
            reaction_name=rule.reaction_name,
            advice=rule.advice,
        )
        for rule in rules
    ]


@router.get("/logs", response_model=List[SafetyCheckLogOut])
def api_list_safety_logs(
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Return recent medication safety check logs ordered from newest to oldest."""
    return db.query(SafetyCheckLog).order_by(SafetyCheckLog.id.desc()).limit(limit).all()


@router.delete("/logs", response_model=SafetyLogsClearOut)
def api_clear_safety_logs(db: Session = Depends(get_db)):
    """Clear all recorded medication safety check logs."""
    deleted_count = db.query(SafetyCheckLog).delete(synchronize_session=False)
    db.commit()
    return SafetyLogsClearOut(deleted_count=deleted_count)


@router.delete("/logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def api_delete_safety_log(log_id: int, db: Session = Depends(get_db)):
    """Delete a single medication safety check log entry."""
    log = db.query(SafetyCheckLog).filter(SafetyCheckLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail=f"安全检测记录不存在：{log_id}")
    db.delete(log)
    db.commit()


@router.get("/recommend", response_model=SymptomRecommendResponse)
def api_recommend_by_symptom(
    symptom: str = Query(..., min_length=1),
    member_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Recommend available household medicines by symptom, filtering expired & contraindicated items."""
    keyword = symptom.strip()
    if not keyword:
        raise HTTPException(status_code=422, detail="症状关键字不能为空或全为空白字符")
    _ensure_member_exists(db, member_id)
    return recommend_by_symptom(db, keyword, member_id)
