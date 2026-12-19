"""登录令牌解析：`Authorization: Bearer <token>` → 当前用户。

会话校验只在这里与 `routers/account.py` 共用：令牌原文不入库，只按 sha256 查;
过期会话顺手删掉并回 `AUTH_EXPIRED`，前端据此清掉本地令牌并提示重新登录。
"""
from __future__ import annotations

import sqlite3

from app.db.repo import accounts as repo
from app.errors import ApiError


def bearer_token(authorization: str | None) -> str:
    raw = str(authorization or "").strip()
    if raw.lower().startswith("bearer "):
        return raw[7:].strip()
    return ""


def resolve_session(conn: sqlite3.Connection, authorization: str | None) -> dict:
    """校验通过返回 `{user: row, session_id, expires_at}`；否则抛 401 ApiError。"""
    token = bearer_token(authorization)
    if not token:
        raise ApiError("AUTH_REQUIRED", "登录后再试", status=401)

    now = repo.utc_now()
    stamp = repo.iso(now)
    row = repo.find_session(conn, repo.token_digest(token))
    if row is None:
        raise ApiError("AUTH_REQUIRED", "登录后再试", detail="token invalid", status=401)
    if str(row["expires_at"]) < stamp:
        with conn:
            repo.delete_session_by_id(conn, int(row["session_id"]))
        raise ApiError("AUTH_EXPIRED", "登录已过期，重新登录", status=401)

    with conn:
        repo.touch_session(conn, int(row["session_id"]), stamp)
    return {"user": row, "session_id": int(row["session_id"]), "expires_at": row["expires_at"]}
