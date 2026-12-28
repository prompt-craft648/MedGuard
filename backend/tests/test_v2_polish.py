"""Tests for v2 polish upgrades across backend core and safety engine."""

from datetime import date, timedelta
import re
import warnings

from sqlalchemy import event

from app.engine.conflict_engine import check_conflicts
from app.models import FamilyMember, InventoryItem, Medicine, SafetyCheckLog


def _inventory_id(client, keyword: str) -> int:
    items = client.get("/api/inventory").json()
    hit = [i for i in items if keyword in i["medicine"]["name"]]
    assert hit, f"seed inventory not found: {keyword}"
    return hit[0]["id"]


def _medicine_id(client, keyword: str) -> int:
    meds = client.get("/api/medicines", params={"q": keyword}).json()
    assert meds, f"seed medicine not found: {keyword}"
    return meds[0]["id"]


def _member_id(client, keyword: str) -> int:
    members = client.get("/api/members").json()
    hit = [m for m in members if keyword in m["name"]]
    assert hit, f"seed member not found: {keyword}"
    return hit[0]["id"]


def test_process_time_header_on_health_and_check_conflict(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert "x-process-time-ms" in health.headers
    assert re.fullmatch(r"\d+\.\d{2}", health.headers["x-process-time-ms"])
    assert float(health.headers["x-process-time-ms"]) >= 0.0

    id_999 = _inventory_id(client, "999感冒灵")
    id_tylenol = _inventory_id(client, "泰诺")
    chk = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [id_999, id_tylenol]},
    )
    assert chk.status_code == 200
    assert "x-process-time-ms" in chk.headers
    assert re.fullmatch(r"\d+\.\d{2}", chk.headers["x-process-time-ms"])
    assert float(chk.headers["x-process-time-ms"]) >= 0.0


def test_dashboard_summary_v2_fields(client):
    # Create a safety check log first so recent_logs is populated
    id_999 = _inventory_id(client, "999感冒灵")
    id_tylenol = _inventory_id(client, "泰诺")
    assert (
        client.post(
            "/api/safety/check-conflict",
            json={"member_id": None, "inventory_item_ids": [id_999, id_tylenol]},
        ).status_code
        == 200
    )

    res = client.get("/api/dashboard/summary")
    assert res.status_code == 200
    data = res.json()

    assert data["total_catalog_count"] == 50
    assert data["total_ddi_rules_count"] == 18
    assert isinstance(data["recent_logs"], list)
    assert 1 <= len(data["recent_logs"]) <= 5
    assert data["recent_logs"][0]["overall_level"] == "HIGH"
    assert isinstance(data["location_counts"], dict)
    assert sum(data["location_counts"].values()) == data["total_items"]
    assert "客厅药箱" in data["location_counts"]
    assert isinstance(data["expiring_7d_count"], int)
    assert data["expiring_7d_count"] >= 0
    assert data["total_items"] == (
        data["normal_count"]
        + data["expiring_count"]
        + data["expired_count"]
        + data["used_up_count"]
    )


def test_inventory_consume_decrements_and_flips_used_up(client):
    med_id = _medicine_id(client, "蒙脱石")
    created = client.post(
        "/api/inventory",
        json={
            "medicine_id": med_id,
            "batch_no": "CONSUME01",
            "quantity": 2,
            "unit": "盒",
            "expiry_date": (date.today() + timedelta(days=120)).isoformat(),
            "location": "客厅药箱",
        },
    )
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert created.json()["status"] == "NORMAL"

    first = client.post(f"/api/inventory/{item_id}/consume")
    assert first.status_code == 200
    assert first.json()["quantity"] == 1
    assert first.json()["status"] == "NORMAL"

    second = client.post(f"/api/inventory/{item_id}/consume")
    assert second.status_code == 200
    assert second.json()["quantity"] == 0
    assert second.json()["status"] == "USED_UP"

    # Already 0 -> 409 Conflict
    third = client.post(f"/api/inventory/{item_id}/consume")
    assert third.status_code in (409, 422)

    # Missing item -> 404
    assert client.post("/api/inventory/999999/consume").status_code == 404

    assert client.delete(f"/api/inventory/{item_id}").status_code == 204


