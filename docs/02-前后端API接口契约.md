# 前后端 API 接口契约（v2.1 审计加固终版）

- **接口规模**：后端共提供 **21 个业务 REST 接口（含 `/api/health` 健康检查共 22 个）**，分布于 **17 个 OpenAPI 路径**（5 组业务路由 + 健康检查）。
- **Base URL**：`http://127.0.0.1:8000`（前端 Vite 代理 `/api -> http://127.0.0.1:8000`）
- **交互文档**：启动后端后访问 `http://127.0.0.1:8000/docs`
- **公共响应头与压缩**：全部接口返回 `X-Process-Time-Ms`（服务端毫秒级处理耗时，CORS 已通过 `expose_headers` 暴露供前端顶栏展示引擎延迟）并启用 `GZipMiddleware`（≥500B 自动压缩）。
- **CORS 安全策略（v2.1 加固）**：`allow_credentials=False`，通过 `allow_origin_regex` 严格限制仅允许 `localhost`、`127.0.0.1` 及常见局域网私有网段（`192.168.x.x` / `10.x.x.x` / `172.16-31.x.x`）访问，拒绝通配符 `*` 放开。

---

## 0. 服务健康检查（1 个）
- **GET** `/api/health` — 服务存活探测，返回 `{"status": "ok", "service": "medbox-safety-api"}`

## 1. 药箱总览看板（1 个）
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

## 2. 家庭成员健康档案（4 个）
- **GET** `/api/members` — 获取成员列表
- **POST** `/api/members` — 新增成员（201）
  - **严格校验（v2.1）**：`name` 必填且去空白非空（≤64）；`role` 去空白非空（≤32）；`age_group` 为严格枚举 `Literal["adult", "child", "elder", "pregnant"]`（非法值返回 `422`）；`allergies` 与 `chronic_diseases` 自动去空白去重（上限 30 项，单项 ≤32 字符）；`notes` ≤500 字符。
- **PUT** `/api/members/{member_id}` — 更新成员档案（200 / 404）
  - **防空值覆盖（v2.1）**：对任意非空字段（`name`/`role`/`age_group`/`allergies`/`chronic_diseases`/`notes`）显式传入 `null` 一律拒绝并返回 `422`。
- **DELETE** `/api/members/{member_id}` — 删除成员（204 / 404）

## 3. 标准药品库与扫码 / OCR 识别（4 个）
- **GET** `/api/medicines?q=对乙酰氨基酚` — 搜索标准药品库（支持按商品名、通用名、条码、适用症状、有效成分及药理分类检索）
- **GET** `/api/medicines/{medicine_id}` — 获取单条标准药品详情（200 / 不存在返回 `404`）
- **GET** `/api/medicines/scan?barcode=6901234000011` — 条形码精确匹配（缺 `barcode` 返回 `422`）
- **POST** `/api/medicines/ocr` — 拍照 OCR 提取药盒字段（`multipart/form-data`: `file` 上限 `10MB`，超限返回 `413`；`hint_text` 上限 `500` 字符）
  - **匹配与风控加固（v2.1）**：采用全目录跨度包含最长匹配算法（如“泰诺林”精确命中“泰诺林”，不会误匹配为“泰诺”）；识别到多种候选药时拒绝盲目自动选药，返回 `matched_medicine_id: null` 与 `ambiguous_candidates` 列表；动态置信度（单药精确匹配 `0.85` / 多药歧义 `0.55` / 未匹配 `0.30`）；日期解析区分是否带有“有效期/EXP”标签，新增 `expiry_date_unverified`、`expiry_date_is_past` 字段并在 `note` 中明示核对提示，始终返回 `needs_manual_confirm: true` 供用户人工确认后再入库。

