"""Family member health profile CRUD endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FamilyMember
from app.schemas import FamilyMemberCreate, FamilyMemberOut, FamilyMemberUpdate

router = APIRouter(prefix="/api/members", tags=["Family Members"])


def _clean_tag_list(values: Optional[List[str]]) -> List[str]:
    """Strip whitespace, drop empty items, and deduplicate preserving order."""
    if not values:
        return []
    cleaned: List[str] = []
    seen: set[str] = set()
    for raw in values:
        if raw is None:
            continue
        item = raw.strip()
        if item and item not in seen:
            seen.add(item)
            cleaned.append(item)
    return cleaned


def _validate_and_strip_name(raw_name: Optional[str]) -> str:
    if raw_name is None:
        raise HTTPException(status_code=422, detail="成员姓名不能为空")
    name = raw_name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="成员姓名不能为空或全为空白字符")
    if len(name) > 64:
        raise HTTPException(status_code=422, detail="成员姓名长度不能超过 64 个字符")
    return name


@router.get("", response_model=List[FamilyMemberOut])
def list_members(db: Session = Depends(get_db)):
    return db.query(FamilyMember).order_by(FamilyMember.id.asc()).all()


@router.post("", response_model=FamilyMemberOut, status_code=status.HTTP_201_CREATED)
def create_member(payload: FamilyMemberCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["name"] = _validate_and_strip_name(data["name"])
    data["allergies"] = _clean_tag_list(data.get("allergies"))
    data["chronic_diseases"] = _clean_tag_list(data.get("chronic_diseases"))

    member = FamilyMember(**data)
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.put("/{member_id}", response_model=FamilyMemberOut)
def update_member(member_id: int, payload: FamilyMemberUpdate, db: Session = Depends(get_db)):
    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates:
        updates["name"] = _validate_and_strip_name(updates["name"])
    if "allergies" in updates:
        updates["allergies"] = _clean_tag_list(updates["allergies"])
    if "chronic_diseases" in updates:
        updates["chronic_diseases"] = _clean_tag_list(updates["chronic_diseases"])

    member = db.query(FamilyMember).filter(FamilyMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="家庭成员不存在")
    for field, value in updates.items():
        setattr(member, field, value)
    db.commit()
    db.refresh(member)
    return member


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(member_id: int, db: Session = Depends(get_db)):
    member = db.query(FamilyMember).filter(FamilyMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="家庭成员不存在")
    db.delete(member)
    db.commit()
