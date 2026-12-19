-- Cairn 全量表结构（T1.3）
-- 唯一真相：docs/contracts/数据契约.md §2。代码落地后以本文件为准。
-- 注意：PRAGMA journal_mode / foreign_keys 不在本文件，由 db/migrate.py 与 db/conn.py 处理
--        （foreign_keys 是连接级，必须每个连接都开；WAL 只在建库时设一次）。
-- 注意：依赖可选扩展 sqlite-vec 的 chunk_vec 单独放 schema_vec.sql，见数据契约 §1 例外。

-- ── 知识条目 ────────────────────────────────────────────
CREATE TABLE knowledge_item (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  title           TEXT    NOT NULL,
  source_type     TEXT    NOT NULL,   -- text | web | video | file
  source_url      TEXT,
  raw_content     TEXT    NOT NULL,
  content_hash    TEXT    NOT NULL,   -- sha256(raw_content)，用于去重
  summary         TEXT,
  key_points      TEXT,               -- JSON 数组字符串
  structured_note TEXT,               -- Markdown，用户可编辑
  note_edited     INTEGER NOT NULL DEFAULT 0,
  category        TEXT,
  tags            TEXT,               -- JSON 数组字符串
  status          TEXT    NOT NULL DEFAULT 'pending',
                  -- pending | organizing | ready | failed
  truncated       INTEGER NOT NULL DEFAULT 0,
  created_at      TEXT    NOT NULL,
  updated_at      TEXT    NOT NULL,
  -- v4（M9）：老库升级走 migrations/v4_files_workspace.sql，两处 DDL 必须一致
  workspace_id    INTEGER REFERENCES workspace(id) ON DELETE SET NULL,
  kind            TEXT NOT NULL DEFAULT 'material',
  file_id         INTEGER REFERENCES item_file(id)
);
CREATE UNIQUE INDEX idx_item_url  ON knowledge_item(source_url) WHERE source_url IS NOT NULL;
-- v6：哈希去重靠数据库兜住并发（先查后插之间的窗口会让两条都进库）。
-- 老库升级走 migrations/v6_dedupe_hash.sql，两处 DDL 必须一致。
CREATE UNIQUE INDEX idx_item_hash ON knowledge_item(content_hash);
CREATE INDEX        idx_item_cat  ON knowledge_item(category, status);

-- ── 分块 ────────────────────────────────────────────────
CREATE TABLE chunk (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id  INTEGER NOT NULL REFERENCES knowledge_item(id) ON DELETE CASCADE,
  position INTEGER NOT NULL,
  content  TEXT    NOT NULL,
  source   TEXT    NOT NULL DEFAULT 'raw'   -- raw = 原文切块 | note = 用户笔记切块
);
CREATE INDEX idx_chunk_item ON chunk(item_id, source);

