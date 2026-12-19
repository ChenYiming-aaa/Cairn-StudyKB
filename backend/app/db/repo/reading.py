"""阅读记录（v7，2026-12-19）：每个用户每条内容一行。

合并规则（跨设备同步的核心，见 `docs/dev/阅读记录与账户-v0.9.md` §2）：
- `progress` 取两边较大值：读到过的最远处不因换设备或回翻而倒退；
- `position` 与 `updated_at` 取 `updated_at` 较新的那一边：继续读从最近停下的地方开始。
"""
from __future__ import annotations

import sqlite3

DONE_THRESHOLD = 0.98


def get_record(conn: sqlite3.Connection, user_id: int, item_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM reading_progress WHERE user_id=? AND item_id=?",
        (user_id, item_id),
    ).fetchone()


def merge_record(
    conn: sqlite3.Connection,
    user_id: int,
    item_id: int,
    *,
    progress: float,
    position: float,
    updated_at: str,
) -> dict:
    """把一次上报合并进已有记录，返回合并后的四元组。

    合并写成**一条 UPSERT**（不先读再写）：两台设备同时上报时不会互相覆盖 ——
    progress 走 MAX，position 只在 incoming 的 updated_at 不早于已有记录时才替换，
    updated_at 走 MAX。时间是统一格式的 UTC ISO，字符串比较与时间先后一致。
    """
    progress = round(progress, 4)
    position = round(position, 4)
    conn.execute(
        """INSERT INTO reading_progress (user_id, item_id, progress, position, updated_at)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(user_id, item_id) DO UPDATE SET
             progress = MAX(reading_progress.progress, excluded.progress),
             position = CASE WHEN excluded.updated_at >= reading_progress.updated_at
                             THEN excluded.position ELSE reading_progress.position END,
             updated_at = MAX(reading_progress.updated_at, excluded.updated_at)""",
        (user_id, item_id, progress, position, updated_at),
    )
    row = get_record(conn, user_id, item_id)
    return {
        "item_id": item_id,
        "progress": round(float(row["progress"]), 4),
        "position": round(float(row["position"]), 4),
        "updated_at": str(row["updated_at"]),
    }


def list_records(
    conn: sqlite3.Connection,
    user_id: int,
    *,
    limit: int,
    cursor: tuple[str, int] | None = None,
) -> list[sqlite3.Row]:
    """按 (updated_at DESC, item_id DESC) 游标翻页；多取一条由调用方判 has_more。"""
    sql = [
        """SELECT rp.item_id, rp.progress, rp.position, rp.updated_at,
                  k.title, k.category, k.source_type
           FROM reading_progress rp
           JOIN knowledge_item k ON k.id = rp.item_id
           WHERE rp.user_id = ?"""
    ]
    args: list = [user_id]
    if cursor is not None:
        sql.append("AND (rp.updated_at < ? OR (rp.updated_at = ? AND rp.item_id < ?))")
        args.extend([cursor[0], cursor[0], cursor[1]])
    sql.append("ORDER BY rp.updated_at DESC, rp.item_id DESC LIMIT ?")
    args.append(limit)
    return conn.execute(" ".join(sql), args).fetchall()


def count_records(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute(
        """SELECT COUNT(*) FROM reading_progress rp
           JOIN knowledge_item k ON k.id = rp.item_id
           WHERE rp.user_id=?""",
        (user_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def record_public(row: sqlite3.Row) -> dict:
    progress = max(0.0, min(1.0, float(row["progress"] or 0)))
    position = max(0.0, min(1.0, float(row["position"] or 0)))
    return {
        "item_id": int(row["item_id"]),
        "title": row["title"],
        "category": row["category"],
        "source_type": row["source_type"],
        "progress": round(progress, 4),
        "position": round(position, 4),
        "percent": int(round(progress * 100)),
        "completed": progress >= DONE_THRESHOLD,
        "updated_at": row["updated_at"],
    }
