# MedGuard — 家庭药箱“防过期与成分冲突”智能管理系统

一款基于 **FastAPI + SQLite (WAL) + Vue 3 + shadcn-vue + Tailwind CSS v4** 的轻量级家庭用药安全管理 Web 应用。全面适配电脑端与手机端浏览器，支持浅色 / 深邃暗黑双主题、适老化大字模式、`⌘K` 全局药品快搜、真实摄像头扫码与拍照 OCR 草稿录入、四阶确定性多药冲突引擎与按症状避坑找药。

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
  - **第 0 层｜效期拦截**：`EXPIRED`（≤0 天）高危禁用、`EXPIRING`（1～30 天）临期预警、`USED_UP`（0 盒）自动标空
  - **第 1 层｜同成分叠加 + 日极量监测**：不同商品名映射至标准有效成分，命中 ≥2 种即触发过量预警（如 999感冒灵 + 泰诺均含对乙酰氨基酚，单份累计 525mg），并以 `6px` 进度条展示按一日 3 次估算占成人日极量百分比
  - **第 2 层｜配伍禁忌（DDI）**：单次批量 SQL 对称检索 18 条高可信规则（如头孢/甲硝唑 + 乙醇 → 双硫仑样反应、布洛芬 + 阿司匹林 → 胃出血风险叠加），并提供侧滑抽屉检索
  - **第 3 层｜个体人群禁忌**：结合家庭成员过敏史（支持同类前缀如“头孢”“青霉素”）、年龄段与慢病史精准拦截
- **消费级现代前端（`shadcn-vue` + Tailwind CSS v4）**
  - 零传统后台模板感，支持 **浅色 / 暗黑双模式**、**适老化大字模式（18.5px）**、**`⌘K` / `Ctrl+K` 全局命令面板**与实时引擎耗时指示（`X-Process-Time-Ms`）
  - 手机端（`≤768px`）自动切换顶栏抽屉 + 毛玻璃 5 栏底栏 + 2×2 卡片
- **真实摄像头扫码 & 拍照 OCR 草稿**
  - 集成 `html5-qrcode` + 原生 `BarcodeDetector` + 正反镜像高对比度「截图强力识别」+「上传条码照片识别」
  - 内置 `@vitejs/plugin-basic-ssl` 局域网 HTTPS，同一 Wi-Fi / 热点下手机浏览器可直接调起后置摄像头扫码与拍照
  - OCR 草稿强制触发人工核对提示条，防误识污染库存；支持一键「服药 -1」与预览式批量清理过期药
- **按症状智能避坑找药**
  - 内置 **16 组中文口语同义词**（如“拉肚子”→腹泻、“嗓子痛”→咽痛、“发热”→发烧），自动剔除已过期与成员禁忌药，并支持一键直通多药冲突检测
- **开箱即用知识库与测试保障**
  - 首次启动幂等写入 **50 种家庭常备药、37 种标准有效成分、18 条 DDI 禁忌规则** 及 4 位示例成员
  - 覆盖 **36 条 `pytest` 后端自动化用例**（效期边界、冲突阳/阴性、异常校验、WAL/GZip、同义词与留痕清理）

## 技术栈

- **后端**：Python 3.13 + FastAPI + SQLAlchemy 2.1 + SQLite WAL（`GZipMiddleware` + `X-Process-Time-Ms`）
- **前端**：Vue 3 + Vite 6 + **Tailwind CSS v4 + shadcn-vue (Reka UI) + Lucide + vue-sonner** + Axios + Vue Router + `html5-qrcode` + `@vitejs/plugin-basic-ssl`
- **测试**：pytest + httpx（FastAPI TestClient）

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

# 3. 运行自动化测试（36/36）
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## 免责声明

本系统仅作家庭药品库存管理与用药安全辅助预警，不替代执业医师或药师的临床诊断与用药指导，实际用药请务必遵医嘱并核对药品说明书。
