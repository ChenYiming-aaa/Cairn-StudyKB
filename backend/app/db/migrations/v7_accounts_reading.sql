-- v6 → v7：可选账号 + 跨设备阅读记录（2026-12-19）
--
-- 只追加新表，不改既有表：不注册、不登录时，知识库 / 检索 / 复习等全部功能与旧版一致。
-- 账号只服务「阅读进度跨设备持久」这一件事；内容数据仍在这台机器的 data.db 里。
-- 与 schema.sql 的 v7 段必须一致（数据契约 §1）。

-- 账号：account 保留用户输入的写法用于展示，account_norm（trim + 小写）负责唯一与登录查找。
-- 密码只存 PBKDF2-HMAC-SHA256 派生值（格式 pbkdf2_sha256$迭代数$盐$哈希），不存明文。
CREATE TABLE IF NOT EXISTS app_user (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  account       TEXT NOT NULL,
  account_norm  TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at    TEXT NOT NULL,
  last_login_at TEXT
);

-- 验证码：只存加盐哈希；按「账号 + 用途」取最新一条，60 秒内不许重发，10 分钟过期，最多试 5 次。
CREATE TABLE IF NOT EXISTS auth_code (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  account_norm TEXT NOT NULL,
  purpose      TEXT NOT NULL DEFAULT 'register',
  code_hash    TEXT NOT NULL,
  expires_at   TEXT NOT NULL,
  attempts     INTEGER NOT NULL DEFAULT 0,
  consumed_at  TEXT,
  created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_auth_code_account
  ON auth_code(account_norm, purpose, created_at DESC);

-- 登录会话：只存令牌的 sha256，原始令牌只在登录/注册响应里给一次；30 天固定到期。
CREATE TABLE IF NOT EXISTS user_session (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id      INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  token_hash   TEXT NOT NULL UNIQUE,
  created_at   TEXT NOT NULL,
  expires_at   TEXT NOT NULL,
  last_seen_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_user_session_user ON user_session(user_id);

-- 阅读记录：每个用户每条内容一行。
--   progress = 读到过的最远比例（合并取 max，不因回翻而倒退）
--   position = 最近一次停下的比例（取 updated_at 较新的那次）
-- updated_at 统一存 UTC ISO（+00:00），列表按 (updated_at DESC, item_id DESC) 游标翻页。
-- 内容被删时级联清掉记录；删账号同理。
CREATE TABLE IF NOT EXISTS reading_progress (
  user_id    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  item_id    INTEGER NOT NULL REFERENCES knowledge_item(id) ON DELETE CASCADE,
  progress   REAL NOT NULL DEFAULT 0,
  position   REAL NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, item_id)
);
CREATE INDEX IF NOT EXISTS idx_reading_progress_user_time
  ON reading_progress(user_id, updated_at DESC, item_id DESC);
