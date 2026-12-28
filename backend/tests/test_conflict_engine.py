"""Unit tests for the 4-layer deterministic medication conflict engine & expiry boundaries."""

from datetime import date, timedelta

from app.engine.conflict_engine import (
    check_conflicts,
    compute_inventory_status,
    recommend_by_symptom,
)
from app.models import FamilyMember, InventoryItem, Medicine


def test_expiry_status_boundaries():
    today = date(2026, 12, 16)
    assert compute_inventory_status(today + timedelta(days=31), 1, today) == ("NORMAL", 31)
    assert compute_inventory_status(today + timedelta(days=30), 1, today) == ("EXPIRING", 30)
    assert compute_inventory_status(today + timedelta(days=1), 1, today) == ("EXPIRING", 1)
    assert compute_inventory_status(today, 1, today) == ("EXPIRED", 0)
    assert compute_inventory_status(today - timedelta(days=1), 1, today) == ("EXPIRED", -1)
    assert compute_inventory_status(today + timedelta(days=100), 0, today) == ("USED_UP", 100)


def _get_item_id(db_session, med_name_prefix: str) -> int:
    med = db_session.query(Medicine).filter(Medicine.name.like(f"{med_name_prefix}%")).first()
    assert med is not None, f"Medicine {med_name_prefix} not found in seed"
    item = db_session.query(InventoryItem).filter(InventoryItem.medicine_id == med.id).first()
    if item:
        return item.id
    item = InventoryItem(
        medicine_id=med.id,
        batch_no="TEST01",
        quantity=1,
        unit="盒",
        expiry_date=date.today() + timedelta(days=180),
        location="测试药箱",
        status="NORMAL",
    )
    db_session.add(item)
    db_session.commit()
    return item.id


def test_duplicate_acetaminophen_999_and_tylenol(db_session):
    id_999 = _get_item_id(db_session, "999感冒灵")
    id_tylenol = _get_item_id(db_session, "泰诺")

    res = check_conflicts(db_session, member_id=None, inventory_item_ids=[id_999, id_tylenol])
    assert res.overall_level == "HIGH"
    dup_warnings = [w for w in res.warnings if w.layer == "DUPLICATE_INGREDIENT"]
    assert any("对乙酰氨基酚" in w.title for w in dup_warnings)


def test_ddi_cefixime_and_huoxiang_ethanol(db_session):
    id_cefixime = _get_item_id(db_session, "头孢克肟")
    id_huoxiang = _get_item_id(db_session, "藿香正气水")

    res = check_conflicts(db_session, member_id=None, inventory_item_ids=[id_cefixime, id_huoxiang])
    assert res.overall_level == "HIGH"
    assert any(w.layer == "DDI" and "双硫仑" in w.title for w in res.warnings)
    assert any(w.layer == "EXPIRY" and w.severity == "HIGH" for w in res.warnings)


def test_patient_contraindications_allergy_child_and_elder(db_session):
    mama = db_session.query(FamilyMember).filter(FamilyMember.name == "妈妈").first()
    lele = db_session.query(FamilyMember).filter(FamilyMember.name.like("乐乐%")).first()
    grandpa = db_session.query(FamilyMember).filter(FamilyMember.name == "爷爷").first()

    id_amoxicillin = _get_item_id(db_session, "阿莫西林")
    id_aspirin = _get_item_id(db_session, "阿司匹林")

    # 青霉素过敏 -> 阿莫西林拦截
    res_mama = check_conflicts(db_session, member_id=mama.id, inventory_item_ids=[id_amoxicillin])
    assert res_mama.overall_level == "HIGH"
    assert any(w.layer == "PATIENT_CONTRAINDICATION" and "青霉素" in w.title for w in res_mama.warnings)

    # 儿童禁用阿司匹林
    res_lele = check_conflicts(db_session, member_id=lele.id, inventory_item_ids=[id_aspirin])
    assert res_lele.overall_level == "HIGH"
    assert any(w.layer == "PATIENT_CONTRAINDICATION" and "儿童" in w.title for w in res_lele.warnings)

    # 爷爷胃溃疡禁用阿司匹林
    res_grandpa = check_conflicts(db_session, member_id=grandpa.id, inventory_item_ids=[id_aspirin])
    assert res_grandpa.overall_level == "HIGH"
    assert any(w.layer == "PATIENT_CONTRAINDICATION" and "胃溃疡" in w.title for w in res_grandpa.warnings)


def test_safe_combination_no_false_positive(db_session):
    id_montmorillonite = _get_item_id(db_session, "蒙脱石散")
    mama = db_session.query(FamilyMember).filter(FamilyMember.name == "妈妈").first()

    res = check_conflicts(db_session, member_id=mama.id, inventory_item_ids=[id_montmorillonite])
    assert res.overall_level == "SAFE"
    assert len(res.warnings) == 0


def test_symptom_recommend_filters_expired_and_contraindicated(db_session):
    lele = db_session.query(FamilyMember).filter(FamilyMember.name.like("乐乐%")).first()
    # 腹泻 -> 蒙脱石散 (NORMAL, safe) & 藿香正气水 (EXPIRED, child contraindicated)
    rec = recommend_by_symptom(db_session, "腹泻", member_id=lele.id)
    rec_names = [x.medicine.name for x in rec.recommended]
    filtered_names = [x.inventory_item.medicine.name for x in rec.filtered_out]

    assert any("蒙脱石散" in n for n in rec_names)
    assert any("藿香正气水" in n for n in filtered_names)
