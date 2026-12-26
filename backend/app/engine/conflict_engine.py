"""Deterministic 4-layer medication safety & conflict detection engine."""

from collections import defaultdict
from datetime import date
from typing import Dict, List, Optional, Tuple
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

AGE_GROUP_LABELS = {
    "adult": "成人",
    "child": "儿童",
    "elder": "老年人",
    "pregnant": "孕妇/哺乳期",
}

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
    """Return list of (title, detail) contraindications for a member & medicine."""
    hits: List[Tuple[str, str]] = []
    allergies = [a.strip() for a in (member.allergies or []) if a.strip()]
    diseases = [d.strip() for d in (member.chronic_diseases or []) if d.strip()]
    age_group = member.age_group

    # 1. Allergy check against medicine name, generic name, ingredient names, and categories
    searchable_tokens = [med.name, med.generic_name]
    for link in med.ingredient_links:
        searchable_tokens.append(link.ingredient.name)
        searchable_tokens.append(link.ingredient.category)

    for allergy in allergies:
        allergy_lower = allergy.lower()
        if any(allergy_lower in token.lower() for token in searchable_tokens if token):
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

    # 3. Chronic disease check
    for disease in diseases:
        for contra in (med.contraindicated_diseases or []):
            if disease.lower() in contra.lower() or contra.lower() in disease.lower():
                hits.append(
                    (
                        f"慢病禁忌：{disease}",
                        f"成员【{member.name}】患有“{disease}”，《{med.name}》标注“{contra}”患者禁用/慎用。",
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
    checked_names = [it.medicine.name for it in ordered_items]

    member: Optional[FamilyMember] = None
    if member_id is not None:
        member = db.query(FamilyMember).filter(FamilyMember.id == member_id).first()

    warnings: List[ConflictWarning] = []

    # Layer 0: Expiry & Stock Check
    for it in ordered_items:
        status, days_left = compute_inventory_status(it.expiry_date, it.quantity, today)
        if status == "EXPIRED":
            warnings.append(
                ConflictWarning(
                    layer="EXPIRY",
                    severity="HIGH",
                    title=f"药品已过期：{it.medicine.name}",
                    detail=f"该药品有效期至 {it.expiry_date}（已过期 {abs(days_left)} 天），有效成分可能失效或产生有害降解物。",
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

    # Layer 1: Duplicate Active Ingredient Overdose Detection
    ing_to_entries: Dict[int, List[Tuple[InventoryItem, MedicineIngredient]]] = defaultdict(list)
    for it in ordered_items:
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

    # Layer 2: Drug-Drug Interaction (DDI) Check across distinct selected items
    # Fetch all candidate DDI rules for the selected ingredients in a single batched SQL query.
    ddi_lookup: Dict[Tuple[int, int], DDIRule] = {}
    ingredient_ids = set(ing_to_entries.keys())
    if len(ordered_items) >= 2 and len(ingredient_ids) >= 2:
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
    for i in range(len(ordered_items)):
        for j in range(i + 1, len(ordered_items)):
            item_a = ordered_items[i]
            item_b = ordered_items[j]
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
                        item_a.id,
                        item_b.id,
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
        for it in ordered_items:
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

    if any(w.severity == "HIGH" for w in warnings):
        overall_level = "HIGH"
    elif any(w.severity == "MEDIUM" for w in warnings):
        overall_level = "MEDIUM"
    else:
        overall_level = "SAFE"

    dose_summaries: List[IngredientDoseSummary] = []
    for _ing_id, entries in ing_to_entries.items():
        ingredient = entries[0][1].ingredient
        total_unit_dose = sum(e[1].dose_per_unit_mg for e in entries)
        if ingredient.max_daily_dose_mg and ingredient.max_daily_dose_mg > 0 and total_unit_dose > 0:
            single_pct = round(total_unit_dose / ingredient.max_daily_dose_mg * 100, 1)
            daily_3x_pct = round((total_unit_dose * 3) / ingredient.max_daily_dose_mg * 100, 1)
            dose_summaries.append(
                IngredientDoseSummary(
                    ingredient_name=ingredient.name,
                    total_unit_dose_mg=round(total_unit_dose, 2),
                    max_daily_dose_mg=round(ingredient.max_daily_dose_mg, 2),
                    single_dose_ratio_pct=single_pct,
                    daily_3x_ratio_pct=daily_3x_pct,
                    is_duplicate=len(entries) >= 2,
                    involved_medicines=[e[0].medicine.name for e in entries],
                )
            )
    dose_summaries.sort(key=lambda d: (not d.is_duplicate, -d.daily_3x_ratio_pct))

    return ConflictCheckResponse(
        overall_level=overall_level,
        member_name=member.name if member else None,
        checked_medicines=checked_names,
        warnings=warnings,
        dose_summaries=dose_summaries,
        disclaimer=STANDARD_DISCLAIMER,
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

    recommended: List[InventoryItemOut] = []
    filtered_out: List[FilteredOutItem] = []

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
            filtered_out.append(
                FilteredOutItem(
                    inventory_item=item_out,
                    reason=f"药品已过期 {abs(item_out.days_left)} 天，已自动拦截禁用",
                )
            )
            continue

        if member is not None:
            hits = _check_patient_contraindications(member, it.medicine)
            if hits:
                reasons = "；".join(h[0] for h in hits)
                filtered_out.append(
                    FilteredOutItem(
                        inventory_item=item_out,
                        reason=f"成员【{member.name}】存在用药禁忌（{reasons}）",
                    )
                )
                continue

        recommended.append(item_out)

    # Sort recommended so NORMAL appears before EXPIRING, and more days_left first
    recommended.sort(key=lambda x: (0 if x.status == "NORMAL" else 1, -x.days_left))

    return SymptomRecommendResponse(
        symptom=symptom,
        member_name=member.name if member else None,
        recommended=recommended,
        filtered_out=filtered_out,
        disclaimer=STANDARD_DISCLAIMER,
    )
