-- 家庭药箱“防过期与成分冲突”智能管理系统
-- 核心 7 张数据库表 DDL（与 backend/app/models.py 完全一致）

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS family_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(64) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'member',       -- admin / member / care
    age_group VARCHAR(20) NOT NULL DEFAULT 'adult',   -- adult / child / elder / pregnant
    allergies JSON NOT NULL DEFAULT '[]',             -- 过敏史列表
    chronic_diseases JSON NOT NULL DEFAULT '[]',      -- 慢病史列表
    notes TEXT NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS medicines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    barcode VARCHAR(32) NOT NULL UNIQUE,
    approval_number VARCHAR(64) NOT NULL DEFAULT '',
    name VARCHAR(128) NOT NULL,
    generic_name VARCHAR(128) NOT NULL DEFAULT '',
    specification VARCHAR(64) NOT NULL DEFAULT '',
    symptoms JSON NOT NULL DEFAULT '[]',
    dosage_guide TEXT NOT NULL DEFAULT '',
    contraindicated_groups JSON NOT NULL DEFAULT '[]',
    contraindicated_diseases JSON NOT NULL DEFAULT '[]'
);

CREATE INDEX IF NOT EXISTS idx_medicines_barcode ON medicines (barcode);

CREATE TABLE IF NOT EXISTS ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(128) NOT NULL UNIQUE,
    category VARCHAR(64) NOT NULL DEFAULT '',
    max_daily_dose_mg REAL NULL,
    risk_note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS medicine_ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    dose_per_unit_mg REAL NOT NULL DEFAULT 0.0,
    unit_desc VARCHAR(32) NOT NULL DEFAULT '每片',
    FOREIGN KEY (medicine_id) REFERENCES medicines (id) ON DELETE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ddi_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_a_id INTEGER NOT NULL,
    ingredient_b_id INTEGER NOT NULL,
    severity VARCHAR(16) NOT NULL DEFAULT 'HIGH',     -- HIGH / MEDIUM
    reaction_name VARCHAR(128) NOT NULL,
    advice TEXT NOT NULL,
    FOREIGN KEY (ingredient_a_id) REFERENCES ingredients (id) ON DELETE CASCADE,
    FOREIGN KEY (ingredient_b_id) REFERENCES ingredients (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS inventory_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id INTEGER NOT NULL,
    batch_no VARCHAR(64) NOT NULL DEFAULT '',
    quantity INTEGER NOT NULL DEFAULT 1,
    unit VARCHAR(16) NOT NULL DEFAULT '盒',
    expiry_date DATE NOT NULL,
    location VARCHAR(64) NOT NULL DEFAULT '客厅药箱',
    status VARCHAR(16) NOT NULL DEFAULT 'NORMAL',     -- NORMAL / EXPIRING / EXPIRED / USED_UP
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (medicine_id) REFERENCES medicines (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS safety_check_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_name VARCHAR(64) NOT NULL DEFAULT '未指定成员',
    checked_medicines JSON NOT NULL DEFAULT '[]',
    overall_level VARCHAR(16) NOT NULL DEFAULT 'SAFE', -- HIGH / MEDIUM / SAFE
    warning_count INTEGER NOT NULL DEFAULT 0,
    summary TEXT NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
