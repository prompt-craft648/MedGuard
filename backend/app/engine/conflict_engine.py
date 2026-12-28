"""Deterministic 4-layer medication safety & conflict detection engine."""

from collections import defaultdict
from datetime import date
import re
from typing import Dict, List, Optional, Set, Tuple
from unicodedata import normalize
from sqlalchemy.orm import Session, joinedload

from app.models import (
    DDIRule,
    FamilyMember,
    InventoryItem,
    Medicine,
    MedicineIngredient,
)
from app.schemas import (
    ConflictCheckResponse,
    ConflictWarning,
    FilteredOutItem,
    IngredientBrief,
    IngredientDoseSummary,
    InventoryItemOut,
    MedicineOut,
    SymptomRecommendResponse,
)

EXPIRING_THRESHOLD_DAYS = 30

STANDARD_DISCLAIMER = (
    "本系统检测结果仅作家庭用药安全辅助预警，不替代执业医师或药师的临床诊断与用药指导，"
    "请务必遵医嘱并核对药品说明书。"
)

MEMBER_SKIPPED_NOTICE = "未指定家庭成员，已跳过第 3 层个体禁忌校验。"

AGE_GROUP_LABELS = {
    "adult": "成人",
    "child": "儿童",
    "elder": "老年人",
    "pregnant": "孕妇/哺乳期",
}

AGE_GROUP_DOSE_CAP_FACTOR: Dict[str, float] = {
    "child": 0.50,
    "elder": 0.75,
    "adult": 1.0,
    "pregnant": 1.0,
}

# Clinical allergy alias / cross-reactivity rules:
# (patient allergy triggers, medicine searchable triggers, class description)
ALLERGY_CLASS_RULES: Tuple[Tuple[Tuple[str, ...], Tuple[str, ...], str], ...] = (
    (
        ("青霉素", "penicillin", "阿莫西林", "氨苄西林"),
        ("青霉素", "阿莫西林", "氨苄西林"),
        "青霉素类",
    ),
    (
        ("头孢", "头孢菌素", "cephalosporin", "cefixime", "cefuroxime", "cefaclor"),
        ("头孢",),
        "头孢菌素类",
    ),
    (
        ("酒精", "乙醇", "alcohol", "ethanol"),
        ("乙醇", "酒精"),
        "含乙醇制剂",
    ),
    (
        (
            "阿司匹林",
            "aspirin",
            "布洛芬",
            "ibuprofen",
            "双氯芬酸",
            "diclofenac",
            "nsaid",
            "nsaids",
            "非甾体",
            "解热镇痛抗炎",
        ),
        ("阿司匹林", "布洛芬", "双氯芬酸", "nsaid", "非甾体"),
        "NSAIDs非甾体抗炎药",
    ),
)

# Structured chronic-disease clinical synonym categories (keeps liver-only & kidney-only distinct)
DISEASE_SYNONYM_CATEGORIES: Dict[str, Tuple[str, ...]] = {
    "peptic_ulcer": (
        "胃溃疡",
        "消化性溃疡",
        "十二指肠溃疡",
        "胃出血",
        "消化道出血",
        "上消化道出血",
        "活动性溃疡",
    ),
    "asthma": ("哮喘", "支气管哮喘", "阿司匹林哮喘"),
    "hypertension": ("高血压", "血压高", "原发性高血压", "高血压病"),
    "liver_impairment": ("严重肝功能不全", "肝功能不全", "肝功能异常", "肝硬化", "肝衰竭"),
    "kidney_impairment": ("严重肾功能不全", "肾功能不全", "肾功能异常", "肾衰竭", "尿毒症"),
    "glaucoma": ("青光眼", "闭角型青光眼", "眼压高"),
    "diabetes": ("糖尿病", "高血糖", "2型糖尿病", "1型糖尿病"),
    "heart_disease": ("心脏病", "冠心病", "心力衰竭", "心律失常", "心绞痛"),
    "epilepsy": ("癫痫", "羊癫疯", "惊厥史"),
    "hypokalemia": ("低钾血症", "低血钾"),
    "bleeding_disorder": ("血友病", "凝血功能障碍", "出血倾向"),
    "urolithiasis": ("泌尿系结石", "肾结石", "尿路结石"),
}

