"""Household medicine inventory CRUD endpoints."""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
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
    if status_filter:
        results = [r for r in results if r.status == status_filter.upper()]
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
    """Decrement inventory quantity by 1 down to 0 and recompute lifecycle status."""
    item = _load_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="药箱库存记录不存在")
    if item.quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该药品库存已为 0，无法继续扣减",
        )

    item.quantity -= 1
    computed_status, _ = compute_inventory_status(item.expiry_date, item.quantity)
    item.status = computed_status
    db.commit()
    db.refresh(item)
    loaded = _load_item(db, item.id)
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
