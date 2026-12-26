"""Integration tests for FastAPI REST endpoints."""

from datetime import date, timedelta


def test_health_and_dashboard(client):
    assert client.get("/api/health").status_code == 200
    res = client.get("/api/dashboard/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["total_items"] >= 8
    assert data["member_count"] == 4
    assert data["expiring_count"] >= 1
    assert data["expired_count"] >= 1


def test_barcode_scan_and_ocr_fallback(client):
    # Valid barcode
    hit = client.get("/api/medicines/scan", params={"barcode": "6901234000011"})
    assert hit.status_code == 200
    assert hit.json()["found"] is True
    assert "999感冒灵" in hit.json()["medicine"]["name"]

    # Unknown barcode
    miss = client.get("/api/medicines/scan", params={"barcode": "0000000000000"})
    assert miss.status_code == 200
    assert miss.json()["found"] is False

    # OCR matched hint
    ocr_hit = client.post(
        "/api/medicines/ocr",
        data={"hint_text": "布洛芬缓释胶囊 2027-08-15"},
    )
    assert ocr_hit.status_code == 200
    assert ocr_hit.json()["needs_manual_confirm"] is True
    assert ocr_hit.json()["expiry_date"] == "2027-08-15"
    assert "布洛芬" in ocr_hit.json()["name"]

    # OCR degraded fallback
    ocr_miss = client.post("/api/medicines/ocr", data={"hint_text": "模糊不清图片"})
    assert ocr_miss.status_code == 200
    assert ocr_miss.json()["matched_medicine_id"] is None
    assert ocr_miss.json()["needs_manual_confirm"] is True


def test_inventory_and_member_crud_and_conflict_api(client):
    # Create member
    m_res = client.post(
        "/api/members",
        json={
            "name": "测试孕妈",
            "role": "member",
            "age_group": "pregnant",
            "allergies": [],
            "chronic_diseases": [],
            "notes": "",
        },
    )
    assert m_res.status_code == 201
    member_id = m_res.json()["id"]

    # Create inventory item
    meds = client.get("/api/medicines", params={"q": "999"}).json()
    med_id = meds[0]["id"]
    inv_res = client.post(
        "/api/inventory",
        json={
            "medicine_id": med_id,
            "batch_no": "API01",
            "quantity": 2,
            "unit": "盒",
            "expiry_date": (date.today() + timedelta(days=90)).isoformat(),
            "location": "卧室抽屉",
        },
    )
    assert inv_res.status_code == 201
    inv_id = inv_res.json()["id"]
    assert inv_res.json()["status"] == "NORMAL"

    # Check conflict endpoint
    inv_list = client.get("/api/inventory").json()
    ids = [it["id"] for it in inv_list if "999" in it["medicine"]["name"] or "泰诺" in it["medicine"]["name"]][:2]
    chk = client.post(
        "/api/safety/check-conflict",
        json={"member_id": member_id, "inventory_item_ids": ids},
    )
    assert chk.status_code == 200
    assert chk.json()["overall_level"] == "HIGH"

    # Cleanup
    assert client.delete(f"/api/inventory/{inv_id}").status_code == 204
    assert client.delete(f"/api/members/{member_id}").status_code == 204


def test_dose_summaries_and_safety_logs(client):
    inv_list = client.get("/api/inventory").json()
    id_999 = next(it["id"] for it in inv_list if "999感冒灵" in it["medicine"]["name"])
    id_tylenol = next(it["id"] for it in inv_list if "泰诺" in it["medicine"]["name"])

    chk = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [id_999, id_tylenol]},
    )
    assert chk.status_code == 200
    body = chk.json()
    assert body["overall_level"] == "HIGH"
    doses = body["dose_summaries"]
    apap = next(d for d in doses if d["ingredient_name"] == "对乙酰氨基酚")
    assert apap["total_unit_dose_mg"] == 525.0
    assert apap["is_duplicate"] is True
    assert apap["daily_3x_ratio_pct"] > 70.0

    logs_res = client.get("/api/safety/logs", params={"limit": 5})
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert len(logs) >= 1
    assert logs[0]["overall_level"] == "HIGH"
    assert any("999" in n for n in logs[0]["checked_medicines"])

    summary = client.get("/api/dashboard/summary").json()
    assert summary["high_risk_intercept_count"] >= 1
