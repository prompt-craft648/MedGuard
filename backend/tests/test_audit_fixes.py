"""Comprehensive regression tests for all backend audit fixes (B1–B18)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import hashlib
import pytest

import app.database as database_module
from app.engine.conflict_engine import _infer_doses_per_day, check_conflicts
from app.models import FamilyMember, InventoryItem, Medicine


def _med_id(client, exact_or_prefix: str) -> int:
    meds = client.get("/api/medicines").json()
    for m in meds:
        if m["name"] == exact_or_prefix:
            return m["id"]
    for m in meds:
        if exact_or_prefix in m["name"]:
            return m["id"]
    raise AssertionError(f"Medicine not found: {exact_or_prefix}")


def _add_inv(
    client,
    medicine_id: int,
    days_offset: int = 180,
    quantity: int = 2,
    batch_no: str = "AUDIT01",
    location: str = "客厅药箱",
) -> dict:
    res = client.post(
        "/api/inventory",
        json={
            "medicine_id": medicine_id,
            "batch_no": batch_no,
            "quantity": quantity,
            "unit": "盒",
            "expiry_date": (date.today() + timedelta(days=days_offset)).isoformat(),
            "location": location,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def _add_member(
    client,
    name: str,
    age_group: str = "adult",
    role: str = "member",
    allergies=None,
    chronic_diseases=None,
    notes: str = "",
) -> dict:
    res = client.post(
        "/api/members",
        json={
            "name": name,
            "role": role,
            "age_group": age_group,
            "allergies": allergies or [],
            "chronic_diseases": chronic_diseases or [],
            "notes": notes,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


# ---------- B1: Strict age_group Literal & role validation ----------
def test_b1_member_age_group_literal_and_role_validation(client):
    # Invalid age_group on create -> 422
    bad = client.post("/api/members", json={"name": "小明", "age_group": "kid"})
    assert bad.status_code == 422

    # Valid member creation with trimmed role
    created = client.post(
        "/api/members",
        json={"name": "测试角色", "role": "  care  ", "age_group": "child"},
    )
    assert created.status_code == 201
    mid = created.json()["id"]
    assert created.json()["role"] == "care"

    # Invalid age_group on update -> 422
    assert client.put(f"/api/members/{mid}", json={"age_group": "toddler"}).status_code == 422

    # Blank / overly long role -> 422
    assert client.post("/api/members", json={"name": "空角色", "role": "   "}).status_code == 422
    assert client.post("/api/members", json={"name": "长角色", "role": "r" * 33}).status_code == 422
    assert client.put(f"/api/members/{mid}", json={"role": "   "}).status_code == 422
    assert client.put(f"/api/members/{mid}", json={"role": "r" * 33}).status_code == 422


# ---------- B2: Child & elder contraindicated_groups audit ----------
def test_b2_child_and_elder_contraindications_in_seed(client):
    members = client.get("/api/members").json()
    lele = next(m for m in members if "乐乐" in m["name"])
    grandpa = next(m for m in members if m["name"] == "爷爷")

    # Child 乐乐 + 发烧: adult cold tablets must be filtered out; pediatric med safely recommended
    rec = client.get("/api/safety/recommend", params={"symptom": "发烧", "member_id": lele["id"]})
    assert rec.status_code == 200
    body = rec.json()
    rec_names = [item["medicine"]["name"] for item in body["recommended"]]
    filtered_names = [f["inventory_item"]["medicine"]["name"] for f in body["filtered_out"]]

    assert any("小儿氨酚黄那敏" in n for n in rec_names)
    assert not any("泰诺（酚麻美敏片）" in n for n in rec_names)
    assert not any("999感冒灵" in n for n in rec_names)
    assert any("泰诺（酚麻美敏片）" in n for n in filtered_names)
    assert any("999感冒灵" in n for n in filtered_names)

    # Pediatric 美林 added to inventory should also be safely recommended for child 乐乐
    meilin_id = _med_id(client, "美林（布洛芬混悬液）")
    _add_inv(client, meilin_id, days_offset=200)
    rec2 = client.get("/api/safety/recommend", params={"symptom": "发烧", "member_id": lele["id"]}).json()
    assert any("美林" in item["medicine"]["name"] for item in rec2["recommended"])

    # Adult-only 500mg APAP / 白加黑 must flag child
    apap_500 = _add_inv(client, _med_id(client, "对乙酰氨基酚片（扑热息痛）"), days_offset=200)
    baijiahei = _add_inv(client, _med_id(client, "白加黑（氨酚伪麻美芬片）"), days_offset=200)
    chk_child = client.post(
        "/api/safety/check-conflict",
        json={"member_id": lele["id"], "inventory_item_ids": [apap_500["id"], baijiahei["id"]]},
    ).json()
    assert chk_child["overall_level"] == "HIGH"
    child_flags = [
        w for w in chk_child["warnings"]
        if w["layer"] == "PATIENT_CONTRAINDICATION" and "儿童" in w["title"]
    ]
    assert len(child_flags) == 2

    # Elder contraindications: 扑尔敏 & 双氯芬酸钠缓释片 must flag elder
    cpm_item = _add_inv(client, _med_id(client, "马来酸氯苯那敏片（扑尔敏）"), days_offset=200)
    diclo_item = _add_inv(client, _med_id(client, "双氯芬酸钠缓释片（扶他林）"), days_offset=200)
    chk_elder = client.post(
        "/api/safety/check-conflict",
        json={"member_id": grandpa["id"], "inventory_item_ids": [cpm_item["id"], diclo_item["id"]]},
    ).json()
    assert chk_elder["overall_level"] == "HIGH"
    elder_flags = [
        w for w in chk_elder["warnings"]
        if w["layer"] == "PATIENT_CONTRAINDICATION" and "老年人" in w["title"]
    ]
    assert len(elder_flags) == 2


# ---------- B3 & B14: OCR longest-match, ambiguity, dynamic confidence, date parsing ----------
def test_b3_ocr_longest_match_and_multi_drug_ambiguity(client):
    # "泰诺林" & "泰诺林 对乙酰氨基酚混悬滴剂" MUST match 泰诺林, NOT 泰诺（酚麻美敏片）
    for hint in ("泰诺林", "泰诺林 对乙酰氨基酚混悬滴剂"):
        res = client.post("/api/medicines/ocr", data={"hint_text": hint})
        assert res.status_code == 200
        body = res.json()
        assert body["matched_medicine_id"] is not None
        assert body["name"] == "泰诺林（对乙酰氨基酚混悬滴剂）"
        assert body["confidence"] == 0.85
        assert body["ambiguous_candidates"] == []

    # Exact "泰诺" still matches 泰诺（酚麻美敏片）
    res_tn = client.post("/api/medicines/ocr", data={"hint_text": "泰诺 有效期至 2027-10-01"}).json()
    assert res_tn["name"] == "泰诺（酚麻美敏片）"
    assert res_tn["confidence"] == 0.85

    # Multi-drug ambiguous text must NOT drop the second drug
    ambig = client.post("/api/medicines/ocr", data={"hint_text": "阿莫西林胶囊 头孢克肟胶囊"}).json()
    assert ambig["matched_medicine_id"] is None
    assert ambig["confidence"] == 0.55
    assert "阿莫西林胶囊" in ambig["note"]
    assert "头孢克肟胶囊" in ambig["note"]
    assert set(ambig["ambiguous_candidates"]) == {"阿莫西林胶囊", "头孢克肟胶囊"}

    # Fallback no-match uses realistic 0.30 confidence
    miss = client.post("/api/medicines/ocr", data={"hint_text": "无法辨认的模糊药盒"}).json()
    assert miss["matched_medicine_id"] is None
    assert miss["confidence"] == 0.30


def test_b14_ocr_date_label_distinction_and_past_date_warning(client):
    # Labeled future expiry date -> verified
    labeled = client.post(
        "/api/medicines/ocr",
        data={"hint_text": "泰诺林 有效期至 2028-06-30"},
    ).json()
    assert labeled["expiry_date"] == "2028-06-30"
    assert labeled["expiry_date_unverified"] is False
    assert labeled["expiry_date_is_past"] is False
    assert "未标注有效期前缀" not in labeled["note"]

    # Labeled via 失效期 / EXP / EXPIRY / 至
    for prefix in ("失效期", "EXP", "EXPIRY", "至"):
        r = client.post(
            "/api/medicines/ocr",
            data={"hint_text": f"泰诺林 {prefix} 2028-06-30"},
        ).json()
        assert r["expiry_date"] == "2028-06-30"
        assert r["expiry_date_unverified"] is False

    # Unlabeled single date -> flagged in note as possible production date
    unlabeled = client.post(
        "/api/medicines/ocr",
        data={"hint_text": "泰诺林 2028-06-30"},
    ).json()
    assert unlabeled["expiry_date"] == "2028-06-30"
    assert unlabeled["expiry_date_unverified"] is True
    assert "未标注有效期前缀，可能为生产日期，请核对包装" in unlabeled["note"]

    # Past date -> explicitly flagged in note
    past_labeled = client.post(
        "/api/medicines/ocr",
        data={"hint_text": "泰诺林 EXP 2020-01-01"},
    ).json()
    assert past_labeled["expiry_date"] == "2020-01-01"
    assert past_labeled["expiry_date_is_past"] is True
    assert "识别日期已早于今天，可能已过期或为生产日期" in past_labeled["note"]

    # Past unlabeled date -> flagged with BOTH warnings
    past_unlabeled = client.post(
        "/api/medicines/ocr",
        data={"hint_text": "泰诺林 2023-05-10"},
    ).json()
    assert past_unlabeled["expiry_date_unverified"] is True
    assert past_unlabeled["expiry_date_is_past"] is True
    assert "未标注有效期前缀，可能为生产日期，请核对包装" in past_unlabeled["note"]
    assert "识别日期已早于今天，可能已过期或为生产日期" in past_unlabeled["note"]


# ---------- B4 & B5: Allergy class/alias matching & chronic disease synonyms ----------
def test_b4_allergy_aliases_cross_reactivity_and_noise_guard(client):
    inv = client.get("/api/inventory").json()
    id_amox = next(i["id"] for i in inv if "阿莫西林" in i["medicine"]["name"])
    id_cef = next(i["id"] for i in inv if "头孢克肟" in i["medicine"]["name"])
    id_ibu = next(i["id"] for i in inv if "布洛芬缓释胶囊" in i["medicine"]["name"])
    id_huo = next(i["id"] for i in inv if "藿香正气水" in i["medicine"]["name"])
    diclo = _add_inv(client, _med_id(client, "双氯芬酸钠缓释片（扶他林）"), days_offset=200)
    apap = _add_inv(client, _med_id(client, "对乙酰氨基酚片（扑热息痛）"), days_offset=200)

    # English + fullwidth "Ｐｅｎｉｃｉｌｌｉｎ" -> flags 阿莫西林, NOT 头孢克肟
    m_pen = _add_member(client, "青霉素英文", allergies=["Ｐｅｎｉｃｉｌｌｉｎ"])
    res_pen_amox = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_pen["id"], "inventory_item_ids": [id_amox]},
    ).json()
    assert any(w["layer"] == "PATIENT_CONTRAINDICATION" for w in res_pen_amox["warnings"])
    res_pen_cef = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_pen["id"], "inventory_item_ids": [id_cef]},
    ).json()
    assert not any(w["layer"] == "PATIENT_CONTRAINDICATION" for w in res_pen_cef["warnings"])

    # English "cephalosporin" -> flags 头孢克肟, does NOT flag 阿莫西林 (TC-08)
    m_cef = _add_member(client, "头孢英文", allergies=["cephalosporin"])
    assert any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_cef["id"], "inventory_item_ids": [id_cef]},
        ).json()["warnings"]
    )
    assert not any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_cef["id"], "inventory_item_ids": [id_amox]},
        ).json()["warnings"]
    )

    # "alcohol" / "乙醇" -> flags 藿香正气水 (contains ingredient 乙醇)
    m_alc = _add_member(client, "酒精英文", allergies=["alcohol"])
    res_alc = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_alc["id"], "inventory_item_ids": [id_huo]},
    ).json()
    assert any(w["layer"] == "PATIENT_CONTRAINDICATION" for w in res_alc["warnings"])

    # "阿司匹林" allergy -> cross-NSAID warning on 布洛芬 and 双氯芬酸, NOT 对乙酰氨基酚
    m_asp = _add_member(client, "阿司匹林过敏者", allergies=["阿司匹林"])
    res_nsaid = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_asp["id"], "inventory_item_ids": [id_ibu, diclo["id"]]},
    ).json()
    pt_warnings = [w for w in res_nsaid["warnings"] if w["layer"] == "PATIENT_CONTRAINDICATION"]
    assert len(pt_warnings) == 2
    res_apap = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_asp["id"], "inventory_item_ids": [apap["id"]]},
    ).json()
    assert not any(w["layer"] == "PATIENT_CONTRAINDICATION" for w in res_apap["warnings"])

    # 1-char noise allergies ("水", "片") must be ignored (zero false positives)
    m_noise = _add_member(client, "单字噪声", allergies=["水", "片"])
    res_noise = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_noise["id"], "inventory_item_ids": [id_huo, apap["id"]]},
    ).json()
    assert not any(w["layer"] == "PATIENT_CONTRAINDICATION" for w in res_noise["warnings"])


def test_b5_chronic_disease_synonyms_and_deduplication(client):
    inv = client.get("/api/inventory").json()
    id_ibu = next(i["id"] for i in inv if "布洛芬缓释胶囊" in i["medicine"]["name"])
    id_tylenol = next(i["id"] for i in inv if "泰诺（酚麻美敏片）" in i["medicine"]["name"])
    loratadine = _add_inv(client, _med_id(client, "氯雷他定片（开瑞坦）"), days_offset=200)
    cetirizine = _add_inv(client, _med_id(client, "盐酸西替利嗪片"), days_offset=200)
    id_999 = next(i["id"] for i in inv if "999感冒灵" in i["medicine"]["name"])

    # 消化性溃疡 + 胃出血 (both peptic_ulcer) against 布洛芬 (胃溃疡 + 消化道出血) -> deduplicated to 1 hit
    m_ulcer = _add_member(client, "溃疡患者", chronic_diseases=["消化性溃疡", "胃出血"])
    res_ulcer = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_ulcer["id"], "inventory_item_ids": [id_ibu]},
    ).json()
    ulcer_hits = [w for w in res_ulcer["warnings"] if w["layer"] == "PATIENT_CONTRAINDICATION"]
    assert len(ulcer_hits) == 1

    # 支气管哮喘 + 血压高 + 青光眼
    m_multi = _add_member(client, "多慢病患者", chronic_diseases=["支气管哮喘", "血压高", "青光眼"])
    res_ibu = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_multi["id"], "inventory_item_ids": [id_ibu]},
    ).json()
    assert any("支气管哮喘" in w["title"] for w in res_ibu["warnings"])
    res_tn = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_multi["id"], "inventory_item_ids": [id_tylenol]},
    ).json()
    titles_tn = [w["title"] for w in res_tn["warnings"] if w["layer"] == "PATIENT_CONTRAINDICATION"]
    assert any("血压高" in t for t in titles_tn)
    assert any("青光眼" in t for t in titles_tn)

    # 肝功能不全 matches 氯雷他定 (严重肝功能不全) & 999 (严重肝肾功能不全), NOT 西替利嗪 (严重肾功能不全)
    m_liver = _add_member(client, "肝功能患者", chronic_diseases=["肝功能不全"])
    assert any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_liver["id"], "inventory_item_ids": [loratadine["id"]]},
        ).json()["warnings"]
    )
    assert any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_liver["id"], "inventory_item_ids": [id_999]},
        ).json()["warnings"]
    )
    assert not any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_liver["id"], "inventory_item_ids": [cetirizine["id"]]},
        ).json()["warnings"]
    )

    # 肾功能不全 matches 西替利嗪 & 999, NOT 氯雷他定
    m_kidney = _add_member(client, "肾功能患者", chronic_diseases=["肾功能不全"])
    assert any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_kidney["id"], "inventory_item_ids": [cetirizine["id"]]},
        ).json()["warnings"]
    )
    assert not any(
        w["layer"] == "PATIENT_CONTRAINDICATION"
        for w in client.post(
            "/api/safety/check-conflict",
            json={"member_id": m_kidney["id"], "inventory_item_ids": [loratadine["id"]]},
        ).json()["warnings"]
    )


# ---------- B6: Realistic doses_per_day, age-adjusted max cap, >100% escalates to HIGH ----------
def test_b6_dosage_inference_age_caps_and_high_escalation(client):
    assert _infer_doses_per_day("口服，成人一次1-2片，每6小时一次") == 4
    assert _infer_doses_per_day("口服，一次1片，q6h") == 4
    assert _infer_doses_per_day("开水冲服，一次1袋，一日3次") == 3
    assert _infer_doses_per_day("口服，成人一次1粒，一日2次") == 2
    assert _infer_doses_per_day("餐前整片吞服，一日1次，每次100mg") == 1
    assert _infer_doses_per_day("按体重遵医嘱") == 3

    inv = client.get("/api/inventory").json()
    id_aspirin = next(i["id"] for i in inv if "阿司匹林" in i["medicine"]["name"])
    apap_500 = _add_inv(client, _med_id(client, "对乙酰氨基酚片（扑热息痛）"), days_offset=200)

    # 阿司匹林 100mg 一日1次 -> estimated_doses_per_day=1, daily ratio = 2.5% (not 7.5%)
    res_asp = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [id_aspirin]},
    ).json()
    asp_dose = next(d for d in res_asp["dose_summaries"] if d["ingredient_name"] == "阿司匹林")
    assert asp_dose["estimated_doses_per_day"] == 1
    assert asp_dose["adjusted_max_daily_dose_mg"] is None
    assert asp_dose["daily_3x_ratio_pct"] == 2.5

    # Healthy elder (no diseases/allergies) + 对乙酰氨基酚片 500mg (4x/day = 2000mg vs elder 75% cap 1500mg = 133.3%)
    # Must emit HIGH dose-limit warning and escalate overall_level to HIGH!
    m_elder = _add_member(client, "健康老人", age_group="elder")
    res_elder = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_elder["id"], "inventory_item_ids": [apap_500["id"]]},
    ).json()
    apap_summary = next(
        d for d in res_elder["dose_summaries"] if d["ingredient_name"] == "对乙酰氨基酚"
    )
    assert apap_summary["estimated_doses_per_day"] == 4
    assert apap_summary["max_daily_dose_mg"] == 2000.0
    assert apap_summary["adjusted_max_daily_dose_mg"] == 1500.0
    assert apap_summary["daily_3x_ratio_pct"] == 133.3
    assert res_elder["overall_level"] == "HIGH"
    assert any(
        w["severity"] == "HIGH" and "日极量超限预警" in w["title"]
        for w in res_elder["warnings"]
    )

    # Child cap = 50% (1000mg for APAP); 小儿氨酚黄那敏颗粒 (125mg * 3 = 375mg -> 37.5%) stays SAFE!
    id_child_cold = next(i["id"] for i in inv if "小儿氨酚黄那敏" in i["medicine"]["name"])
    m_child = _add_member(client, "健康儿童", age_group="child")
    res_child = client.post(
        "/api/safety/check-conflict",
        json={"member_id": m_child["id"], "inventory_item_ids": [id_child_cold]},
    ).json()
    child_apap = next(
        d for d in res_child["dose_summaries"] if d["ingredient_name"] == "对乙酰氨基酚"
    )
    assert child_apap["adjusted_max_daily_dose_mg"] == 1000.0
    assert child_apap["daily_3x_ratio_pct"] == 37.5
    assert res_child["overall_level"] == "SAFE"


# ---------- B7: Same-medicine multi-batch deduplication in check-conflict & recommend ----------
def test_b7_same_medicine_multi_batch_and_recommend_dedupe(client):
    inv = client.get("/api/inventory").json()
    box1 = next(i for i in inv if "999感冒灵" in i["medicine"]["name"])
    box2 = _add_inv(client, box1["medicine_id"], days_offset=300, batch_no="999_BOX2")

    res = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [box1["id"], box2["id"]]},
    ).json()
    # Must NOT emit HIGH cross-drug duplicate warning; must emit ONE MEDIUM same-medicine notice
    assert res["overall_level"] == "MEDIUM"
    assert not any(w["severity"] == "HIGH" for w in res["warnings"])
    same_med_warnings = [w for w in res["warnings"] if "同一药品多批次提醒" in w["title"]]
    assert len(same_med_warnings) == 1
    assert same_med_warnings[0]["severity"] == "MEDIUM"

    # Dose summary must be deduplicated (single 200mg unit, is_duplicate=False)
    apap = next(d for d in res["dose_summaries"] if d["ingredient_name"] == "对乙酰氨基酚")
    assert apap["total_unit_dose_mg"] == 200.0
    assert apap["is_duplicate"] is False

    # /safety/recommend must deduplicate multiple boxes of the same medicine
    mont_id = _med_id(client, "蒙脱石散（思密达）")
    _add_inv(client, mont_id, days_offset=100, batch_no="MONT_B2")
    rec = client.get("/api/safety/recommend", params={"symptom": "腹泻"}).json()
    mont_recs = [x for x in rec["recommended"] if x["medicine_id"] == mont_id]
    assert len(mont_recs) == 1


# ---------- B8: CORS policy ----------
def test_b8_cors_allows_local_and_lan_rejects_evil_origin(client):
    for allowed in (
        "http://localhost:5173",
        "https://localhost:5173",
        "http://127.0.0.1:5173",
        "https://192.168.1.25:5173",
        "http://10.0.0.8:8080",
        "https://172.16.5.9:5173",
    ):
        res = client.get("/api/health", headers={"Origin": allowed})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == allowed
        assert res.headers.get("access-control-allow-credentials") is None

    for blocked in (
        "http://evil.com",
        "https://evil.com",
        "http://localhost.evil.com",
        "http://172.32.0.1:5173",
    ):
        res = client.get("/api/health", headers={"Origin": blocked})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") is None


# ---------- B9 & B10: Explicit null rejection (zero 500s) & input bounds ----------
def test_b9_explicit_null_updates_return_422_not_500(client):
    inv_id = client.get("/api/inventory").json()[0]["id"]
    for field in ("expiry_date", "quantity", "medicine_id", "unit", "location", "batch_no"):
        res = client.put(f"/api/inventory/{inv_id}", json={field: None})
        assert res.status_code == 422, (field, res.status_code, res.text)

    mem_id = client.get("/api/members").json()[0]["id"]
    for field in ("name", "age_group", "role", "allergies", "chronic_diseases", "notes"):
        res = client.put(f"/api/members/{mem_id}", json={field: None})
        assert res.status_code == 422, (field, res.status_code, res.text)


def test_b10_input_bounds_and_ocr_limits(client):
    med_id = _med_id(client, "蒙脱石散（思密达）")
    valid_exp = (date.today() + timedelta(days=90)).isoformat()

    # Quantity upper bound (le=9999) and overflow protection
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 10000, "expiry_date": valid_exp},
    ).status_code == 422
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 10**30, "expiry_date": valid_exp},
    ).status_code == 422

    # Expiry date window [2000-01-01, 2099-12-31]
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 1, "expiry_date": "1999-12-31"},
    ).status_code == 422
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 1, "expiry_date": "2100-01-01"},
    ).status_code == 422

    # String length bounds on inventory
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 1, "expiry_date": valid_exp, "location": "柜" * 65},
    ).status_code == 422
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 1, "expiry_date": valid_exp, "batch_no": "B" * 65},
    ).status_code == 422
    assert client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 1, "expiry_date": valid_exp, "unit": "盒" * 17},
    ).status_code == 422

    # Member bounds: name, notes, allergies count & item length
    assert client.post("/api/members", json={"name": "名" * 65}).status_code == 422
    assert client.post("/api/members", json={"name": "正常", "notes": "注" * 501}).status_code == 422
    assert client.post(
        "/api/members", json={"name": "正常", "allergies": [f"过敏{i}" for i in range(31)]}
    ).status_code == 422
    assert client.post(
        "/api/members", json={"name": "正常", "allergies": ["过" * 33]}
    ).status_code == 422
    assert client.post(
        "/api/members", json={"name": "正常", "chronic_diseases": [f"病{i}" for i in range(31)]}
    ).status_code == 422
    assert client.post(
        "/api/members", json={"name": "正常", "chronic_diseases": ["病" * 33]}
    ).status_code == 422

    # Conflict check inventory_item_ids max_length=50
    assert client.post(
        "/api/safety/check-conflict",
        json={"inventory_item_ids": list(range(1, 52))},
    ).status_code == 422

    # OCR hint_text > 500 -> 422
    assert client.post("/api/medicines/ocr", data={"hint_text": "药" * 501}).status_code == 422

    # OCR uploaded file > 10MB -> 413
    oversized = b"\x00" * (10 * 1024 * 1024 + 1)
    big_res = client.post(
        "/api/medicines/ocr",
        files={"file": ("big.jpg", oversized, "image/jpeg")},
    )
    assert big_res.status_code == 413


# ---------- B11: Consume rejects EXPIRED (400) & atomic concurrent decrement ----------
def test_b11_consume_blocks_expired_and_is_atomic_under_concurrency(client):
    med_id = _med_id(client, "蒙脱石散（思密达）")

    # Expired in the past -> 400
    expired_item = _add_inv(client, med_id, days_offset=-3, quantity=2, batch_no="EXP_BLOCK")
    res_exp = client.post(f"/api/inventory/{expired_item['id']}/consume")
    assert res_exp.status_code == 400
    assert res_exp.json()["detail"] == "该药品已过期，禁止服药扣减，请尽快清理"

    # Expiring today (days_left == 0, status EXPIRED) -> also 400
    today_item = _add_inv(client, med_id, days_offset=0, quantity=1, batch_no="EXP_TODAY")
    res_today = client.post(f"/api/inventory/{today_item['id']}/consume")
    assert res_today.status_code == 400
    assert res_today.json()["detail"] == "该药品已过期，禁止服药扣减，请尽快清理"

    # Concurrent double-clicks: quantity=3, 10 concurrent requests -> exactly 3 x 200 and 7 x 409
    fresh = _add_inv(client, med_id, days_offset=120, quantity=3, batch_no="CONC01")
    item_id = fresh["id"]

    def _hit(_idx):
        return client.post(f"/api/inventory/{item_id}/consume").status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(_hit, range(10)))

    assert statuses.count(200) == 3
    assert statuses.count(409) == 7

    final_items = [i for i in client.get("/api/inventory").json() if i["id"] == item_id]
    assert len(final_items) == 1
    assert final_items[0]["quantity"] == 0
    assert final_items[0]["status"] == "USED_UP"


# ---------- B12, B13, B18: Expiry day-0 wording, anonymous check notice, status 422, get_db rollback ----------
def test_b12_days_left_zero_wording(client):
    med_id = _med_id(client, "蒙脱石散（思密达）")
    today_item = _add_inv(client, med_id, days_offset=0, quantity=1, batch_no="DAY0")
    assert today_item["status"] == "EXPIRED"
    assert today_item["days_left"] == 0

    chk = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [today_item["id"]]},
    ).json()
    exp_warn = next(w for w in chk["warnings"] if w["layer"] == "EXPIRY")
    assert "今日到期（已失效）" in exp_warn["detail"]
    assert "已过期 0 天" not in exp_warn["detail"]

    rec = client.get("/api/safety/recommend", params={"symptom": "腹泻"}).json()
    day0_filtered = [
        f for f in rec["filtered_out"] if f["inventory_item"]["id"] == today_item["id"]
    ]
    assert day0_filtered
    assert "今日到期（已失效）" in day0_filtered[0]["reason"]
    assert "已过期 0 天" not in day0_filtered[0]["reason"]


def test_b13_member_layer_skipped_notice_and_soft_safe_log(client):
    inv = client.get("/api/inventory").json()
    id_mont = next(i["id"] for i in inv if "蒙脱石散" in i["medicine"]["name"])

    # Anonymous check (member_id=None) -> member_layer_skipped=True + disclaimer notice + soft log summary
    anon = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [id_mont]},
    ).json()
    assert anon["overall_level"] == "SAFE"
    assert anon["member_layer_skipped"] is True
    assert "未指定家庭成员，已跳过第 3 层个体禁忌校验" in anon["disclaimer"]

    logs = client.get("/api/safety/logs", params={"limit": 1}).json()
    assert logs[0]["summary"] == "未发现已知规则冲突（请仍核对药品说明书）"

    # Member-specified check -> member_layer_skipped=False
    mama_id = next(m["id"] for m in client.get("/api/members").json() if m["name"] == "妈妈")
    named = client.post(
        "/api/safety/check-conflict",
        json={"member_id": mama_id, "inventory_item_ids": [id_mont]},
    ).json()
    assert named["member_layer_skipped"] is False
    assert "已跳过第 3 层" not in named["disclaimer"]


def test_b18_inventory_status_filter_validation_and_get_db_rollback(client, test_db_factory, monkeypatch):
    # Valid statuses (empty, case-insensitive) -> 200
    for st in ("", "NORMAL", "expiring", "EXPIRED", "USED_UP"):
        assert client.get("/api/inventory", params={"status": st}).status_code == 200

    # Bogus status -> 422
    assert client.get("/api/inventory", params={"status": "BOGUS"}).status_code == 422

    # get_db() rolls back dirty uncommitted state on exception
    _engine, TestingSessionLocal = test_db_factory
    monkeypatch.setattr(database_module, "SessionLocal", TestingSessionLocal)

    gen = database_module.get_db()
    db = next(gen)
    db.add(FamilyMember(name="回滚测试成员", role="member", age_group="adult"))
    db.flush()
    with pytest.raises(RuntimeError, match="boom"):
        gen.throw(RuntimeError("boom"))

    verify_db = TestingSessionLocal()
    try:
        assert (
            verify_db.query(FamilyMember)
            .filter(FamilyMember.name == "回滚测试成员")
            .first()
            is None
        )
    finally:
        verify_db.close()


# ---------- B17: Real backend/medbox.db is never modified by TestClient ----------
def test_b17_testclient_never_touches_real_medbox_db(client):
    real_db = Path(__file__).resolve().parent.parent / "medbox.db"
    if not real_db.exists():
        pytest.skip("backend/medbox.db not present")

    before_stat = real_db.stat()
    before_hash = hashlib.sha256(real_db.read_bytes()).hexdigest()

    # Exercise write endpoints via TestClient
    m = _add_member(client, "隔离验证成员")
    assert client.delete(f"/api/members/{m['id']}").status_code == 204

    after_stat = real_db.stat()
    after_hash = hashlib.sha256(real_db.read_bytes()).hexdigest()
    assert after_stat.st_mtime_ns == before_stat.st_mtime_ns
    assert after_hash == before_hash
