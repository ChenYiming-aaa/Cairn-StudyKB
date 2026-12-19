"""阅读记录接口（v7，2026-12-19）：按当前登录用户隔离，令牌走 `Authorization: Bearer`。

- `GET /api/me/reading`：记录列表，按最近阅读时间倒序，游标翻页（`cursor` + `next_cursor`），
  前端底部「加载更多...」用 `next_cursor` 取更早的记录；
- `PUT /api/me/reading/{item_id}`：上报一条阅读进度（在线单条合并）；
- `POST /api/me/reading/sync`：登录时把本机攒下的进度批量合并上云，返回合并后的结果。

合并语义见 `db/repo/reading.py`：progress 取 max，position/updated_at 取较新者。
"""
from __future__ import annotations

import base64
import binascii
import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Header, Query
from pydantic import BaseModel, Field

from app.db.conn import get_conn
from app.db.repo import reading as repo
from app.errors import ApiError
from app.services.account_auth import resolve_session

router = APIRouter(prefix="/api/me/reading", tags=["reading"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 50
FUTURE_SKEW = timedelta(minutes=5)


class ReadingBody(BaseModel):
    progress: float = Field(ge=0, le=1)
    position: float | None = Field(default=None, ge=0, le=1)
    updated_at: str | None = None


class SyncItem(BaseModel):
    item_id: int = Field(ge=1)
    progress: float = Field(ge=0, le=1)
    position: float | None = Field(default=None, ge=0, le=1)
    updated_at: str | None = None


class SyncBody(BaseModel):
    items: list[SyncItem] = Field(min_length=1, max_length=200)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _parse_client_time(raw: str | None, field: str) -> datetime:
    """客户端时间：ISO 8601；没带时区按 UTC；比服务器快超过 5 分钟钳到当前。

    钳制是为避免一台设备时钟快几小时，把旧记录永远顶在列表最前面。
    """
    now = _now()
    if raw is None or not str(raw).strip():
        return now
    try:
        dt = datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
    except ValueError:
        raise ApiError(
            "VALIDATION_ERROR", "请求参数不合法，检查后重试",
            detail=f"{field} 不是 ISO 8601 时间", status=422,
        ) from None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc).replace(microsecond=0)
    if dt > now + FUTURE_SKEW:
        dt = now
    return dt


def _encode_cursor(updated_at: str, item_id: int) -> str:
    raw = json.dumps({"u": updated_at, "i": item_id}, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_cursor(raw: str) -> tuple[str, int]:
    try:
        text = raw + "=" * (-len(raw) % 4)
        data = json.loads(base64.urlsafe_b64decode(text.encode("ascii")))
        updated_at = str(data["u"])
        item_id = int(data["i"])
        # 只接受本服务写出的格式：UTC ISO（+00:00），否则字符串比较排序会错
        parsed = datetime.fromisoformat(updated_at)
        if parsed.tzinfo is None:
            raise ValueError("naive time")
        _ = item_id
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, binascii.Error):
        raise ApiError(
            "READING_BAD_CURSOR", "分页游标无效，刷新列表重试", status=422
        ) from None
    return updated_at, item_id


def _ensure_item(conn, item_id: int) -> None:
    row = conn.execute("SELECT 1 FROM knowledge_item WHERE id=?", (item_id,)).fetchone()
    if row is None:
        raise ApiError("ITEM_NOT_FOUND", "内容不存在，可能已经删掉了。刷新列表看看", status=404)


def _merged_payload(merged: dict) -> dict:
    progress = max(0.0, min(1.0, float(merged["progress"])))
    return {
        **merged,
        "progress": round(progress, 4),
        "position": round(max(0.0, min(1.0, float(merged["position"]))), 4),
        "percent": int(round(progress * 100)),
        "completed": progress >= repo.DONE_THRESHOLD,
    }


@router.get("")
def list_reading(
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    cursor: str | None = None,
    authorization: str | None = Header(default=None),
) -> dict:
    conn = get_conn()
    try:
        user_id = int(resolve_session(conn, authorization)["user"]["id"])
        page_cursor = _decode_cursor(cursor) if cursor else None
        rows = repo.list_records(conn, user_id, limit=limit + 1, cursor=page_cursor)
        has_more = len(rows) > limit
        page = rows[:limit]
        items = [repo.record_public(row) for row in page]
        next_cursor = (
            _encode_cursor(items[-1]["updated_at"], items[-1]["item_id"]) if has_more and items else None
        )
        return {
            "items": items,
            "total": repo.count_records(conn, user_id),
            "has_more": has_more,
            "next_cursor": next_cursor,
        }
    finally:
        conn.close()


@router.put("/{item_id}")
def save_reading(
    item_id: int,
    body: ReadingBody,
    authorization: str | None = Header(default=None),
) -> dict:
    conn = get_conn()
    try:
        user_id = int(resolve_session(conn, authorization)["user"]["id"])
        _ensure_item(conn, item_id)
        when = _parse_client_time(body.updated_at, "updated_at")
        progress = float(body.progress)
        position = float(body.position) if body.position is not None else progress
        with conn:
            merged = repo.merge_record(
                conn,
                user_id,
                item_id,
                progress=progress,
                position=position,
                updated_at=when.isoformat(timespec="seconds"),
            )
        return _merged_payload(merged)
    finally:
        conn.close()


@router.post("/sync")
def sync_reading(
    body: SyncBody,
    authorization: str | None = Header(default=None),
) -> dict:
    """登录/恢复联网时把本机进度批量并上去，返回每条合并后的服务端结果。"""
    conn = get_conn()
    try:
        user_id = int(resolve_session(conn, authorization)["user"]["id"])
        merged_items: list[dict] = []
        missing: list[int] = []
        with conn:
            for index, entry in enumerate(body.items):
                if conn.execute(
                    "SELECT 1 FROM knowledge_item WHERE id=?", (entry.item_id,)
                ).fetchone() is None:
                    missing.append(entry.item_id)
                    continue
                when = _parse_client_time(entry.updated_at, f"items[{index}].updated_at")
                progress = float(entry.progress)
                position = float(entry.position) if entry.position is not None else progress
                merged = repo.merge_record(
                    conn,
                    user_id,
                    entry.item_id,
                    progress=progress,
                    position=position,
                    updated_at=when.isoformat(timespec="seconds"),
                )
                merged_items.append(_merged_payload(merged))
        return {
            "items": merged_items,
            "missing": missing,
            "total": repo.count_records(conn, user_id),
        }
    finally:
        conn.close()