def test_inventory_batch_clear_expired_atomic_and_selective(client):
    med_id = _medicine_id(client, "蒙脱石")
    # Create an extra expired item (qty=1) and an already-used-up item with past expiry (qty=0)
    extra_expired = client.post(
        "/api/inventory",
        json={
            "medicine_id": med_id,
            "batch_no": "EXP_NEW",
            "quantity": 1,
            "unit": "盒",
            "expiry_date": (date.today() - timedelta(days=2)).isoformat(),
            "location": "测试柜",
        },
    ).json()
    used_up_past = client.post(
        "/api/inventory",
        json={
            "medicine_id": med_id,
            "batch_no": "USED_PAST",
            "quantity": 0,
            "unit": "盒",
            "expiry_date": (date.today() - timedelta(days=10)).isoformat(),
            "location": "测试柜",
        },
    ).json()
    assert used_up_past["status"] == "USED_UP"

    before_expired = client.get("/api/inventory", params={"status": "EXPIRED"}).json()
    expected_deleted_ids = sorted(item["id"] for item in before_expired)
    assert len(expected_deleted_ids) >= 2
    assert extra_expired["id"] in expected_deleted_ids

    res = client.post("/api/inventory/batch-clear-expired")
    assert res.status_code == 200
    body = res.json()
    assert body["deleted_count"] == len(expected_deleted_ids)
    assert sorted(body["deleted_ids"]) == expected_deleted_ids

    # No EXPIRED stock remains, while NORMAL / EXPIRING / USED_UP remain intact
    assert client.get("/api/inventory", params={"status": "EXPIRED"}).json() == []
    remaining = client.get("/api/inventory").json()
    remaining_ids = {item["id"] for item in remaining}
    assert used_up_past["id"] in remaining_ids
    assert any(item["status"] == "NORMAL" for item in remaining)
    assert any(item["status"] == "EXPIRING" for item in remaining)

    # Idempotent when nothing expired remains
    again = client.post("/api/inventory/batch-clear-expired")
    assert again.status_code == 200
    assert again.json() == {"deleted_count": 0, "deleted_ids": []}


def test_inventory_search_by_active_ingredient(client):
    hits = client.get("/api/inventory", params={"q": "对乙酰氨基酚"}).json()
    names = [item["medicine"]["name"] for item in hits]
    assert any("999感冒灵" in n for n in names)
    assert any("泰诺" in n for n in names)


def test_safety_ddi_rules_list_ordered_high_first(client):
    res = client.get("/api/safety/ddi-rules")
    assert res.status_code == 200
    rules = res.json()
    assert len(rules) == 18

    severities = [r["severity"] for r in rules]
    first_non_high = next(
        (idx for idx, sev in enumerate(severities) if sev != "HIGH"),
        len(severities),
    )
    assert first_non_high > 0
    assert all(sev == "HIGH" for sev in severities[:first_non_high])
    assert all(sev != "HIGH" for sev in severities[first_non_high:])

    for rule in rules:
        assert isinstance(rule["id"], int)
        assert rule["ingredient_a"].strip()
        assert rule["ingredient_b"].strip()
        assert rule["reaction_name"].strip()
        assert rule["advice"].strip()