DOSAGE_MAX_24H_RE = re.compile(r"24\s*小时不超过\s*(\d+)\s*次")
DOSAGE_PER_DAY_RE = re.compile(r"(?:一|每)日\s*(?:\d+\s*[-~至]\s*)?(\d+)\s*次")
DOSAGE_INTERVAL_RANGE_RE = re.compile(
    r"(?:每\s*)?(\d+)\s*[-~至]\s*(\d+)\s*小时\s*(?:一|1)?次"
)
DOSAGE_INTERVAL_SINGLE_RE = re.compile(
    r"(?:q\s*(\d+)\s*h|每\s*(\d+)\s*小时)",
    re.IGNORECASE,
)

SYMPTOM_SYNONYM_GROUPS: Tuple[Tuple[str, ...], ...] = (
    ("发烧", "发热", "退烧", "退热", "高烧", "低烧"),
    ("腹泻", "拉肚子", "拉稀", "肠炎", "急性肠炎", "闹肚子"),
    ("咽痛", "嗓子痛", "嗓子疼", "喉咙痛", "喉咙疼", "咽喉痛", "咽喉肿痛", "扁桃体炎", "咽炎", "急性咽炎"),
    ("头痛", "头疼", "偏头痛", "脑袋痛", "脑袋疼"),
    ("流涕", "流鼻涕", "鼻涕", "鼻塞", "不通气", "打喷嚏", "喷嚏"),
    ("胃痛", "胃疼", "胃不舒服", "反酸", "烧心", "胃酸", "胃灼热"),
    ("咳嗽", "干咳", "咳痰", "有痰", "止咳", "化痰"),
    ("过敏", "过敏性鼻炎", "荨麻疹", "皮肤瘙痒", "皮肤痒", "起疹子"),
    ("牙痛", "牙疼", "牙周炎", "牙龈炎", "牙龈肿痛"),
    ("消化不良", "腹胀", "积食", "胃胀", "胀气", "不消化"),
    ("感冒", "伤风", "着凉", "受凉"),
    ("外伤", "皮肤外伤", "擦伤", "划伤", "伤口", "伤口消毒", "烫伤", "轻度烫伤"),
    ("恶心", "呕吐", "想吐", "反胃"),
    ("痛经", "经痛", "姨妈痛"),
    ("关节痛", "肌肉痛", "肌肉酸痛", "腰酸背痛"),
    ("便秘", "大便干燥", "排便困难"),
)


def _normalize_text(text: str) -> str:
    """Normalize text with NFKC and casefold for robust cross-width/case matching."""
    return normalize("NFKC", text or "").strip().casefold()


