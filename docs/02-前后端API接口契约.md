# 前后端 API 接口契约（v2.0 终版）

- **Base URL**：`http://127.0.0.1:8000`（前端 Vite 代理 `/api -> http://127.0.0.1:8000`）
- **交互文档**：启动后端后访问 `http://127.0.0.1:8000/docs`
- **公共响应头**：全部接口返回 `X-Process-Time-Ms`（服务端毫秒级处理耗时，CORS 已暴露供前端顶栏展示引擎延迟）并启用 `GZipMiddleware`（≥500B 自动压缩）

---

## 1. 药箱总览看板
- **GET** `/api/dashboard/summary`
- **响应示例**：
```json
{
  "total_items": 9,
  "normal_count": 6,
  "expiring_count": 2,
  "expired_count": 1,
  "used_up_count": 0,
  "member_count": 4,
  "high_risk_intercept_count": 2,
  "total_catalog_count": 50,
  "total_ddi_rules_count": 18,
  "expiring_7d_count": 0,
  "location_counts": { "客厅药箱": 6, "玄关抽屉": 1, "老人床头柜": 1, "儿童专用层": 1 },
  "alert_items": [ ... ],
  "recent_logs": [ ... ]
}
```

## 2. 家庭成员健康档案
- **GET** `/api/members` — 获取成员列表
- **POST** `/api/members` — 新增成员（`name` 必填且非空白、`role`, `age_group`, `allergies`, `chronic_diseases`, `notes`，自动去重与去空白）
- **PUT** `/api/members/{member_id}` — 更新成员档案
- **DELETE** `/api/members/{member_id}` — 删除成员

## 3. 标准药品库与扫码 / OCR 识别
- **GET** `/api/medicines?q=对乙酰氨基酚` — 搜索标准药品库（支持按商品名、通用名、有效成分及药理分类检索）
- **GET** `/api/medicines/{medicine_id}` — 获取单条标准药品详情（不存在返回 404）
- **GET** `/api/medicines/scan?barcode=6901234000011` — 条形码识别匹配
- **POST** `/api/medicines/ocr` — 拍照 OCR 提取药盒字段（`multipart/form-data`: `file`, `hint_text`）
  - 返回 `OCRDraftOut`（含 `needs_manual_confirm: true`），前端必须弹窗供用户核对后再调用入库接口。

## 4. 家庭药箱库存管理
- **GET** `/api/inventory?status=EXPIRING&q=头孢` — 列表筛选（支持药名、有效成分、分类、批号与存放位置检索，实时计算 `status` 与 `days_left`）
- **POST** `/api/inventory` — 药品入库（`medicine_id`, `expiry_date`, `quantity`, `unit`, `location`, `batch_no`）
- **PUT** `/api/inventory/{item_id}` — 修改数量/效期/位置（数量为 0 自动转为 `USED_UP`）
- **POST** `/api/inventory/{item_id}/consume` — 一键服药扣减 1 份（余量为 0 时返回 `409 Conflict`，扣至 0 自动置为 `USED_UP`）
- **POST** `/api/inventory/batch-clear-expired` — 一键批量清理全部已过期库存记录
- **DELETE** `/api/inventory/{item_id}` — 删除单条库存记录

## 5. 核心安全引擎接口
- **POST** `/api/safety/check-conflict`
  - **请求体**：`{"member_id": 1, "inventory_item_ids": [1, 2]}`
  - **响应体**：`overall_level` (`HIGH`/`MEDIUM`/`SAFE`)、`warnings` 列表（每条含 `layer`、`severity`、`title`、`detail`、`involved_medicines`、`advice`）、`dose_summaries`（各有效成分单份累计 mg 与按一日 3 次估算占成人日极量百分比）及标准免责声明；同时自动写入 `safety_check_logs` 留痕；Layer 2 配伍规则已优化为单次批量 SQL 查询。
- **GET** `/api/safety/ddi-rules`
  - **响应体**：返回知识库内置 18 条 DDI 配伍禁忌规则（按 `HIGH` 优先排序），供前端侧滑抽屉检索查阅。
- **GET** `/api/safety/logs?limit=10`
  - **响应体**：按时间倒序返回最近的安全检测留痕记录列表。
- **DELETE** `/api/safety/logs/{log_id}` — 删除单条检测留痕记录（204 / 404）
- **DELETE** `/api/safety/logs` — 一键清空检测留痕记录（返回 `{"deleted_count": N}`）
- **GET** `/api/safety/recommend?symptom=拉肚子&member_id=3`
  - **响应体**：内置 16 组中文口语症状同义词扩展（如 `拉肚子`→`腹泻`、`嗓子痛`→`咽痛`、`发热`→`发烧`），返回 `recommended`（安全可用药）与 `filtered_out`（已自动拦截的过期或禁忌药及精确原因）。