def test_safety_logs_delete_single_and_clear_all(client):
    id_999 = _inventory_id(client, "999感冒灵")
    id_tylenol = _inventory_id(client, "泰诺")
    id_mont = _inventory_id(client, "蒙脱石")

    # Seed two logs
    assert (
        client.post(
            "/api/safety/check-conflict",
            json={"member_id": None, "inventory_item_ids": [id_999, id_tylenol]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/safety/check-conflict",
            json={"member_id": None, "inventory_item_ids": [id_mont]},
        ).status_code
        == 200
    )

    logs = client.get("/api/safety/logs", params={"limit": 10}).json()
    assert len(logs) >= 2
    target_id = logs[0]["id"]

    # Delete single existing -> 204; repeat -> 404
    assert client.delete(f"/api/safety/logs/{target_id}").status_code == 204
    assert client.delete(f"/api/safety/logs/{target_id}").status_code == 404
    assert client.delete("/api/safety/logs/999999").status_code == 404

    remaining_before_clear = client.get("/api/safety/logs", params={"limit": 100}).json()
    assert len(remaining_before_clear) >= 1

    # Clear all logs
    cleared = client.delete("/api/safety/logs")
    assert cleared.status_code == 200
    assert cleared.json()["deleted_count"] == len(remaining_before_clear)
    assert client.get("/api/safety/logs", params={"limit": 10}).json() == []


def test_medicines_ingredient_search_and_detail(client):
    res = client.get("/api/medicines", params={"q": "对乙酰氨基酚"})
    assert res.status_code == 200
    meds = res.json()
    names = [m["name"] for m in meds]
    assert any("999感冒灵" in n for n in names)
    assert any("泰诺" in n for n in names)
    assert any("白加黑" in n for n in names)

    # Pharmacological category search
    nsaids = client.get("/api/medicines", params={"q": "NSAIDs"}).json()
    nsaid_names = [m["name"] for m in nsaids]
    assert any("布洛芬" in n for n in nsaid_names)

    # Single medicine detail + 404
    med_id = meds[0]["id"]
    detail = client.get(f"/api/medicines/{med_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == med_id
    assert detail.json()["name"] == meds[0]["name"]
    assert client.get("/api/medicines/999999").status_code == 404


def test_symptom_recommend_synonym_expansion(client):
    # 拉肚子 -> 腹泻 (蒙脱石散 recommended, 藿香正气水 expired filtered_out)
    r_diarrhea = client.get("/api/safety/recommend", params={"symptom": "拉肚子"})
    assert r_diarrhea.status_code == 200
    d_body = r_diarrhea.json()
    rec_names = [x["medicine"]["name"] for x in d_body["recommended"]]
    filt_names = [x["inventory_item"]["medicine"]["name"] for x in d_body["filtered_out"]]
    assert any("蒙脱石散" in n for n in rec_names)
    assert any("藿香正气水" in n for n in filt_names)

    # 嗓子痛 -> 咽痛 / 咽炎 / 扁桃体炎 (999感冒灵 / 头孢克肟)
    r_throat = client.get("/api/safety/recommend", params={"symptom": "嗓子痛"})
    assert r_throat.status_code == 200
    t_body = r_throat.json()
    t_names = [x["medicine"]["name"] for x in t_body["recommended"]]
    assert any("999感冒灵" in n or "头孢克肟" in n for n in t_names)

    # 发热 -> 发烧 (999感冒灵 / 泰诺 / 布洛芬 etc.)
    r_fever = client.get("/api/safety/recommend", params={"symptom": "发热"})
    assert r_fever.status_code == 200
    f_body = r_fever.json()
    f_names = [x["medicine"]["name"] for x in f_body["recommended"]]
    assert any("999感冒灵" in n for n in f_names)
    assert any("布洛芬" in n for n in f_names)


def test_ddi_layer_uses_batched_query(db_session):
    """Verify Layer 2 DDI lookup runs at most 1 SQL query on ddi_rules even with all 9 items."""
    item_ids = [row[0] for row in db_session.query(InventoryItem.id).all()]
    assert len(item_ids) == 9

    ddi_sql_count = 0

    def _count_ddi_queries(_conn, _cursor, statement, _params, _ctx, _executemany):
        nonlocal ddi_sql_count
        if "ddi_rules" in statement.lower():
            ddi_sql_count += 1

    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", _count_ddi_queries)
    try:
        result = check_conflicts(db_session, member_id=None, inventory_item_ids=item_ids)
    finally:
        event.remove(engine, "before_cursor_execute", _count_ddi_queries)

    assert ddi_sql_count == 1
    assert any(w.layer == "DDI" and "双硫仑" in w.title for w in result.warnings)


def test_member_whitespace_sanitization(client):
    assert client.post("/api/members", json={"name": "   "}).status_code == 422
    created = client.post(
        "/api/members",
        json={
            "name": "  测试成员  ",
            "allergies": [" 青霉素 ", "", "   ", "青霉素", "头孢"],
            "chronic_diseases": [" 高血压 ", "高血压", "  "],
        },
    )
    assert created.status_code == 201
    member = created.json()
    assert member["name"] == "测试成员"
    assert member["allergies"] == ["青霉素", "头孢"]
    assert member["chronic_diseases"] == ["高血压"]
    assert client.put(f"/api/members/{member['id']}", json={"name": "   "}).status_code == 422
    assert client.delete(f"/api/members/{member['id']}").status_code == 204


def test_zero_utcnow_deprecation_warnings(db_session):
    """Creating ORM rows with default timestamps must emit zero utcnow deprecation warnings."""
    med = db_session.query(Medicine).first()
    assert med is not None

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        member = FamilyMember(name="时间戳测试", role="member", age_group="adult")
        item = InventoryItem(
            medicine_id=med.id,
            batch_no="TS01",
            quantity=1,
            unit="盒",
            expiry_date=date.today() + timedelta(days=90),
            location="客厅药箱",
            status="NORMAL",
        )
        log = SafetyCheckLog(
            member_name="时间戳测试",
            checked_medicines=[med.name],
            overall_level="SAFE",
            warning_count=0,
            summary="安全通过",
        )
        db_session.add_all([member, item, log])
        db_session.commit()

    utcnow_warnings = [
        w for w in caught if "utcnow" in str(w.message).lower()
    ]
    assert utcnow_warnings == [], f"Unexpected utcnow deprecation warnings: {utcnow_warnings}"