-- ── 全文索引（trigram 是中文可搜的唯一前提）───────────────
CREATE VIRTUAL TABLE chunk_fts USING fts5(
  content, content='chunk', content_rowid='id', tokenize='trigram'
);
CREATE TRIGGER chunk_ai AFTER INSERT ON chunk BEGIN
  INSERT INTO chunk_fts(rowid, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER chunk_ad AFTER DELETE ON chunk BEGIN
  INSERT INTO chunk_fts(chunk_fts, rowid, content) VALUES('delete', old.id, old.content);
END;
CREATE TRIGGER chunk_au AFTER UPDATE ON chunk BEGIN
  INSERT INTO chunk_fts(chunk_fts, rowid, content) VALUES('delete', old.id, old.content);
  INSERT INTO chunk_fts(rowid, content) VALUES (new.id, new.content);
END;

-- ── 异步任务 ────────────────────────────────────────────
CREATE TABLE agent_task (
  id          TEXT PRIMARY KEY,        -- uuid4
  type        TEXT NOT NULL,           -- fetch_url | transcribe_video | organize | index_embed
  status      TEXT NOT NULL,           -- queued | running | done | failed
  progress    INTEGER NOT NULL DEFAULT 0,
  stage       TEXT,
  input_json  TEXT,
  output_json TEXT,
  error_code  TEXT,
  error_msg   TEXT,
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE INDEX idx_task_status ON agent_task(status, created_at);

-- ── HTML 学习页 ─────────────────────────────────────────
CREATE TABLE html_artifact (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  title        TEXT NOT NULL,
  item_ids     TEXT NOT NULL,
  html_content TEXT NOT NULL,
  created_at   TEXT NOT NULL
);

-- ── 题目 ────────────────────────────────────────────────
CREATE TABLE question (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id     INTEGER REFERENCES knowledge_item(id) ON DELETE CASCADE,
  type        TEXT NOT NULL,
  difficulty  TEXT NOT NULL,
  payload     TEXT NOT NULL,
  fingerprint TEXT NOT NULL,
  created_at  TEXT NOT NULL,
  -- v4（M9）：origin 默认 'ai' 即老题目回填值；number 是原卷题号
  origin      TEXT NOT NULL DEFAULT 'ai',
  number      TEXT
);
CREATE UNIQUE INDEX idx_q_fp ON question(fingerprint);

-- ── 作答记录 ────────────────────────────────────────────
CREATE TABLE quiz_attempt (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  question_id INTEGER NOT NULL REFERENCES question(id) ON DELETE CASCADE,
  user_answer TEXT NOT NULL,
  is_correct  INTEGER,
  feedback    TEXT,
  duration_ms INTEGER,
  created_at  TEXT NOT NULL
);
CREATE INDEX idx_attempt_q ON quiz_attempt(question_id, created_at);

-- ── 复习队列 ────────────────────────────────────────────
CREATE TABLE review_item (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  question_id   INTEGER NOT NULL REFERENCES question(id) ON DELETE CASCADE,
  due_at        TEXT NOT NULL,
  interval_days INTEGER NOT NULL DEFAULT 1,
  lapses        INTEGER NOT NULL DEFAULT 0,
  last_result   INTEGER,
  updated_at    TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_review_q   ON review_item(question_id);
CREATE INDEX        idx_review_due ON review_item(due_at);

-- ── 番茄钟 ──────────────────────────────────────────────
CREATE TABLE study_session (
  id               INTEGER PRIMARY KEY AUTOINCREMENT,
  target_type      TEXT,
  target_id        INTEGER,
  start_time       TEXT NOT NULL,
  end_time         TEXT,
  duration_seconds INTEGER NOT NULL DEFAULT 0,
  planned_seconds  INTEGER NOT NULL DEFAULT 1500,
  status           TEXT NOT NULL DEFAULT 'running',
  note             TEXT,
  created_at       TEXT NOT NULL
);
CREATE INDEX idx_session_time ON study_session(start_time);

-- ── LLM 调用日志（reasoning_tokens 见 ADR-022）────────────
-- v3 追加 effort / effort_dropped（S-2）：记**实际发出去**的思考强度，
-- 没发是 NULL（不是 'none'）；被丢弃的原因只有这里查得到，事后推不出来。
-- 老库升级走 app/db/migrations/v3_llm_effort.sql，两处 DDL 必须一致。
CREATE TABLE llm_call_log (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  agent             TEXT NOT NULL,
  model             TEXT NOT NULL,
  prompt_tokens     INTEGER,
  completion_tokens INTEGER,
  reasoning_tokens  INTEGER,
  duration_ms       INTEGER,
  ok                INTEGER NOT NULL,
  error_msg         TEXT,
  effort            TEXT,
  effort_dropped    INTEGER NOT NULL DEFAULT 0,
  created_at        TEXT NOT NULL
);

-- ── 问答历史（T3.12 / v2）────────────────────────────────
-- 老库升级走 app/db/migrations/v2_ask_log.sql，两处 DDL 必须一致：
-- 新建库执行本文件，已有库只补这一段（migrate.py 按 user_version 分派）。
CREATE TABLE ask_log (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  question          TEXT    NOT NULL,
  answer            TEXT    NOT NULL DEFAULT '',
  sources_json      TEXT,             -- JSON 数组，含 content 快照
  match_type        TEXT,             -- fts | like | none
  fallback          TEXT,
  no_result         INTEGER NOT NULL DEFAULT 0,
  error_code        TEXT,
  prompt_tokens     INTEGER,
  completion_tokens INTEGER,
  duration_ms       INTEGER,
  created_at        TEXT    NOT NULL
);
CREATE INDEX idx_ask_time ON ask_log(created_at DESC);

-- ── v4（M9）工作区：一层平级，不嵌套（ADR-032）──────────
-- 同名允许，不做唯一约束；删工作区不删内容（SET NULL）。
CREATE TABLE workspace (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  name        TEXT NOT NULL,
  color       TEXT,
  sort_order  INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE INDEX idx_ws_sort ON workspace(sort_order, id);

-- ── v4（M9）原件元数据（ADR-031：只存相对路径）──────────
CREATE TABLE item_file (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id        INTEGER NOT NULL REFERENCES knowledge_item(id) ON DELETE CASCADE,
  role           TEXT NOT NULL DEFAULT 'main',
  original_name  TEXT,
  ext            TEXT,
  mime           TEXT,
  size           INTEGER,
  sha256         TEXT,
  stored_path    TEXT,
  page_count     INTEGER NOT NULL DEFAULT 0,
  has_text_layer INTEGER NOT NULL DEFAULT 0,
  ocr_status     TEXT NOT NULL DEFAULT 'none'
);
CREATE INDEX idx_file_item ON item_file(item_id);
CREATE INDEX idx_file_hash ON item_file(sha256);

-- ── v4（M9）逐页文本：文字与页图必须同页配对 ────────────
CREATE TABLE item_page (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id       INTEGER NOT NULL REFERENCES knowledge_item(id) ON DELETE CASCADE,
  file_id       INTEGER REFERENCES item_file(id) ON DELETE CASCADE,
  page_no       INTEGER NOT NULL,
  text          TEXT NOT NULL DEFAULT '',
  source        TEXT NOT NULL DEFAULT 'ocr',
  avg_conf      REAL,
  line_conf     TEXT,
  image_path    TEXT,
  text_reviewed TEXT
);
CREATE UNIQUE INDEX idx_page_no   ON item_page(file_id, page_no);
CREATE INDEX        idx_page_item ON item_page(item_id, page_no);

-- ── v7（2026-12-19）可选账号 + 跨设备阅读记录 ──────────────
-- 老库升级走 migrations/v7_accounts_reading.sql，两处 DDL 必须一致（数据契约 §1）。
-- 账号只服务「阅读进度跨设备持久」；不登录时全部功能保持原样。
CREATE TABLE app_user (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  account       TEXT NOT NULL,
  account_norm  TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,        -- pbkdf2_sha256$iters$salt_hex$hash_hex，不存明文
  created_at    TEXT NOT NULL,
  last_login_at TEXT
);
CREATE TABLE auth_code (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  account_norm TEXT NOT NULL,
  purpose      TEXT NOT NULL DEFAULT 'register',
  code_hash    TEXT NOT NULL,         -- 加盐哈希，不存明文验证码
  expires_at   TEXT NOT NULL,
  attempts     INTEGER NOT NULL DEFAULT 0,
  consumed_at  TEXT,
  created_at   TEXT NOT NULL
);
CREATE INDEX idx_auth_code_account ON auth_code(account_norm, purpose, created_at DESC);
CREATE TABLE user_session (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id      INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  token_hash   TEXT NOT NULL UNIQUE,  -- 只存令牌 sha256
  created_at   TEXT NOT NULL,
  expires_at   TEXT NOT NULL,
  last_seen_at TEXT NOT NULL
);
CREATE INDEX idx_user_session_user ON user_session(user_id);
CREATE TABLE reading_progress (
  user_id    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  item_id    INTEGER NOT NULL REFERENCES knowledge_item(id) ON DELETE CASCADE,
  progress   REAL NOT NULL DEFAULT 0,  -- 最远读到 0..1（合并取 max）
  position   REAL NOT NULL DEFAULT 0,  -- 最近一次停下 0..1（取 updated_at 较新者）
  updated_at TEXT NOT NULL,            -- UTC ISO（+00:00）
  PRIMARY KEY (user_id, item_id)
);
CREATE INDEX idx_reading_progress_user_time
  ON reading_progress(user_id, updated_at DESC, item_id DESC);
