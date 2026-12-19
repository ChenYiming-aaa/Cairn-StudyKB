"""账号、验证码与登录会话的薄封装（v7，2026-12-19）。

安全口径（与文档 `docs/dev/阅读记录与账户-v0.9.md` 一致）：
- 密码只存 PBKDF2-HMAC-SHA256 派生值（`pbkdf2_sha256$迭代数$盐$哈希`），永不落明文；
- 验证码只存加盐 sha256（6 位数字，10 分钟过期，60 秒内不许重发，最多试 5 次）；
- 登录令牌是 32 字节随机串，库里只存它的 sha256，泄漏 data.db 也拿不到可用令牌。
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

PBKDF2_ITERATIONS = 600_000


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    """库里统一存 UTC ISO（带 +00:00）：同格式才能直接按字符串比较时间先后。"""
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def hash_password(password: str, *, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, rounds, salt_hex, digest_hex = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        expected = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(rounds)
        )
        return hmac.compare_digest(expected.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def hash_code(code: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.sha256(salt + code.encode("utf-8")).hexdigest()
    return f"{salt.hex()}${digest}"


def verify_code(code: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$")
        actual = hashlib.sha256(bytes.fromhex(salt_hex) + code.encode("utf-8")).hexdigest()
        return hmac.compare_digest(actual, digest_hex)
    except (ValueError, TypeError):
        return False


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def code_expiry(now: datetime, minutes: int = 10) -> datetime:
    return now + timedelta(minutes=minutes)


# ── 用户 ────────────────────────────────────────────────────


def create_user(
    conn: sqlite3.Connection, *, account: str, account_norm: str, password_hash: str, now: str
) -> int:
    cur = conn.execute(
        """INSERT INTO app_user (account, account_norm, password_hash, created_at)
           VALUES (?, ?, ?, ?)""",
        (account, account_norm, password_hash, now),
    )
    return int(cur.lastrowid)


def get_user_by_norm(conn: sqlite3.Connection, account_norm: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM app_user WHERE account_norm=?", (account_norm,)
    ).fetchone()


def get_user(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM app_user WHERE id=?", (user_id,)).fetchone()


def touch_login(conn: sqlite3.Connection, user_id: int, now: str) -> None:
    conn.execute("UPDATE app_user SET last_login_at=? WHERE id=?", (now, user_id))


def user_public(row: sqlite3.Row) -> dict:
    return {
        "id": int(row["id"]),
        "account": row["account"],
        "created_at": row["created_at"],
        "last_login_at": row["last_login_at"],
    }


# ── 验证码 ──────────────────────────────────────────────────


def latest_code(conn: sqlite3.Connection, account_norm: str, purpose: str) -> sqlite3.Row | None:
    """最近一条未消费的验证码（不管过没过期：过期与试错次数都由调用方给出不同提示）。"""
    return conn.execute(
        """SELECT * FROM auth_code
           WHERE account_norm=? AND purpose=? AND consumed_at IS NULL
           ORDER BY id DESC LIMIT 1""",
        (account_norm, purpose),
    ).fetchone()


def insert_code(
    conn: sqlite3.Connection,
    *,
    account_norm: str,
    purpose: str,
    code_hash: str,
    now: str,
    expires_at: str,
) -> int:
    cur = conn.execute(
        """INSERT INTO auth_code (account_norm, purpose, code_hash, expires_at, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (account_norm, purpose, code_hash, expires_at, now),
    )
    return int(cur.lastrowid)


def consume_codes(conn: sqlite3.Connection, account_norm: str, purpose: str, now: str) -> None:
    """新码发出或注册成功时，旧码一律作废（同一时刻只有一条有效）。"""
    conn.execute(
        """UPDATE auth_code SET consumed_at=?
           WHERE account_norm=? AND purpose=? AND consumed_at IS NULL""",
        (now, account_norm, purpose),
    )


def bump_code_attempts(conn: sqlite3.Connection, code_id: int) -> int:
    conn.execute("UPDATE auth_code SET attempts = attempts + 1 WHERE id=?", (code_id,))
    row = conn.execute("SELECT attempts FROM auth_code WHERE id=?", (code_id,)).fetchone()
    return int(row["attempts"]) if row else 0


def mark_code_consumed(conn: sqlite3.Connection, code_id: int, now: str) -> None:
    conn.execute("UPDATE auth_code SET consumed_at=? WHERE id=?", (now, code_id))


# ── 会话 ────────────────────────────────────────────────────


def create_session(
    conn: sqlite3.Connection, *, user_id: int, token_hash: str, now: str, expires_at: str
) -> None:
    conn.execute(
        """INSERT INTO user_session (user_id, token_hash, created_at, expires_at, last_seen_at)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, token_hash, now, expires_at, now),
    )


def find_session(conn: sqlite3.Connection, token_hash: str) -> sqlite3.Row | None:
    return conn.execute(
        """SELECT s.id AS session_id, s.user_id, s.expires_at, s.last_seen_at,
                  u.id AS id, u.account, u.created_at, u.last_login_at
           FROM user_session s JOIN app_user u ON u.id = s.user_id
           WHERE s.token_hash=?""",
        (token_hash,),
    ).fetchone()


def touch_session(conn: sqlite3.Connection, session_id: int, now: str) -> None:
    conn.execute("UPDATE user_session SET last_seen_at=? WHERE id=?", (now, session_id))


def delete_session(conn: sqlite3.Connection, token_hash: str) -> bool:
    cur = conn.execute("DELETE FROM user_session WHERE token_hash=?", (token_hash,))
    return cur.rowcount > 0


def delete_session_by_id(conn: sqlite3.Connection, session_id: int) -> None:
    conn.execute("DELETE FROM user_session WHERE id=?", (session_id,))


def purge_expired(conn: sqlite3.Connection, now: str) -> None:
    """顺手清过期会话与旧验证码（每次发码/登录时调用，不必单独定时任务）。"""
    conn.execute("DELETE FROM user_session WHERE expires_at < ?", (now,))
    conn.execute(
        "DELETE FROM auth_code WHERE consumed_at IS NOT NULL OR expires_at < ?", (now,)
    )
