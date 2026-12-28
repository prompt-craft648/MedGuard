"""Standard medicine catalog, barcode scan, and OCR draft extraction endpoints."""

import re
from datetime import date
from typing import Dict, List, Optional, Tuple
from unicodedata import normalize
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.engine.conflict_engine import serialize_medicine
from app.models import Medicine, MedicineIngredient
from app.schemas import BarcodeScanOut, MedicineOut, OCRDraftOut

router = APIRouter(prefix="/api/medicines", tags=["Medicines"])

MAX_OCR_FILE_BYTES = 10 * 1024 * 1024  # 10 MB

DATE_PATTERN = re.compile(
    r"(?<![0-9])(?:((?:20)[0-9]{2})\s*[-/.年]\s*([0-9]{1,2})"
    r"\s*[-/.月]\s*([0-9]{1,2})(?:\s*日)?|(20[0-9]{6}))(?![0-9])"
)
DATE_LABEL = re.compile(
    r"(?:(?P<expiry>有效期(?:至)?|效期(?:至)?|失效(?:日期|期)|到期(?:日期|日)?|至|"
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


def _extract_expiry(
    sources: list[tuple[str, str]],
    today: Optional[date] = None,
) -> tuple[Optional[date], str, bool, bool]:
    """Extract candidate expiry date and return (expiry, note, is_unverified, is_past)."""
    ref_day = today or date.today()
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
        return None, "检测到多个不同日期，请按药盒上的有效期手动填写", False, False
    if not candidates:
        return None, "未识别到有效日期，请按药盒上的有效期手动填写", False, False

    expiry, source = next(iter(candidates.items()))
    is_unverified = not has_expiry_label
    is_past = expiry < ref_day

    notes: List[str] = []
    if is_unverified:
        notes.append(f"日期候选来源：{source}（未标注有效期前缀，可能为生产日期，请核对包装）")
    else:
        notes.append(f"有效期候选来源：{source}（已标注有效期前缀）")
    if is_past:
        notes.append("警告：识别日期已早于今天，可能已过期或为生产日期")

    return expiry, "；".join(notes), is_unverified, is_past


def _match_catalog_in_text(
    text: str,
    meds: List[Medicine],
) -> List[Tuple[Medicine, int, int]]:
    """Score full catalog against text with span-subsumption longest-match priority.

    Returns list of (Medicine, best_priority, best_span_len) for all non-subsumed matches.
    """
    normalized = normalize("NFKC", text or "").strip().casefold()
    if not normalized:
        return []

    # Collect all raw match spans: (med, start, end, priority)
    occurrences: List[Tuple[Medicine, int, int, int]] = []
    for med in meds:
        token_specs = [
            (med.barcode, 2),
            (med.approval_number, 2),
            (med.name, 1),
            (med.name.split("（")[0], 1),
            (med.generic_name, 1),
        ]
        seen_tokens: set[str] = set()
        for raw_tok, priority in token_specs:
            tok = normalize("NFKC", raw_tok or "").strip().casefold()
            if len(tok) < 2 or tok in seen_tokens:
                continue
            seen_tokens.add(tok)
            for match in re.finditer(re.escape(tok), normalized):
                occurrences.append((med, match.start(), match.end(), priority))

    if not occurrences:
        return []

    # Drop any occurrence strictly contained inside a longer matched span of another medicine
    # (e.g., "泰诺" at (0, 2) is subsumed by "泰诺林" at (0, 3)).
    non_subsumed: List[Tuple[Medicine, int, int, int]] = []
    for med, start, end, priority in occurrences:
        span_len = end - start
        subsumed = any(
            o_med.id != med.id
            and o_start <= start
            and end <= o_end
            and (o_end - o_start) > span_len
            for o_med, o_start, o_end, _ in occurrences
        )
        if not subsumed:
            non_subsumed.append((med, start, end, priority))

    # Aggregate best score per surviving medicine
    best_by_med: Dict[int, Tuple[Medicine, int, int]] = {}
    for med, start, end, priority in non_subsumed:
        span_len = end - start
        existing = best_by_med.get(med.id)
        if existing is None or (priority, span_len) > (existing[1], existing[2]):
            best_by_med[med.id] = (med, priority, span_len)

    ranked = sorted(
        best_by_med.values(),
        key=lambda entry: (-entry[1], -entry[2], entry[0].id),
    )
    return ranked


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
    hint_text: str = Form(default="", max_length=500),
    db: Session = Depends(get_db),
):
    """Use file names and text hints to prepare a draft for manual confirmation."""
    if file is not None:
        total_bytes = 0
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > MAX_OCR_FILE_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail="上传图片体积不能超过 10MB",
                )

    filename = file.filename if file and file.filename else ""
    filename = re.split(r"[/\\]", filename)[-1]
    sources = [
        ("辅助识别文本", normalize("NFKC", hint_text).strip()),
        ("照片文件名", normalize("NFKC", filename).strip()),
    ]
    extracted_expiry, expiry_note, is_unverified, is_past = _extract_expiry(sources)
    confirm_note = "请人工核对药品名称与实际有效期后再确认入库"

    meds = db.query(Medicine).order_by(Medicine.id.asc()).all()
    matched_by_med: Dict[int, Tuple[Medicine, List[str], int, int]] = {}
    for source, text in sources:
        for med, priority, span_len in _match_catalog_in_text(text, meds):
            if med.id not in matched_by_med:
                matched_by_med[med.id] = (med, [source], priority, span_len)
            else:
                existing_med, existing_sources, existing_prio, existing_len = matched_by_med[med.id]
                if source not in existing_sources:
                    existing_sources.append(source)
                if (priority, span_len) > (existing_prio, existing_len):
                    matched_by_med[med.id] = (existing_med, existing_sources, priority, span_len)

    if len(matched_by_med) == 1:
        med, matched_sources, _, _ = next(iter(matched_by_med.values()))
        source_label = "、".join(matched_sources)
        return OCRDraftOut(
            matched_medicine_id=med.id,
            name=med.name,
            generic_name=med.generic_name,
            approval_number=med.approval_number,
            barcode=med.barcode,
            expiry_date=extracted_expiry,
            expiry_date_unverified=is_unverified,
            expiry_date_is_past=is_past,
            ambiguous_candidates=[],
            confidence=0.85,
            needs_manual_confirm=True,
            note=f"目录匹配来源：{source_label}。{expiry_note}。{confirm_note}。",
        )

    if len(matched_by_med) > 1:
        ranked_candidates = sorted(
            matched_by_med.values(),
            key=lambda entry: (-entry[2], -entry[3], entry[0].id),
        )
        candidate_names = [entry[0].name for entry in ranked_candidates]
        sources_used = {s for entry in ranked_candidates for s in entry[1]}
        if len(sources_used) > 1:
            extracted_expiry = None
            is_unverified = False
            is_past = False
            expiry_note = "请按实际药盒手动填写有效期"
        match_note = (
            f"识别到多个候选药品存在歧义（{'、'.join(candidate_names)}），"
            "请人工确认并手动选择对应药品"
        )
        return OCRDraftOut(
            matched_medicine_id=None,
            name=hint_text.strip() or filename.rsplit(".", 1)[0] or "未识别药品",
            generic_name="",
            approval_number="",
            barcode="",
            expiry_date=extracted_expiry,
            expiry_date_unverified=is_unverified,
            expiry_date_is_past=is_past,
            ambiguous_candidates=candidate_names,
            confidence=0.55,
            needs_manual_confirm=True,
            note=f"{match_note}。{expiry_note}。{confirm_note}。",
        )

    return OCRDraftOut(
        matched_medicine_id=None,
        name=hint_text.strip() or filename.rsplit(".", 1)[0] or "未识别药品",
        generic_name="",
        approval_number="",
        barcode="",
        expiry_date=extracted_expiry,
        expiry_date_unverified=is_unverified,
        expiry_date_is_past=is_past,
        ambiguous_candidates=[],
        confidence=0.30,
        needs_manual_confirm=True,
        note=f"未匹配到目录药品，请手动选择。{expiry_note}。{confirm_note}。",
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
