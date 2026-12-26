"""Boundary & exception-path tests for the REST layer (API 契约 + 异常分支)."""

from datetime import date, timedelta

from app.seed import init_db_and_seed

BASE_TODAY = date.today()


def _medicine_id(client, keyword: str) -> int:
    meds = client.get("/api/medicines", params={"q": keyword}).json()
    assert meds, f"seed medicine not found: {keyword}"
    return meds[0]["id"]


def _member_id(client, keyword: str) -> int:
    members = client.get("/api/members").json()
    hit = [m for m in members if keyword in m["name"]]
    assert hit, f"seed member not found: {keyword}"
    return hit[0]["id"]


def _inventory_id(client, keyword: str) -> int:
    items = client.get("/api/inventory").json()
    hit = [i for i in items if keyword in i["medicine"]["name"]]
    assert hit, f"seed inventory not found: {keyword}"
    return hit[0]["id"]


def _new_item(client, medicine_id: int, days_offset: int, quantity: int = 1, location: str = "测试抽屉") -> dict:
    res = client.post(
        "/api/inventory",
        json={
            "medicine_id": medicine_id,
            "batch_no": f"B{days_offset}",
            "quantity": quantity,
            "unit": "盒",
            "expiry_date": (BASE_TODAY + timedelta(days=days_offset)).isoformat(),
            "location": location,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


# ---------- 数据与幂等 ----------
def test_seed_dataset_scale_and_idempotency(db_session, client):
    """种子数据规模与 README 一致：50 药 / 37 成分 / 18 DDI / 4 成员 / 9 库存，重复初始化不膨胀。"""
    from app.models import DDIRule, FamilyMember, Ingredient, InventoryItem, Medicine

    counts = (
        db_session.query(Medicine).count(),
        db_session.query(Ingredient).count(),
        db_session.query(DDIRule).count(),
        db_session.query(FamilyMember).count(),
        db_session.query(InventoryItem).count(),
    )
    assert counts == (50, 37, 18, 4, 9)

    init_db_and_seed(db_session)  # 幂等：再次调用不重复写入
    assert (
        db_session.query(Medicine).count(),
        db_session.query(Ingredient).count(),
        db_session.query(DDIRule).count(),
        db_session.query(FamilyMember).count(),
        db_session.query(InventoryItem).count(),
    ) == counts


# ---------- 效期边界 31 / 30 / 1 / 0 / -1 ----------
def test_expiry_boundaries_through_api(client):
    med_id = _medicine_id(client, "999")
    cases = [(31, "NORMAL"), (30, "EXPIRING"), (1, "EXPIRING"), (0, "EXPIRED"), (-1, "EXPIRED")]
    created = []
    for offset, expected in cases:
        item = _new_item(client, med_id, offset)
        created.append(item["id"])
        assert (item["status"], item["days_left"]) == (expected, offset), (offset, item)

    # 列表筛选与实时计算一致，且 31 天项不出现在 EXPIRING 中
    expiring_names = {i["id"] for i in client.get("/api/inventory", params={"status": "EXPIRING"}).json()}
    assert created[0] not in expiring_names  # +31 天
    assert {created[1], created[2]} <= expiring_names  # +30 / +1 天
    expired_ids = {i["id"] for i in client.get("/api/inventory", params={"status": "EXPIRED"}).json()}
    assert {created[3], created[4]} <= expired_ids  # 今天到期 / 已过期 1 天

    for iid in created:
        assert client.delete(f"/api/inventory/{iid}").status_code == 204


# ---------- 库存接口异常分支 ----------
def test_inventory_validation_and_exceptions(client):
    med_id = _medicine_id(client, "蒙脱石")

    # 不存在的药品 → 404
    res = client.post(
        "/api/inventory",
        json={"medicine_id": 99999, "quantity": 1, "expiry_date": "2027-06-01"},
    )
    assert res.status_code == 404

    # 非法日期格式 → 422
    res = client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": 1, "expiry_date": "2027/06/01"},
    )
    assert res.status_code == 422

    # 负数数量 → 422
    res = client.post(
        "/api/inventory",
        json={"medicine_id": med_id, "quantity": -3, "expiry_date": "2027-06-01"},
    )
    assert res.status_code == 422

    # 数量改为 0 → 自动 USED_UP；清空字段仍可部分更新
    item = _new_item(client, med_id, 120, quantity=2)
    upd = client.put(f"/api/inventory/{item['id']}", json={"quantity": 0})
    assert upd.status_code == 200
    assert upd.json()["status"] == "USED_UP"

    # 不存在的记录 → 404
    assert client.put("/api/inventory/99999", json={"quantity": 1}).status_code == 404
    assert client.delete("/api/inventory/99999").status_code == 404
    assert client.delete(f"/api/inventory/{item['id']}").status_code == 204


def test_inventory_filter_by_status_and_keyword(client):
    items = client.get("/api/inventory", params={"status": "EXPIRING", "q": "头孢"}).json()
    assert items and all(i["status"] == "EXPIRING" and "头孢" in i["medicine"]["name"] for i in items)
    # 无匹配关键字返回空列表而非报错
    assert client.get("/api/inventory", params={"q": "不存在的药名XYZ"}).json() == []


# ---------- 冲突检测接口 ----------
def test_check_conflict_request_validation(client):
    # 缺少 inventory_item_ids → 422
    assert client.post("/api/safety/check-conflict", json={"member_id": 1}).status_code == 422
    # 空列表 → 422（不允许空选做“安全”结论）
    assert client.post("/api/safety/check-conflict", json={"inventory_item_ids": []}).status_code == 422
    # 不存在的库存 id → 404（避免错 id 静默返回 SAFE）
    res = client.post("/api/safety/check-conflict", json={"inventory_item_ids": [99999]})
    assert res.status_code == 404
    # 不存在的成员 → 404
    res = client.post("/api/safety/check-conflict", json={"member_id": 99999, "inventory_item_ids": [_inventory_id(client, "蒙脱石")]})
    assert res.status_code == 404


def test_duplicate_ingredient_overdose_detail_and_dedupe(client):
    id_999 = _inventory_id(client, "999感冒灵")
    id_tylenol = _inventory_id(client, "泰诺")
    # 重复传同一 id 只算一次
    res = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [id_999, id_tylenol, id_999, id_tylenol]},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["overall_level"] == "HIGH"
    assert len(data["checked_medicines"]) == 2

    dup = [w for w in data["warnings"] if w["layer"] == "DUPLICATE_INGREDIENT"]
    apap = [w for w in dup if "对乙酰氨基酚" in w["title"]]
    assert apap and "525mg" in apap[0]["detail"]  # 200mg + 325mg 单份叠加
    assert apap[0]["severity"] == "HIGH"
    assert "肝" in apap[0]["detail"]
    assert data["disclaimer"]  # 必须始终带免责声明