## 4. 家庭药箱库存管理（6 个）
- **GET** `/api/inventory?status=EXPIRING&q=头孢` — 列表筛选（支持药名、通用名、有效成分、分类、批号与存放位置检索，实时计算 `status` 与 `days_left`）
  - **状态校验（v2.1）**：`status` 仅接受 `NORMAL` / `EXPIRING` / `EXPIRED` / `USED_UP`（忽略大小写），传入非法枚举值返回 `422`。
- **POST** `/api/inventory` — 药品入库（201 / 目录不存在 `404`；`medicine_id` 为正 int32、`quantity` 范围 `0..9999`、`expiry_date` 范围 `2000-01-01..2099-12-31`、`unit` 去空白非空 ≤16）
- **PUT** `/api/inventory/{item_id}` — 修改数量/效期/位置（200 / 404；数量为 0 自动转为 `USED_UP`；任意非空字段显式传 `null` 返回 `422`）
- **POST** `/api/inventory/{item_id}/consume` — 一键服药扣减 1 份（200 / 不存在 `404`）
  - **临床与并发加固（v2.1）**：已过期药品拒绝服药扣减并返回 `400 Bad Request`；余量为 0 返回 `409 Conflict`；底层执行条件 SQL 原子扣减（`UPDATE inventory_items SET quantity = quantity - 1 ... WHERE id = :id AND quantity > 0 AND expiry_date > :today`），并发扣减绝不出现负库存，扣至 0 自动置为 `USED_UP`。
- **POST** `/api/inventory/batch-clear-expired` — 一键批量清理全部已过期库存记录（返回 `deleted_count` 与 `deleted_ids`）
- **DELETE** `/api/inventory/{item_id}` — 删除单条库存记录（204 / 404）

## 5. 核心安全引擎接口（6 个）
- **POST** `/api/safety/check-conflict`
  - **请求体**：`{"member_id": 1, "inventory_item_ids": [1, 2]}`（`inventory_item_ids` 必填，长度 `1..50` 且元素为正 int32；不存在的 `member_id` 或库存 ID 返回 `404`）
  - **响应体**：`overall_level` (`HIGH`/`MEDIUM`/`SAFE`)、`member_layer_skipped`（未指定成员时为 `true` 并在 `disclaimer` 前置跳过第 3 层提示）、`checked_medicines`、`warnings`（每条含 `layer`、`severity`、`title`、`detail`、`involved_medicines`、`advice`）、`dose_summaries`（含 `total_unit_dose_mg`、`max_daily_dose_mg`、`adjusted_max_daily_dose_mg`（儿童 50%、老人 75%）、`estimated_doses_per_day`（按说明书推断频次）、`single_dose_ratio_pct`、`daily_3x_ratio_pct`，超 100% 自动触发 `HIGH` 预警）及免责声明；同一药品多批次输出 `MEDIUM` 提醒并按药品去重；Layer 2 采用单次批量 SQL 查询；调用后自动写入 `safety_check_logs` 留痕。
- **GET** `/api/safety/ddi-rules`
  - **响应体**：返回知识库内置 18 条 DDI 配伍禁忌规则（按 `HIGH` 优先排序），供前端侧滑抽屉检索查阅。
- **GET** `/api/safety/logs?limit=10`
  - **响应体**：按时间倒序返回最近的安全检测留痕记录列表（`limit` 范围 `1..100`）。
- **DELETE** `/api/safety/logs/{log_id}` — 删除单条检测留痕记录（204 / 404）
- **DELETE** `/api/safety/logs` — 一键清空检测留痕记录（返回 `{"deleted_count": N}`）
- **GET** `/api/safety/recommend?symptom=拉肚子&member_id=3`
  - **响应体**：`symptom` 去空白非空（否则 `422`），内置 16 组中文口语同义词扩展（如 `拉肚子`→`腹泻`、`嗓子痛`→`咽痛`、`发热`→`发烧`），返回按 `medicine_id` 去重后的 `recommended`（安全可用药）与 `filtered_out`（已自动拦截的过期或禁忌药及精确原因）。
