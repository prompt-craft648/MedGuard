# MedGuard — 家庭药箱“防过期与成分冲突”智能管理系统

一款基于 **FastAPI + SQLite (WAL) + Vue 3 + shadcn-vue + Tailwind CSS v4** 的轻量级家庭用药安全管理 Web 应用（**v2.2**）。全面适配电脑端与手机端浏览器，支持浅色 / 深邃暗黑 / 跟随系统三态主题、标准 / 适老大字 / 超大字号（`20px` + `44px` 触控热区）、看板全链路聚光定位跳转、系统偏好设置抽屉与 CSV 表格导出、`⌘K` 全局药品快搜、真实摄像头扫码与拍照 OCR 草稿录入、四阶确定性多药冲突引擎与按症状避坑找药。

## 界面预览

| 桌面端浅色看板（SVG 健康圆环 + 单色克制 KPI） | 桌面端深邃暗黑模式 |
| :---: | :---: |
| ![Dashboard Light](docs/images/01-dashboard.png) | ![Dashboard Dark](docs/images/11-dark-mode.png) |

| 四阶冲突检测与 6px 日极量监测 | 18 条 DDI 配伍禁忌侧滑知识库 |
| :---: | :---: |
| ![Conflict Check](docs/images/04-conflict-high.png) | ![DDI Drawer](docs/images/13-ddi-drawer.png) |

| `⌘K` 全局 50 药快搜面板 | 手机端 390px 响应式看板与毛玻璃底栏 |
| :---: | :---: |
| ![Command Palette](docs/images/12-cmdk-search.png) | ![Mobile UI](docs/images/10-mobile-ui.png) |

## 核心特性

- **四阶确定性安全规则引擎**（毫秒级响应、零大模型幻觉、100% 可解释可测试）
  - **第 0 层｜效期与库存拦截**：`EXPIRED`（≤0 天，含今日到期已失效）高危禁用、`EXPIRING`（1～30 天）临期预警、`USED_UP`（0 盒）自动标空；一键服药扣减采用条件 SQL 原子更新，过期药禁止服药（`400`）、零库存防超扣（`409`）
  - **第 1 层｜同成分叠加 + 动态日极量监测**：同药多批次自动合并提醒并去重，跨药品命中 ≥2 种同成分即报 `HIGH`（如 999感冒灵 + 泰诺均含对乙酰氨基酚）；按说明书推断每日频次并结合年龄段动态折算日极量（儿童 50%、老人 75%），超 `100%` 自动触发高危预警并以 `6px` 进度条直观呈现
  - **第 2 层｜配伍禁忌（DDI）**：单次批量 SQL 对称检索 18 条高可信规则（如头孢/甲硝唑 + 乙醇 → 双硫仑样反应、布洛芬 + 阿司匹林 → 胃出血风险叠加），并提供侧滑抽屉检索
  - **第 3 层｜个体人群禁忌与交叉过敏加固**：支持过敏史同类别名与交叉过敏精确映射（青霉素类、头孢菌素类、含乙醇制剂、NSAIDs 等，避免误报）、年龄段/特殊人群禁忌及 12 类慢病同义词匹配；未选成员时显式标记 `member_layer_skipped` 并在免责声明前置提示
- **现代前端架构、偏好设置与无障碍体验（`shadcn-vue` + Tailwind CSS v4）**
  - **系统偏好设置抽屉与清单导出**：内置浅/深/跟随系统三态主题、标准（16px）/ 大字（18.5px）/ 超大（20px）三级字号、聚光高亮与减弱动效开关、默认成员/常用位置/默认入库入口及 **UTF-8 CSV 家庭药箱清单导出**
  - **看板全链路聚光定位与卡片快捷筛选**：点击看板临期/过期指标卡、预警行、状态图例或存放位置标签均可自动跳转至库存页并触发按状态分色聚光高亮后平滑淡回正常；卡片直显用法用量，点击有效成分或存放位置可一键筛选全药箱
  - **路由懒加载与 WAI-ARIA 无障碍**：5 页路由懒加载、`zxing-wasm` 离线 WASM 独立按需分包，零大包警告；Dialog / Sheet 支持焦点回退与 `Esc` 关闭，大字/超大模式严格落实 `44px` 最小触控热区
  - 支持 **`⌘K` / `Ctrl+K` 全局命令面板**、实时引擎耗时指示（`X-Process-Time-Ms`）；手机端（`≤768px`）自动切换顶栏抽屉 + 毛玻璃 5 栏底栏 + 2×2 卡片
