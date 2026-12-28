"""Household medicine inventory CRUD endpoints."""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, update as sa_update
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.engine.conflict_engine import compute_inventory_status, serialize_inventory_item
from app.models import InventoryItem, Medicine, MedicineIngredient
from app.schemas import (
    BatchClearExpiredOut,
    InventoryCreate,
    InventoryItemOut,
    InventoryUpdate,
)

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])

ALLOWED_INVENTORY_STATUSES = {"NORMAL", "EXPIRING", "EXPIRED", "USED_UP"}


def _load_item(db: Session, item_id: int) -> Optional[InventoryItem]:
    return (
        db.query(InventoryItem)
        .options(
            joinedload(InventoryItem.medicine)
            .joinedload(Medicine.ingredient_links)
            .joinedload(MedicineIngredient.ingredient)
        )
        .filter(InventoryItem.id == item_id)
        .first()
    )


@router.get("", response_model=List[InventoryItemOut])
def list_inventory(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    normalized_status: Optional[str] = None
    if status_filter is not None and status_filter.strip() != "":
        normalized_status = status_filter.strip().upper()
        if normalized_status not in ALLOWED_INVENTORY_STATUSES:
            raise HTTPException(
                status_code=422,
                detail=f"无效的库存状态筛选值：{status_filter}，允许值为 NORMAL / EXPIRING / EXPIRED / USED_UP",
            )

    items = (
        db.query(InventoryItem)
        .options(
            joinedload(InventoryItem.medicine)
            .joinedload(Medicine.ingredient_links)
            .joinedload(MedicineIngredient.ingredient)
        )
        .order_by(InventoryItem.expiry_date.asc(), InventoryItem.id.desc())
        .all()
    )
    results = [serialize_inventory_item(it) for it in items]
    if normalized_status:
        results = [r for r in results if r.status == normalized_status]
    if q:
        kw = q.strip().lower()
        if kw:
            results = [
                r
                for r in results
                if kw in r.medicine.name.lower()
                or kw in r.medicine.generic_name.lower()
                or kw in r.location.lower()
                or kw in r.batch_no.lower()
                or any(
                    kw in ing.name.lower() or kw in ing.category.lower()
                    for ing in r.medicine.ingredients
                )
            ]
    return results


@router.post("", response_model=InventoryItemOut, status_code=status.HTTP_201_CREATED)
def create_inventory_item(payload: InventoryCreate, db: Session = Depends(get_db)):
    med = db.query(Medicine).filter(Medicine.id == payload.medicine_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="所选标准药品不存在")

    computed_status, _ = compute_inventory_status(payload.expiry_date, payload.quantity)
    item = InventoryItem(
        medicine_id=payload.medicine_id,
        batch_no=payload.batch_no,
        quantity=payload.quantity,
        unit=payload.unit,
        expiry_date=payload.expiry_date,
        location=payload.location,
        status=computed_status,
    )
    db.add(item)
    db.commit()
    loaded = _load_item(db, item.id)
    return serialize_inventory_item(loaded)


@router.post("/batch-clear-expired", response_model=BatchClearExpiredOut)
def batch_clear_expired(db: Session = Depends(get_db)):
    """Atomically delete all currently expired inventory items (days_left <= 0 and quantity > 0)."""
    today = date.today()
    expired_items = (
        db.query(InventoryItem)
        .filter(InventoryItem.quantity > 0, InventoryItem.expiry_date <= today)
        .order_by(InventoryItem.id.asc())
        .all()
    )
    deleted_ids = [item.id for item in expired_items]
    if expired_items:
        for item in expired_items:
            db.delete(item)
        db.commit()
    return BatchClearExpiredOut(
        deleted_count=len(deleted_ids),
        deleted_ids=deleted_ids,
    )


@router.post("/{item_id}/consume", response_model=InventoryItemOut)
def consume_inventory_item(item_id: int, db: Session = Depends(get_db)):
    """Atomically decrement inventory quantity by 1 down to 0, blocking expired items."""
    today = date.today()
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="药箱库存记录不存在")

    current_status, _ = compute_inventory_status(item.expiry_date, item.quantity, today)
    if item.quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该药品库存已为 0，无法继续扣减",
        )
    if current_status == "EXPIRED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该药品已过期，禁止服药扣减，请尽快清理",
        )

    stmt = (
        sa_update(InventoryItem)
        .where(
            InventoryItem.id == item_id,
            InventoryItem.quantity > 0,
            InventoryItem.expiry_date > today,
        )
        .values(
            quantity=InventoryItem.quantity - 1,
            status=case(
                (InventoryItem.quantity - 1 <= 0, "USED_UP"),
                else_=current_status,
            ),
        )
    )
    res = db.execute(stmt)
    db.commit()
    if res.rowcount == 0:
        db.expire_all()
        refreshed = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
        if not refreshed:
            raise HTTPException(status_code=404, detail="药箱库存记录不存在")
        if refreshed.quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该药品库存已为 0，无法继续扣减",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该药品已过期，禁止服药扣减，请尽快清理",
        )

    db.expire_all()
    loaded = _load_item(db, item_id)
    return serialize_inventory_item(loaded)


@router.put("/{item_id}", response_model=InventoryItemOut)
def update_inventory_item(
    item_id: int,
    payload: InventoryUpdate,
    db: Session = Depends(get_db),
):
    item = _load_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="药箱库存记录不存在")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)

    computed_status, _ = compute_inventory_status(item.expiry_date, item.quantity)
    item.status = computed_status
    db.commit()
    db.refresh(item)
    loaded = _load_item(db, item.id)
    return serialize_inventory_item(loaded)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inventory_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="药箱库存记录不存在")
    db.delete(item)
    db.commit()