def test_ddi_ethanol_and_expired_layers_together(client):
    id_cef = _inventory_id(client, "头孢克肟")
    id_huo = _inventory_id(client, "藿香正气水")
    data = client.post(
        "/api/safety/check-conflict",
        json={"member_id": None, "inventory_item_ids": [id_cef, id_huo]},
    ).json()
    assert data["overall_level"] == "HIGH"
    layers = [w["layer"] for w in data["warnings"]]
    assert "DDI" in layers and "EXPIRY" in layers
    ddi = [w for w in data["warnings"] if w["layer"] == "DDI"][0]
    assert "双硫仑" in ddi["title"] and ddi["severity"] == "HIGH"
    # 同时含 1 条临期(MEDIUM) 与 1 条已过期(HIGH) 的效期告警
    expired = [w for w in data["warnings"] if w["layer"] == "EXPIRY" and "已过期" in w["title"]][0]
    assert expired["severity"] == "HIGH"
    expiring = [w for w in data["warnings"] if w["layer"] == "EXPIRY" and "临近过期" in w["title"]][0]
    assert expiring["severity"] == "MEDIUM"


def test_patient_contraindication_by_allergy_child_and_chronic_disease(client):
    lele = _member_id(client, "乐乐")
    mama = _member_id(client, "妈妈")
    grandpa = _member_id(client, "爷爷")
    id_amox = _inventory_id(client, "阿莫西林")
    id_aspirin = _inventory_id(client, "阿司匹林")
    id_cef = _inventory_id(client, "头孢克肟")

    # 儿童 + 头孢过敏：头孢克肟命中过敏史；阿莫西林属青霉素类不应误报
    res = client.post("/api/safety/check-conflict", json={"member_id": lele, "inventory_item_ids": [id_cef]}).json()
    assert res["overall_level"] == "HIGH"
    assert any(w["layer"] == "PATIENT_CONTRAINDICATION" and "头孢" in w["title"] for w in res["warnings"])
    res_amox = client.post("/api/safety/check-conflict", json={"member_id": lele, "inventory_item_ids": [id_amox]}).json()
    assert not any(w["layer"] == "PATIENT_CONTRAINDICATION" for w in res_amox["warnings"])

    # 成人青霉素过敏 → 同样拦截
    res = client.post("/api/safety/check-conflict", json={"member_id": mama, "inventory_item_ids": [id_amox]}).json()
    assert any(w["layer"] == "PATIENT_CONTRAINDICATION" and "青霉素" in w["title"] for w in res["warnings"])

    # 儿童 + 阿司匹林：年龄组禁忌
    res = client.post("/api/safety/check-conflict", json={"member_id": lele, "inventory_item_ids": [id_aspirin]}).json()
    assert any(w["layer"] == "PATIENT_CONTRAINDICATION" and "儿童" in w["title"] for w in res["warnings"])

    # 爷爷胃溃疡 + 阿司匹林：慢病禁忌
    res = client.post("/api/safety/check-conflict", json={"member_id": grandpa, "inventory_item_ids": [id_aspirin]}).json()
    assert any(w["layer"] == "PATIENT_CONTRAINDICATION" and "胃溃疡" in w["title"] for w in res["warnings"])