def _infer_doses_per_day(dosage_guide: str) -> int:
    """Infer realistic daily administration frequency from medicine.dosage_guide."""
    text = _normalize_text(dosage_guide)
    if not text:
        return 3

    m = DOSAGE_MAX_24H_RE.search(text)
    if m:
        return max(1, min(6, int(m.group(1))))

    m = DOSAGE_PER_DAY_RE.search(text)
    if m:
        return max(1, min(6, int(m.group(1))))

    m = DOSAGE_INTERVAL_RANGE_RE.search(text)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        effective_hours = max(lo, 6) if hi >= 6 else max(1, lo)
        return max(1, min(6, 24 // effective_hours))

    m = DOSAGE_INTERVAL_SINGLE_RE.search(text)
    if m:
        hours = int(m.group(1) or m.group(2))
        if hours > 0:
            return max(1, min(6, 24 // hours))

    if "每日" in text or "睡前一次" in text or "睡前1次" in text:
        return 1

    return 3


def _disease_categories(term_norm: str) -> Set[str]:
    """Map a normalized disease string to canonical clinical category IDs."""
    cats: Set[str] = set()
    for cat_id, synonyms in DISEASE_SYNONYM_CATEGORIES.items():
        if any(syn == term_norm or syn in term_norm for syn in synonyms):
            cats.add(cat_id)
    if "肝肾功能不全" in term_norm or "肝肾功能异常" in term_norm:
        cats.add("liver_impairment")
        cats.add("kidney_impairment")
    return cats


def _expand_symptom_keywords(keyword: str) -> List[str]:
    """Expand a normalized symptom keyword using Chinese natural-language synonym groups."""
    if not keyword:
        return []
    expanded: List[str] = [keyword]
    seen = {keyword}
    allow_prefix_match = len(keyword) >= 2
    for group in SYMPTOM_SYNONYM_GROUPS:
        if any(
            keyword == term
            or term in keyword
            or (allow_prefix_match and keyword in term)
            for term in group
        ):
            for term in group:
                if term not in seen:
                    seen.add(term)
                    expanded.append(term)
    return expanded


def compute_inventory_status(
    expiry_date: date,
    quantity: int = 1,
    today: Optional[date] = None,
) -> Tuple[str, int]:
    """Compute lifecycle status and remaining days relative to today.

    Rules:
    - quantity <= 0 -> USED_UP
    - days_left <= 0 -> EXPIRED
    - 1 <= days_left <= 30 -> EXPIRING
    - days_left > 30 -> NORMAL
    """
    ref_day = today or date.today()
    days_left = (expiry_date - ref_day).days
    if quantity <= 0:
        return "USED_UP", days_left
    if days_left <= 0:
        return "EXPIRED", days_left
    if days_left <= EXPIRING_THRESHOLD_DAYS:
        return "EXPIRING", days_left
    return "NORMAL", days_left


def serialize_medicine(med: Medicine) -> MedicineOut:
    """Convert ORM Medicine with ingredient links to MedicineOut schema."""
    ing_briefs = [
        IngredientBrief(
            id=link.ingredient.id,
            name=link.ingredient.name,
            category=link.ingredient.category,
            max_daily_dose_mg=link.ingredient.max_daily_dose_mg,
            dose_per_unit_mg=link.dose_per_unit_mg,
            unit_desc=link.unit_desc,
        )
        for link in med.ingredient_links
    ]
    return MedicineOut(
        id=med.id,
        barcode=med.barcode,
        approval_number=med.approval_number,
        name=med.name,
        generic_name=med.generic_name,
        specification=med.specification,
        symptoms=med.symptoms or [],
        dosage_guide=med.dosage_guide,
        contraindicated_groups=med.contraindicated_groups or [],
        contraindicated_diseases=med.contraindicated_diseases or [],
        ingredients=ing_briefs,
    )


def serialize_inventory_item(
    item: InventoryItem,
    today: Optional[date] = None,
) -> InventoryItemOut:
    """Convert ORM InventoryItem to InventoryItemOut with fresh computed status."""
    status, days_left = compute_inventory_status(item.expiry_date, item.quantity, today)
    return InventoryItemOut(
        id=item.id,
        medicine_id=item.medicine_id,
        batch_no=item.batch_no,
        quantity=item.quantity,
        unit=item.unit,
        expiry_date=item.expiry_date,
        location=item.location,
        status=status,
        days_left=days_left,
        created_at=item.created_at,
        medicine=serialize_medicine(item.medicine),
    )


def _check_patient_contraindications(
    member: FamilyMember,
    med: Medicine,
) -> List[Tuple[str, str]]:
    """Return deduplicated list of (title, detail) contraindications for a member & medicine."""
    hits: List[Tuple[str, str]] = []
    allergies = [a.strip() for a in (member.allergies or []) if a and a.strip()]
    diseases = [d.strip() for d in (member.chronic_diseases or []) if d and d.strip()]
    age_group = member.age_group

    # 1. Allergy check with NFKC normalization, >=2 char guard, and clinical class/alias mapping
    raw_med_tokens = [med.name, med.generic_name]
    for link in med.ingredient_links:
        raw_med_tokens.append(link.ingredient.name)
        raw_med_tokens.append(link.ingredient.category)
    med_tokens = [_normalize_text(tok) for tok in raw_med_tokens if tok and _normalize_text(tok)]

    seen_allergy_hits: Set[str] = set()
    for allergy in allergies:
        allergy_norm = _normalize_text(allergy)
        if len(allergy_norm) < 2:
            continue

        matched_class_label: Optional[str] = None
        for patient_triggers, med_triggers, class_label in ALLERGY_CLASS_RULES:
            if any(allergy_norm == trig or trig in allergy_norm for trig in patient_triggers):
                if any(
                    med_trig in tok
                    for med_trig in med_triggers
                    for tok in med_tokens
                ):
                    matched_class_label = class_label
                    break

        if matched_class_label is not None:
            dedupe_key = f"class:{matched_class_label}"
            if dedupe_key not in seen_allergy_hits:
                seen_allergy_hits.add(dedupe_key)
                hits.append(
                    (
                        f"过敏史禁忌：{allergy}",
                        f"成员【{member.name}】存在“{allergy}”过敏史，而《{med.name}》属于“{matched_class_label}”相关/同类药物，存在过敏或交叉过敏风险，严禁服用。",
                    )
                )
            continue

        if any(allergy_norm in tok for tok in med_tokens):
            dedupe_key = f"direct:{allergy_norm}"
            if dedupe_key not in seen_allergy_hits:
                seen_allergy_hits.add(dedupe_key)
                hits.append(
                    (
                        f"过敏史禁忌：{allergy}",
                        f"成员【{member.name}】存在“{allergy}”过敏史，而《{med.name}》含相关成分或属于同类药物，严禁服用。",
                    )
                )

    # 2. Age / special population group check
    if age_group in (med.contraindicated_groups or []):
        label = AGE_GROUP_LABELS.get(age_group, age_group)
        hits.append(
            (
                f"特殊人群禁忌：{label}",
                f"成员【{member.name}】属于“{label}”群体，《{med.name}》说明书标注该人群禁用或慎用。",
            )
        )

    # 3. Chronic disease check with structured clinical synonym categories & per-medicine deduplication
    med_contras = [c.strip() for c in (med.contraindicated_diseases or []) if c and c.strip()]
    med_contra_info = [
        (contra, _normalize_text(contra), _disease_categories(_normalize_text(contra)))
        for contra in med_contras
    ]
    seen_disease_keys: Set[str] = set()

    for disease in diseases:
        disease_norm = _normalize_text(disease)
        if len(disease_norm) < 2:
            continue
        patient_cats = _disease_categories(disease_norm)

        matched_contras: List[str] = []
        matched_cats: Set[str] = set()
        for contra_raw, contra_norm, contra_cats in med_contra_info:
            if len(contra_norm) < 2:
                continue
            overlap = patient_cats & contra_cats
            if overlap:
                matched_contras.append(contra_raw)
                matched_cats.update(overlap)
            elif disease_norm in contra_norm or contra_norm in disease_norm:
                matched_contras.append(contra_raw)

        if matched_contras:
            dedupe_key = (
                "cat:" + ",".join(sorted(matched_cats))
                if matched_cats
                else "raw:" + ",".join(sorted(set(matched_contras)))
            )
            if dedupe_key not in seen_disease_keys:
                seen_disease_keys.add(dedupe_key)
                unique_contras = "、".join(dict.fromkeys(matched_contras))
                hits.append(
                    (
                        f"慢病禁忌：{disease}",
                        f"成员【{member.name}】患有“{disease}”，《{med.name}》标注“{unique_contras}”患者禁用/慎用。",
                    )
                )

    return hits


def check_conflicts(
    db: Session,
    member_id: Optional[int],
    inventory_item_ids: List[int],
    today: Optional[date] = None,
) -> ConflictCheckResponse:
    """Run deterministic 4-layer medication safety check."""
    unique_ids = list(dict.fromkeys(inventory_item_ids))
    items: List[InventoryItem] = (
        db.query(InventoryItem)
        .options(
            joinedload(InventoryItem.medicine)
            .joinedload(Medicine.ingredient_links)
            .joinedload(MedicineIngredient.ingredient)
        )
        .filter(InventoryItem.id.in_(unique_ids))
        .all()
    )

    item_map = {it.id: it for it in items}
    ordered_items = [item_map[iid] for iid in unique_ids if iid in item_map]

    # Group physical boxes by medicine_id so multiple boxes of the same drug don't
    # falsely trigger cross-drug duplicate-ingredient HIGH alerts or double dose totals.
    items_by_med: Dict[int, List[InventoryItem]] = defaultdict(list)
    unique_med_items: List[InventoryItem] = []
    for it in ordered_items:
        if it.medicine_id not in items_by_med:
            unique_med_items.append(it)
        items_by_med[it.medicine_id].append(it)

    checked_names = [it.medicine.name for it in unique_med_items]

    member: Optional[FamilyMember] = None
    if member_id is not None:
        member = db.query(FamilyMember).filter(FamilyMember.id == member_id).first()

    warnings: List[ConflictWarning] = []

    # Layer 0: Expiry & Stock Check (per physical inventory box)
    for it in ordered_items:
        status, days_left = compute_inventory_status(it.expiry_date, it.quantity, today)
        if status == "EXPIRED":
            expiry_phrase = (
                "今日到期（已失效）" if days_left == 0 else f"已过期 {abs(days_left)} 天"
            )
            warnings.append(
                ConflictWarning(
                    layer="EXPIRY",
                    severity="HIGH",
                    title=f"药品已过期：{it.medicine.name}",
                    detail=f"该药品有效期至 {it.expiry_date}（{expiry_phrase}），有效成分可能失效或产生有害降解物。",
                    involved_medicines=[it.medicine.name],
                    advice="立即停止服用，并将该批次药品移出药箱按过期药品规范丢弃。",
                )
            )
        elif status == "EXPIRING":
            warnings.append(
                ConflictWarning(
                    layer="EXPIRY",
                    severity="MEDIUM",
                    title=f"药品临近过期：{it.medicine.name}",
                    detail=f"该药品将于 {it.expiry_date} 到期（仅剩 {days_left} 天），请检查性状是否受潮变色。",
                    involved_medicines=[it.medicine.name],
                    advice="建议优先确认药品外观正常，并尽快补充新效期备药。",
                )
            )
        elif status == "USED_UP":
            warnings.append(
                ConflictWarning(
                    layer="EXPIRY",
                    severity="MEDIUM",
                    title=f"库存数量为 0：{it.medicine.name}",
                    detail="该药品在药箱中记录为已用完状态，请核实实物是否存在。",
                    involved_medicines=[it.medicine.name],
                    advice="若已空盒请清理库存记录或扫码补充新药。",
                )
            )

    # Same-medicine multi-batch notice (B7)
    for med_id, med_boxes in items_by_med.items():
        if len(med_boxes) >= 2:
            med_name = med_boxes[0].medicine.name
            warnings.append(
                ConflictWarning(
                    layer="DUPLICATE_INGREDIENT",
                    severity="MEDIUM",
                    title=f"同一药品多批次提醒：{med_name}",
                    detail=(
                        f"同一药品多批次提醒：所选记录包含多盒相同药品（《{med_name}》共 {len(med_boxes)} 个批次），"
                        "请勿重复叠加服用；下方成分叠加与剂量分析已按单品去重计算。"
                    ),
                    involved_medicines=[med_name],
                    advice="多盒同款药品仅代表库存存在多个批次，单次服药请严格按说明书单品剂量服用，切勿重复叠加。",
                )
            )

    # Layer 1: Duplicate Active Ingredient Overdose Detection (deduplicated by medicine_id)
    ing_to_entries: Dict[int, List[Tuple[InventoryItem, MedicineIngredient]]] = defaultdict(list)
    for it in unique_med_items:
        for link in it.medicine.ingredient_links:
            ing_to_entries[link.ingredient_id].append((it, link))

    for ing_id, entries in ing_to_entries.items():
        if len(entries) >= 2:
            ingredient = entries[0][1].ingredient
            med_names = [e[0].medicine.name for e in entries]
            total_unit_dose = sum(e[1].dose_per_unit_mg for e in entries)
            dose_desc = " + ".join(
                f"{e[0].medicine.name}({e[1].dose_per_unit_mg:g}mg/{e[1].unit_desc})"
                for e in entries
            )
            max_str = (
                f"成人日极量为 {ingredient.max_daily_dose_mg:g}mg，"
                if ingredient.max_daily_dose_mg
                else ""
            )
            warnings.append(
                ConflictWarning(
                    layer="DUPLICATE_INGREDIENT",
                    severity="HIGH",
                    title=f"重复用药预警：共同含有【{ingredient.name}】",
                    detail=(
                        f"所选 {len(entries)} 种药品均含有相同有效成分“{ingredient.name}”："
                        f"{dose_desc}，单份累计 {total_unit_dose:g}mg。{max_str}{ingredient.risk_note}"
                    ),
                    involved_medicines=med_names,
                    advice=f"切勿同时服用含“{ingredient.name}”的多种复方制剂，建议只保留其中一种，间隔足量时间或咨询药师。",
                )
            )

    # Layer 2: Drug-Drug Interaction (DDI) Check across distinct selected medicines
    # Fetch all candidate DDI rules for the selected ingredients in a single batched SQL query.
    ddi_lookup: Dict[Tuple[int, int], DDIRule] = {}
    ingredient_ids = set(ing_to_entries.keys())
    if len(unique_med_items) >= 2 and len(ingredient_ids) >= 2:
        candidate_rules = (
            db.query(DDIRule)
            .filter(
                DDIRule.ingredient_a_id.in_(ingredient_ids),
                DDIRule.ingredient_b_id.in_(ingredient_ids),
            )
            .order_by(DDIRule.id.asc())
            .all()
        )
        for rule in candidate_rules:
            pair = (
                min(rule.ingredient_a_id, rule.ingredient_b_id),
                max(rule.ingredient_a_id, rule.ingredient_b_id),
            )
            ddi_lookup.setdefault(pair, rule)

    seen_ddi_pairs = set()
    for i in range(len(unique_med_items)):
        for j in range(i + 1, len(unique_med_items)):
            item_a = unique_med_items[i]
            item_b = unique_med_items[j]
            links_a = item_a.medicine.ingredient_links
            links_b = item_b.medicine.ingredient_links
            for la in links_a:
                for lb in links_b:
                    if la.ingredient_id == lb.ingredient_id:
                        continue
                    ing_pair = (
                        min(la.ingredient_id, lb.ingredient_id),
                        max(la.ingredient_id, lb.ingredient_id),
                    )
                    pair_key = (
                        ing_pair[0],
                        ing_pair[1],
                        item_a.medicine_id,
                        item_b.medicine_id,
                    )
                    if pair_key in seen_ddi_pairs:
                        continue
                    rule = ddi_lookup.get(ing_pair)
                    if rule:
                        seen_ddi_pairs.add(pair_key)
                        warnings.append(
                            ConflictWarning(
                                layer="DDI",
                                severity=rule.severity,
                                title=f"配伍禁忌：{rule.reaction_name}",
                                detail=(
                                    f"《{item_a.medicine.name}》(含{la.ingredient.name}) 与 "
                                    f"《{item_b.medicine.name}》(含{lb.ingredient.name}) 存在药物相互作用。"
                                ),
                                involved_medicines=[item_a.medicine.name, item_b.medicine.name],
                                advice=rule.advice,
                            )
                        )

    # Layer 3: Patient-specific Contraindication Check
    if member is not None:
        for it in unique_med_items:
            hits = _check_patient_contraindications(member, it.medicine)
            for title, detail in hits:
                warnings.append(
                    ConflictWarning(
                        layer="PATIENT_CONTRAINDICATION",
                        severity="HIGH",
                        title=title,
                        detail=detail,
                        involved_medicines=[it.medicine.name],
                        advice=f"请勿给【{member.name}】服用《{it.medicine.name}》，需更换安全替代药物或就医。",
                    )
                )

    # Realistic dose summary calculation with dosage_guide frequency & age-adjusted max cap (B6)
    cap_factor = (
        AGE_GROUP_DOSE_CAP_FACTOR.get(member.age_group, 1.0)
        if member is not None
        else 1.0
    )
    dose_summaries: List[IngredientDoseSummary] = []
    for _ing_id, entries in ing_to_entries.items():
        ingredient = entries[0][1].ingredient
        total_unit_dose = sum(e[1].dose_per_unit_mg for e in entries)
        if ingredient.max_daily_dose_mg and ingredient.max_daily_dose_mg > 0 and total_unit_dose > 0:
            adult_max = round(ingredient.max_daily_dose_mg, 2)
            adjusted_max = round(adult_max * cap_factor, 2) if cap_factor < 1.0 else None
            effective_max = adjusted_max if adjusted_max is not None else adult_max

            entry_doses_per_day = [
                _infer_doses_per_day(e[0].medicine.dosage_guide) for e in entries
            ]
            estimated_doses_per_day = max(entry_doses_per_day)
            estimated_daily_mg = sum(
                e[1].dose_per_unit_mg * freq
                for e, freq in zip(entries, entry_doses_per_day)
            )
            single_pct = round(total_unit_dose / effective_max * 100, 1)
            daily_ratio_pct = round(estimated_daily_mg / effective_max * 100, 1)
            med_names = [e[0].medicine.name for e in entries]

            dose_summaries.append(
                IngredientDoseSummary(
                    ingredient_name=ingredient.name,
                    total_unit_dose_mg=round(total_unit_dose, 2),
                    max_daily_dose_mg=adult_max,
                    adjusted_max_daily_dose_mg=adjusted_max,
                    estimated_doses_per_day=estimated_doses_per_day,
                    single_dose_ratio_pct=single_pct,
                    daily_3x_ratio_pct=daily_ratio_pct,
                    is_duplicate=len(entries) >= 2,
                    involved_medicines=med_names,
                )
            )

            if daily_ratio_pct > 100.0:
                group_note = (
                    f"（{AGE_GROUP_LABELS.get(member.age_group, member.age_group)}保守日极量 {effective_max:g}mg，成人日极量 {adult_max:g}mg）"
                    if adjusted_max is not None and member is not None
                    else f"（成人日极量 {adult_max:g}mg）"
                )
                warnings.append(
                    ConflictWarning(
                        layer="DUPLICATE_INGREDIENT",
                        severity="HIGH",
                        title=f"日极量超限预警：【{ingredient.name}】估算日剂量超标",
                        detail=(
                            f"按药品说明书频次估算，有效成分“{ingredient.name}”日累计摄入约 "
                            f"{estimated_daily_mg:g}mg，已达日极量的 {daily_ratio_pct}%{group_note}。{ingredient.risk_note}"
                        ),
                        involved_medicines=med_names,
                        advice=f"估算日剂量已超过“{ingredient.name}”安全日极量上限，请立即停用叠加制剂并遵医嘱调整剂量。",
                    )
                )

    dose_summaries.sort(key=lambda d: (not d.is_duplicate, -d.daily_3x_ratio_pct))

    if any(w.severity == "HIGH" for w in warnings):
        overall_level = "HIGH"
    elif any(w.severity == "MEDIUM" for w in warnings):
        overall_level = "MEDIUM"
    else:
        overall_level = "SAFE"

    member_layer_skipped = member is None
    disclaimer = (
        f"{MEMBER_SKIPPED_NOTICE}{STANDARD_DISCLAIMER}"
        if member_layer_skipped
        else STANDARD_DISCLAIMER
    )

    return ConflictCheckResponse(
        overall_level=overall_level,
        member_name=member.name if member else None,
        member_layer_skipped=member_layer_skipped,
        checked_medicines=checked_names,
        warnings=warnings,
        dose_summaries=dose_summaries,
        disclaimer=disclaimer,
    )


def recommend_by_symptom(
    db: Session,
    symptom: str,
    member_id: Optional[int],
    today: Optional[date] = None,
) -> SymptomRecommendResponse:
    """Find available household medicines matching symptom, filtering out expired/contraindicated items."""
    keyword = symptom.strip().lower()
    expanded_keywords = _expand_symptom_keywords(keyword)
    member: Optional[FamilyMember] = None
    if member_id is not None:
        member = db.query(FamilyMember).filter(FamilyMember.id == member_id).first()

    items: List[InventoryItem] = (
        db.query(InventoryItem)
        .options(
            joinedload(InventoryItem.medicine)
            .joinedload(Medicine.ingredient_links)
            .joinedload(MedicineIngredient.ingredient)
        )
        .filter(InventoryItem.quantity > 0)
        .all()
    )

    recommended_candidates: List[InventoryItemOut] = []
    filtered_out: List[FilteredOutItem] = []
    seen_filtered_keys: Set[Tuple[int, str]] = set()

    for it in items:
        med_symptoms = [s.lower() for s in (it.medicine.symptoms or [])]
        if not expanded_keywords or not any(
            term in s or s in term
            for term in expanded_keywords
            for s in med_symptoms
        ):
            continue

        item_out = serialize_inventory_item(it, today)
        if item_out.status == "EXPIRED":
            reason = (
                "药品今日到期（已失效），已自动拦截禁用"
                if item_out.days_left == 0
                else f"药品已过期 {abs(item_out.days_left)} 天，已自动拦截禁用"
            )
            key = (item_out.medicine_id, reason)
            if key not in seen_filtered_keys:
                seen_filtered_keys.add(key)
                filtered_out.append(FilteredOutItem(inventory_item=item_out, reason=reason))
            continue

        if member is not None:
            hits = _check_patient_contraindications(member, it.medicine)
            if hits:
                reasons = "；".join(h[0] for h in hits)
                reason = f"成员【{member.name}】存在用药禁忌（{reasons}）"
                key = (item_out.medicine_id, reason)
                if key not in seen_filtered_keys:
                    seen_filtered_keys.add(key)
                    filtered_out.append(FilteredOutItem(inventory_item=item_out, reason=reason))
                continue

        recommended_candidates.append(item_out)

    # Sort recommended so NORMAL appears before EXPIRING, and more days_left first,
    # then deduplicate by medicine_id so multiple boxes of the same drug aren't spammed.
    recommended_candidates.sort(
        key=lambda x: (0 if x.status == "NORMAL" else 1, -x.days_left, x.id)
    )
    recommended: List[InventoryItemOut] = []
    seen_rec_meds: Set[int] = set()
    for item_out in recommended_candidates:
        if item_out.medicine_id not in seen_rec_meds:
            seen_rec_meds.add(item_out.medicine_id)
            recommended.append(item_out)

    return SymptomRecommendResponse(
        symptom=symptom,
        member_name=member.name if member else None,
        recommended=recommended,
        filtered_out=filtered_out,
        disclaimer=STANDARD_DISCLAIMER,
    )