- **真实摄像头扫码 & 拍照 OCR 草稿加固**
  - 集成离线打包的 `zxing-wasm`（ZXing-C++ WebAssembly）+ 原生 `BarcodeDetector` 双引擎（后置主摄连续对焦、1.5×/2× 变焦、补光、90° 竖码与「上传条码照片识别」），命中后进入两步渐进式临床确认界面与快捷效期填报
  - 内置 `@vitejs/plugin-basic-ssl` 局域网 HTTPS，同一 Wi-Fi / 热点下手机浏览器可直接调起后置摄像头扫码与拍照
  - OCR 采用全目录最长匹配算法并识别多药歧义候选（`ambiguous_candidates`）、标注未校验/过期日期风险，强制触发人工核对后再入库
- **按症状智能避坑找药**
  - 内置 **16 组中文口语同义词**（如“拉肚子”→腹泻、“嗓子痛”→咽痛、“发热”→发烧），按药品去重、自动剔除已过期与成员禁忌药，并支持一键直通多药冲突检测（单药进入时自动筛出药箱内冲突药品并支持一键加入联合复检）
- **严谨契约、知识库与自动化测试保障**
  - 后端提供 **21 个业务 REST 接口 + `/api/health`**，实施严格枚举校验、更新防 `null` 覆盖及局域网私有网段 CORS 白名单策略
  - 首次启动幂等写入 **50 种家庭常备药、37 种标准有效成分、18 条 DDI 禁忌规则** 及 4 位示例成员
  - 覆盖 **52 条 `pytest` 自动化用例**（0 失败、0 SQLAlchemy 弃用警告）

## 技术栈

- **后端**：Python 3.13 + FastAPI + SQLAlchemy 2.1 + SQLite WAL（`GZipMiddleware` + `X-Process-Time-Ms`）
- **前端**：Vue 3 + Vite 6 + **Tailwind CSS v4 + shadcn-vue (Reka UI) + Lucide + vue-sonner** + Axios + Vue Router（懒加载）+ `zxing-wasm`（离线按需分包）+ `@vitejs/plugin-basic-ssl`
- **测试**：pytest（52/52）+ httpx（FastAPI TestClient）

## 快速启动（Windows）

双击根目录下的 **`启动系统.bat`** 即可自动检查依赖、拉起前后端服务、打印手机扫码局域网 HTTPS 地址，并打开浏览器访问 **`https://localhost:5173`**；使用完毕后双击 **`停止系统.bat`** 释放端口。

### 手动启动（Windows PowerShell）

```powershell
# 1. 启动后端（端口 8000）
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# 2. 启动前端（端口 5173，HTTPS + 局域网）
cd frontend
npm.cmd run dev

# 3. 运行自动化测试（52/52）
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## 文档索引

- [数据库与表结构说明](docs/01-数据库与表结构说明.md) · [数据库建表 SQL](docs/01-数据库设计.sql)
- [前后端 API 接口契约](docs/02-前后端API接口契约.md)
- [四阶确定性药物冲突检测引擎设计](docs/03-三层药物冲突检测引擎设计.md)

## 免责声明

本系统仅作家庭药品库存管理与用药安全辅助预警，不替代执业医师或药师的临床诊断与用药指导，实际用药请务必遵医嘱并核对药品说明书。