def test_safe_and_medium_levels(client):
    id_mont = _inventory_id(client, "蒙脱石")
    # 安全组合 → SAFE，无告警
    safe = client.post("/api/safety/check-conflict", json={"member_id": _member_id(client, "妈妈"), "inventory_item_ids": [id_mont]}).json()
    assert safe["overall_level"] == "SAFE" and safe["warnings"] == []

    # 仅临期（剩 15 天）→ MEDIUM（无 HIGH 告警）
    id_cef = _inventory_id(client, "头孢克肟")
    near = client.post("/api/safety/check-conflict", json={"member_id": None, "inventory_item_ids": [id_cef]}).json()
    assert near["overall_level"] == "MEDIUM"
    assert all(w["severity"] == "MEDIUM" for w in near["warnings"])


# ---------- 按症状找药 ----------
def test_recommend_validation(client):
    # 缺参数 / 空白参数 → 422
    assert client.get("/api/safety/recommend").status_code == 422
    assert client.get("/api/safety/recommend", params={"symptom": "   "}).status_code == 422
    # 不存在的成员 → 404
    assert client.get("/api/safety/recommend", params={"symptom": "腹泻", "member_id": 99999}).status_code == 404


def test_recommend_filters_expired_and_blocks_child_drug(client):
    lele = _member_id(client, "乐乐")
    res = client.get("/api/safety/recommend", params={"symptom": "腹泻", "member_id": lele})
    assert res.status_code == 200
    data = res.json()
    rec_names = [i["medicine"]["name"] for i in data["recommended"]]
    filtered = {f["inventory_item"]["medicine"]["name"]: f["reason"] for f in data["filtered_out"]}
    assert any("蒙脱石散" in n for n in rec_names)
    huo = [n for n in filtered if "藿香正气水" in n]
    assert huo and "过期" in filtered[huo[0]]
    # 返回的推荐项均为未过期状态
    assert all(i["status"] in ("NORMAL", "EXPIRING") for i in data["recommended"])


# ---------- 家庭成员 ----------
def test_member_validation_and_404(client):
    # 空名字 → 422
    assert client.post("/api/members", json={"name": ""}).status_code == 422
    # 更新 / 删除不存在 → 404
    assert client.put("/api/members/99999", json={"notes": "x"}).status_code == 404
    assert client.delete("/api/members/99999").status_code == 404

    created = client.post("/api/members", json={"name": "边界测试成员", "age_group": "child", "allergies": ["青霉素"]})
    assert created.status_code == 201
    mid = created.json()["id"]
    updated = client.put(f"/api/members/{mid}", json={"notes": "已更新"})
    assert updated.status_code == 200 and updated.json()["notes"] == "已更新"
    assert client.delete(f"/api/members/{mid}").status_code == 204
    assert client.delete(f"/api/members/{mid}").status_code == 404


# ---------- 扫码 / OCR ----------
def test_scan_and_ocr_edge_cases(client):
    # 缺 barcode → 422
    assert client.get("/api/medicines/scan").status_code == 422

    # 空 body 调 OCR：不报错，降级草稿并要求人工确认
    res = client.post("/api/medicines/ocr", data={"hint_text": ""})
    assert res.status_code == 200
    body = res.json()
    assert body["needs_manual_confirm"] is True and body["matched_medicine_id"] is None

    # 仅上传文件（文件名含药名）也能匹配，且日期为未来默认值
    up = client.post(
        "/api/medicines/ocr",
        files={"file": ("布洛芬缓释胶囊.jpg", b"\xff\xd8\xff\xe0FAKEJPEG", "image/jpeg")},
    )
    assert up.status_code == 200
    assert up.json()["needs_manual_confirm"] is True
    assert "布洛芬" in up.json()["name"]

    # 药品搜索：症状词也能命中（如“发烧”命中多种感冒退烧药）
    hits = client.get("/api/medicines", params={"q": "发烧"}).json()
    assert len(hits) >= 3
    assert all("发烧" in "".join(m["symptoms"]) or "发烧" in m["name"] for m in hits)


# ---------- 看板统计一致性 ----------
def test_dashboard_counts_consistent(client):
    data = client.get("/api/dashboard/summary").json()
    assert data["total_items"] == (
        data["normal_count"] + data["expiring_count"] + data["expired_count"] + data["used_up_count"]
    )
    assert {a["status"] for a in data["alert_items"]} <= {"EXPIRED", "EXPIRING"}
    lefts = [a["days_left"] for a in data["alert_items"]]
    assert lefts == sorted(lefts)  # 最紧急（已过期最久）排最前
