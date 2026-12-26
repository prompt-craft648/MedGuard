"""Standard medicine catalog, barcode scan, and OCR draft extraction endpoints."""

import re
from datetime import date
from typing import List, Optional
from unicodedata import normalize
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.engine.conflict_engine import serialize_medicine
from app.models import Medicine, MedicineIngredient
from app.schemas import BarcodeScanOut, MedicineOut, OCRDraftOut

router = APIRouter(prefix="/api/medicines", tags=["Medicines"])

DATE_PATTERN = re.compile(
    r"(?<![0-9])(?:((?:20)[0-9]{2})\s*[-/.年]\s*([0-9]{1,2})"
    r"\s*[-/.月]\s*([0-9]{1,2})(?:\s*日)?|(20[0-9]{6}))(?![0-9])"
)
DATE_LABEL = re.compile(
    r"(?:(?P<expiry>有效期(?:至)?|失效日期|到期(?:日期)?|"
    r"(?<![a-z])EXP(?:IRY(?:\s+DATE)?)?)|"
    r"(?P<other>生产日期|制造日期|生产批号|批号|国药准字[a-z]?|"
    r"(?<![a-z])(?:MFG|MFD|LOT|BATCH|PD)))[\s:：._-]*$",
    re.IGNORECASE,
)
CAPTURE_FILENAME = re.compile(
    r"^(?:(?:img|pxl|dsc|dcim|mvimg|screenshot|camera|photo|wx_camera)[ ._-]*\d|"
    r"20\d{2}[-.]?\d{2}[-.]?\d{2}(?:[ _T-]\d{2}[:.]?\d{2}(?:[:.]?\d{2})?)?(?:\.[^.]+)?$)",
    re.IGNORECASE,
)


def _extract_expiry(sources: list[tuple[str, str]]) -> tuple[Optional[date], str]:
    labeled: dict[date, str] = {}
    unlabeled: dict[date, str] = {}
    has_expiry_label = False

    for source, text in sources:
        # Camera filenames often carry the photo timestamp, so require an expiry label for them.
        capture_filename = source == "照片文件名" and CAPTURE_FILENAME.match(text)
        for match in DATE_PATTERN.finditer(text):
            prefix = text[:match.start()]
            label = DATE_LABEL.search(prefix)
            if label and label.lastgroup == "other":
                continue
            ends_with_letter = prefix and prefix[-1].isascii() and prefix[-1].isalpha()
            if not label and (capture_filename or ends_with_letter):
                continue
            if label:
                has_expiry_label = True

            year, month, day, compact = match.groups()
            if compact:
                year, month, day = compact[:4], compact[4:6], compact[6:]
            try:
                candidate = date(int(year), int(month), int(day))
            except ValueError:
                continue
            (labeled if label else unlabeled).setdefault(candidate, source)

    candidates = labeled if has_expiry_label else unlabeled
    if len(candidates) > 1:
        return None, "检测到多个不同日期，请按药盒上的有效期手动填写"
    if not candidates:
        return None, "未识别到有效日期，请按药盒上的有效期手动填写"
    expiry, source = next(iter(candidates.items()))
    return expiry, f"有效期候选来源：{source}"


@router.get("", response_model=List[MedicineOut])
def list_medicines(q: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Medicine).options(
        joinedload(Medicine.ingredient_links).joinedload(MedicineIngredient.ingredient)
    )
    meds = query.order_by(Medicine.id.asc()).all()
    if q:
        kw = q.strip().lower()
        if kw:
            meds = [
                m
                for m in meds
                if kw in m.name.lower()
                or kw in m.generic_name.lower()
                or kw in m.barcode.lower()
                or any(kw in s.lower() for s in (m.symptoms or []))
                or any(
                    link.ingredient is not None
                    and (
                        kw in link.ingredient.name.lower()
                        or kw in link.ingredient.category.lower()
                    )
                    for link in m.ingredient_links
                )
            ]
    return [serialize_medicine(m) for m in meds]


@router.get("/scan", response_model=BarcodeScanOut)
def scan_barcode(barcode: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    code = barcode.strip()
    med = (
        db.query(Medicine)
        .options(
            joinedload(Medicine.ingredient_links).joinedload(MedicineIngredient.ingredient)
        )
        .filter(Medicine.barcode == code)
        .first()
    )
    if not med:
        return BarcodeScanOut(
            found=False,
            barcode=code,
            medicine=None,
            message="未在本地标准药品库中匹配到该条形码，请核对条码或使用手动录入。",
        )
    return BarcodeScanOut(
        found=True,
        barcode=code,
        medicine=serialize_medicine(med),
        message=f"成功识别药品：{med.name}（{med.specification}）",
    )


@router.post("/ocr", response_model=OCRDraftOut)
async def ocr_extract_medicine(
    file: Optional[UploadFile] = File(default=None),
    hint_text: str = Form(default=""),
    db: Session = Depends(get_db),
):
    """Use file names and text hints to prepare a draft for manual confirmation."""
    filename = file.filename if file and file.filename else ""
    filename = re.split(r"[/\\]", filename)[-1]
    sources = [
        ("辅助识别文本", normalize("NFKC", hint_text).strip()),
        ("照片文件名", normalize("NFKC", filename).strip()),
    ]
    extracted_expiry, expiry_note = _extract_expiry(sources)
    confirm_note = "请人工核对药品名称与实际有效期后再确认入库"

    meds = db.query(Medicine).all()
    matches: list[tuple[str, Medicine]] = []
    for source, text in sources:
        normalized = text.casefold()
        for med in meds:
            identifiers = (med.name.split("（")[0], med.generic_name, med.barcode, med.approval_number)
            if any(token and token.casefold() in normalized for token in identifiers):
                matches.append((source, med))
                break

    matched_ids = {med.id for _, med in matches}
    if len(matched_ids) == 1:
        source, med = matches[0]
        return OCRDraftOut(
            matched_medicine_id=med.id,
            name=med.name,
            generic_name=med.generic_name,
            approval_number=med.approval_number,
            barcode=med.barcode,
            expiry_date=extracted_expiry,
            confidence=0.92,
            needs_manual_confirm=True,
            note=f"目录匹配来源：{source}。{expiry_note}。{confirm_note}。",
        )

    match_note = "未匹配到目录药品，请手动选择"
    if len(matched_ids) > 1:
        match_note = "辅助识别文本与照片文件名匹配到不同药品，请手动选择"
        extracted_expiry = None
        expiry_note = "请按实际药盒手动填写有效期"
    return OCRDraftOut(
        matched_medicine_id=None,
        name=hint_text.strip() or filename.rsplit(".", 1)[0] or "未识别药品",
        generic_name="",
        approval_number="",
        barcode="",
        expiry_date=extracted_expiry,
        confidence=0.35,
        needs_manual_confirm=True,
        note=f"{match_note}。{expiry_note}。{confirm_note}。",
    )


@router.get("/{medicine_id}", response_model=MedicineOut)
def get_medicine(medicine_id: int, db: Session = Depends(get_db)):
    med = (
        db.query(Medicine)
        .options(
            joinedload(Medicine.ingredient_links).joinedload(MedicineIngredient.ingredient)
        )
        .filter(Medicine.id == medicine_id)
        .first()
    )
    if not med:
        raise HTTPException(status_code=404, detail=f"标准药品不存在：{medicine_id}")
    return serialize_medicine(med)
