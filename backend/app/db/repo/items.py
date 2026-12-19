"""knowledge_item / chunk 的薄封装：语义化方法，内部是可读 SQL。"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime

from app.services.chunker import split as split_chunks

ITEM_COLUMNS = (
    "id", "title", "source_type", "source_url", "raw_content", "content_hash",
    "summary", "key_points", "structured_note", "note_edited", "category",
    "tags", "status", "truncated", "created_at", "updated_at",
    "workspace_id", "kind", "file_id",
)


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def loads(value: str | None):
    if not value:
        return None
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return None


def content_hash(raw_content: str) -> str:
    return hashlib.sha256(raw_content.encode("utf-8")).hexdigest()


def like_pattern(value: str) -> str:
    """把用户输入包成 LIKE 模式串，转义 `%` `_` `\\`。

    调用处的 SQL **必须**写 `LIKE ? ESCAPE '\\'`，否则这里的转义只是普通字符：
    少了它，搜「50%」会命中全库、搜「a_b」会匹配「axb」（工具链里的对账脚本同理）。
    """
    escaped = (
        value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    return f"%{escaped}%"


def row_to_item(row: sqlite3.Row) -> dict:
    item = dict(row)
    item["key_points"] = loads(item.get("key_points")) or []
    item["tags"] = loads(item.get("tags")) or []
    return item


def find_by_hash(conn: sqlite3.Connection, digest: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM knowledge_item WHERE content_hash=? ORDER BY id LIMIT 1", (digest,)
    ).fetchone()


def find_by_url(conn: sqlite3.Connection, url: str) -> sqlite3.Row | None:
    """按 source_url 查已有条目（M2 T2.3 判「该 URL 已入库」用）。

    依赖 schema 里的唯一索引 idx_item_url；粘贴来的条目 source_url 为 NULL，不参与匹配。
    """
    if not url:
        return None
    return conn.execute(
        "SELECT * FROM knowledge_item WHERE source_url=? LIMIT 1", (url,)
    ).fetchone()


def create_item(
    conn: sqlite3.Connection,
    *,
    title: str,
    raw_content: str,
    source_type: str = "text",
    source_url: str | None = None,
    kind: str = "material",
    workspace_id: int | None = None,
    file_id: int | None = None,
) -> tuple[sqlite3.Row, bool]:
    """返回 (条目行, 是否撞哈希)。撞哈希时不新建，返回已有条目。

    先查后插之间有一个窗口：两个请求同时导同一份内容时都会看到"没有"。
    v6 起 `idx_item_hash` 是唯一索引，后到的那条会撞 `IntegrityError` ——
    捕获后回查一次，把它当成正常的"已存在"，而不是把 500 抛给用户。
    """
    digest = content_hash(raw_content)
    existing = find_by_hash(conn, digest)
    if existing is not None:
        return existing, True
    stamp = now_iso()
    try:
        cur = conn.execute(
            """INSERT INTO knowledge_item
               (title, source_type, source_url, raw_content, content_hash, status,
                kind, workspace_id, file_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?)""",
            (title, source_type, source_url, raw_content, digest,
             kind, workspace_id, file_id, stamp, stamp),
        )
    except sqlite3.IntegrityError:
        existing = find_by_hash(conn, digest)
        if existing is None:        # 不是哈希冲突（例如 source_url 撞了），原样上抛
            raise
        return existing, True
    return conn.execute("SELECT * FROM knowledge_item WHERE id=?", (cur.lastrowid,)).fetchone(), False


def rebuild_chunks(
    conn: sqlite3.Connection, item_id: int, text: str, source: str
) -> int:
    """重建某个 source 的 chunk；chunk_fts 只由触发器维护，代码不直接写它。

    raw_content 与 structured_note 共用同一个 chunker，调用方只传 source 标记（M1 §6.10）。
    """
    conn.execute("DELETE FROM chunk WHERE item_id=? AND source=?", (item_id, source))
    pieces = split_chunks(text)
    # executemany 一条语句写完：逐条 execute 时每行都要单独过一次 chunk_fts 触发器，
    # 4000 块的长文档就是 4000 次往返（M9 实测的真样本就在这个量级）。
    conn.executemany(
        "INSERT INTO chunk (item_id, position, content, source) VALUES (?, ?, ?, ?)",
        [(item_id, position, piece, source) for position, piece in enumerate(pieces)],
    )
    return len(pieces)


def count_chunks(conn: sqlite3.Connection, item_id: int, source: str | None = None) -> int:
    if source is None:
        row = conn.execute("SELECT COUNT(*) FROM chunk WHERE item_id=?", (item_id,)).fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) FROM chunk WHERE item_id=? AND source=?", (item_id, source)
        ).fetchone()
    return row[0]


def list_chunks(conn: sqlite3.Connection, item_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, position, content, source FROM chunk WHERE item_id=? ORDER BY source, position",
        (item_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_chunk(conn: sqlite3.Connection, chunk_id: int) -> sqlite3.Row | None:
    """按 id 取一段（问答引用跳页用，T11.2）。带 `item_id` 让调用方核对归属。"""
    return conn.execute(
        "SELECT id, item_id, position, content, source FROM chunk WHERE id=?", (chunk_id,)
    ).fetchone()


def get_item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM knowledge_item WHERE id=?", (item_id,)).fetchone()


def list_items(
    conn: sqlite3.Connection,
    *,
    source_type: str | None = None,
    category: str | None = None,
    status: str | None = None,
    q: str | None = None,
    tag: str | None = None,
    workspace_id: int | str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[sqlite3.Row], int]:
    where, args = [], []
    for column, value in (("source_type", source_type), ("status", status)):
        if value:
            where.append(f"{column}=?")
            args.append(value)
    if category:
        # 分类名按展示名比对（与分类树、状态计数、批量整理同一口径）：
        # 空分类在界面上叫「未分类」，直接 `category=?` 会永远筛不出这些内容。
        where.append("COALESCE(NULLIF(TRIM(category),''),'未分类')=?")
        args.append(category)
    if q:
        where.append("title LIKE ? ESCAPE '\\'")
        args.append(like_pattern(q))
    if tag:
        # tags 是 JSON 数组字符串（数据契约 §3）；非法 JSON 时退化空数组，不让整条查询报错
        where.append(
            "EXISTS (SELECT 1 FROM json_each("
            "CASE WHEN json_valid(knowledge_item.tags) THEN knowledge_item.tags ELSE '[]' END)"
            " WHERE json_each.value = ?)"
        )
        args.append(tag)
    # workspace_id：None = 看全部；"none" = 只看未归类（IS NULL 的哨兵值，不用 0）
    if workspace_id == "none":
        where.append("workspace_id IS NULL")
    elif workspace_id is not None and workspace_id != "":
        where.append("workspace_id=?")
        args.append(workspace_id)
    clause = " WHERE " + " AND ".join(where) if where else ""
    total = conn.execute("SELECT COUNT(*) FROM knowledge_item" + clause, args).fetchone()[0]
    rows = conn.execute(
        "SELECT * FROM knowledge_item" + clause
        + " ORDER BY id DESC LIMIT ? OFFSET ?",
        [*args, page_size, (page - 1) * page_size],
    ).fetchall()
    return rows, total


_UPDATABLE = {"title", "category", "tags", "structured_note", "summary", "key_points",
              "status", "workspace_id"}
# PATCH 语义里 workspace_id=null = 「移出工作区」，不能像其他字段一样被 None 过滤掉
_NULLABLE = {"workspace_id"}


def update_item(conn: sqlite3.Connection, item_id: int, fields: dict) -> sqlite3.Row | None:
    """只更新传入字段。带 structured_note 时置 note_edited=1，不触发重新整理。"""
    fields = {k: v for k, v in fields.items()
              if k in _UPDATABLE and (v is not None or k in _NULLABLE)}
    if not fields:
        return get_item(conn, item_id)
    sets, args = [], []
    for key, value in fields.items():
        sets.append(f"{key}=?")
        args.append(dumps(value) if key in ("tags", "key_points") else value)
    if "structured_note" in fields:
        sets.append("note_edited=1")
    sets.append("updated_at=?")
    args.append(now_iso())
    args.append(item_id)
    conn.execute(f"UPDATE knowledge_item SET {', '.join(sets)} WHERE id=?", args)
    return get_item(conn, item_id)


def delete_item(conn: sqlite3.Connection, item_id: int) -> bool:
    """外键 CASCADE 处理 chunk / question；chunk_fts 由触发器同步。

    `study_session` 没有外键（target_type/target_id 只是弱关联），不显式清就会留孤儿：
    删掉内容后，那条的专注时长仍被仪表盘「本周专注」算进去（2026-11-11 修）。
    """
    conn.execute(
        "DELETE FROM study_session WHERE target_type='item' AND target_id=?", (item_id,)
    )
    cur = conn.execute("DELETE FROM knowledge_item WHERE id=?", (item_id,))
    return cur.rowcount > 0


def _scope_clause(
    category: str | None, tag: str | None, workspace_id: int | str | None = None
) -> tuple[str, list]:
    """左栏「当前筛选」→ WHERE 片段（2026-11-10：计数与批量整理共用一套口径）。

    分类名按展示名比（`COALESCE(NULLIF(TRIM(category),''),'未分类')`），这样和分类树里的
    数字、以及列表筛选（同样按展示名）逐条对得上；标签仍走 json_each，非法 JSON 退化空数组。

    `workspace_id` 与 `list_items` 同一套哨兵：`None` = 不收窄、`"none"` = `IS NULL`
    （T9.9）。三处（状态计数 / 批量整理 / 列表）必须同口径，否则「开始整理 N 条」
    会把别的工区里的内容一起拖走。
    """
    where: list[str] = []
    args: list = []
    if category:
        where.append("COALESCE(NULLIF(TRIM(category),''),'未分类') = ?")
        args.append(category)
    if tag:
        where.append(
            "EXISTS (SELECT 1 FROM json_each("
            "CASE WHEN json_valid(knowledge_item.tags) THEN knowledge_item.tags ELSE '[]' END)"
            " WHERE json_each.value = ?)"
        )
        args.append(tag)
    if workspace_id == "none":
        where.append("workspace_id IS NULL")
    elif workspace_id is not None and workspace_id != "":
        where.append("workspace_id=?")
        args.append(workspace_id)
    return (" WHERE " + " AND ".join(where)) if where else "", args


def category_tree(
    conn: sqlite3.Connection,
    *,
    category: str | None = None,
    tag: str | None = None,
    workspace_id: int | str | None = None,
) -> dict:
    """分类 → 标签两级计数 + 状态计数，供左侧树使用。

    之前前端拿最近 100 条自己聚合，条目破百后计数就偏低（M1 已知限制）。
    这里直接由 SQL 聚合全库，不再有上限，也省掉前端一次全量拉取。

    `category` / `tag` / `workspace_id` **只收窄 `counts`**，分类树本身始终是全库的：树是导航，
    不该因为选中了某一支就把别的分支藏掉。选中分类后左栏状态行显示该分类下的数量，
    与列表、与「开始整理 N 条」三处口径一致。

    工作区同理（T9.9）：选了某个工作区，`counts` 跟着收窄成该工作区的，
    但分类树仍是全库 —— 否则「在这个工作区里还有哪些分类」会被自己藏起来。
    """
    rows = conn.execute(
        """SELECT COALESCE(NULLIF(TRIM(category),''),'未分类') AS name, COUNT(*) AS cnt
           FROM knowledge_item GROUP BY name ORDER BY cnt DESC, name ASC"""
    ).fetchall()
    tag_rows = conn.execute(
        """SELECT COALESCE(NULLIF(TRIM(k.category),''),'未分类') AS cat, j.value AS tag, COUNT(*) AS cnt
           FROM knowledge_item k,
                json_each(CASE WHEN json_valid(k.tags) THEN k.tags ELSE '[]' END) j
           GROUP BY cat, tag ORDER BY cnt DESC, tag ASC"""
    ).fetchall()

    buckets: dict[str, dict] = {
        r["name"]: {"name": r["name"], "count": r["cnt"], "tags": []} for r in rows
    }
    for r in tag_rows:
        bucket = buckets.get(r["cat"])
        if bucket is not None:
            bucket["tags"].append({"name": r["tag"], "count": r["cnt"]})

    clause, scoped = _scope_clause(category, tag, workspace_id)
    counts = conn.execute(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(status='pending'), 0)    AS pending,
                  COALESCE(SUM(status='organizing'), 0) AS organizing
           FROM knowledge_item""" + clause,
        scoped,
    ).fetchone()
    return {
        "categories": list(buckets.values()),
        "counts": {
            "total": counts["total"],
            "pending": counts["pending"],
            "organizing": counts["organizing"],
        },
    }


def replace_raw_content(conn: sqlite3.Connection, item_id: int, raw_content: str) -> None:
    """只替换正文并同步 content_hash，状态回 pending。

    这是 M2 网页采集 `force=true` 的唯一写入口（2026-11-06 裁决：force 只覆盖正文）。
    刻意不走 update_item：那里 `_UPDATABLE` 不含 raw_content，且会误动 note_edited。
    标题/分类/标签/笔记一律不碰，理由是同一次裁决。
    """
    conn.execute(
        """UPDATE knowledge_item SET raw_content=?, content_hash=?, status='pending', updated_at=?
           WHERE id=?""",
        (raw_content, content_hash(raw_content), now_iso(), item_id),
    )


def set_status(conn: sqlite3.Connection, item_id: int, status: str) -> None:
    conn.execute(
        "UPDATE knowledge_item SET status=?, updated_at=? WHERE id=?",
        (status, now_iso(), item_id),
    )


def claim_organize(
    conn: sqlite3.Connection, item_id: int, *, only_pending: bool = False
) -> bool:
    """把条目推进到 `organizing`，**抢到才返回 True**。

    整理任务的派发必须走这里，不要再写「先读 status 判断，再 set_status」：
    那是 check-then-act，两个请求（或批量整理点两次）都读到 pending 时会各派一条任务，
    同一条内容跑两遍模型，费用翻倍、笔记互覆盖。

    条件 UPDATE 是原子的，所以只有一个调用方 rowcount=1。

    - `only_pending=True`：批量整理用。只推 `pending`，已 ready 的不会被它顺手重跑。
    - `only_pending=False`：单条「整理 / 重新整理」用。除正在整理外都放行 ——
      ready 的条目点重新整理要能跑起来。
    """
    if only_pending:
        cur = conn.execute(
            "UPDATE knowledge_item SET status='organizing', updated_at=?"
            " WHERE id=? AND status='pending'",
            (now_iso(), item_id),
        )
    else:
        cur = conn.execute(
            "UPDATE knowledge_item SET status='organizing', updated_at=?"
            " WHERE id=? AND status<>'organizing'",
            (now_iso(), item_id),
        )
    return cur.rowcount == 1


def set_kind(conn: sqlite3.Connection, item_id: int, kind: str) -> None:
    """把内容定性成试卷/图片/资料。

    上传时 `kind` 只能按扩展名推（图片→`image`，其余→`material`），试卷必须等用户在
    复核页确认后才是 `exam`——「一份 PDF」和「一份试卷」不是一回事（执行计划 T9.3 步骤 6）。
    刻意并进 `_UPDATABLE` 而不是走 `update_item`：`kind` 是定性，不是用户随手能改的字段，
    给 PATCH 开口子会让「整理按 kind 分派」失去唯一入口。
    """
    conn.execute(
        "UPDATE knowledge_item SET kind=?, updated_at=? WHERE id=?",
        (kind, now_iso(), item_id),
    )


def list_ids_by_status(
    conn: sqlite3.Connection,
    status: str,
    limit: int = 50,
    *,
    category: str | None = None,
    tag: str | None = None,
    workspace_id: int | str | None = None,
) -> list[int]:
    clause, args = _scope_clause(category, tag, workspace_id)
    if clause:
        clause += " AND status=?"
    else:
        clause = " WHERE status=?"
    rows = conn.execute(
        "SELECT id FROM knowledge_item" + clause + " ORDER BY id LIMIT ?",
        [*args, status, limit],
    ).fetchall()
    return [r["id"] for r in rows]


def save_organize_result(
    conn: sqlite3.Connection,
    item_id: int,
    *,
    category: str,
    tags: list[str],
    summary: str,
    key_points: list[str],
    structured_note: str | None = None,
    truncated: bool,
    title: str | None = None,
    reset_note_edited: bool = False,
) -> None:
    """落整理结果并置 status='ready'。

    刻意不走 update_item：那里会因 structured_note 把 note_edited 置 1，
    但整理是机器行为，不能冒充「用户手改过」（数据契约 §3）。
    反过来，**用户点过确认框的「重新整理」**（`reset_note_edited=True`）要把标记清成 0，
    否则这条内容会永久退出自动整理；自动与批量整理不传它，保护不被静默解除。

    title 由整理 Agent 生成（≤20 字）；传 None 或空串时保留原标题（COALESCE），
    避免模型没给标题时把已有标题清空。

    `structured_note` 三态（T9.11）：
    - `None`  —— **不动这一列**（试卷/图片不写笔记，但已有内容不该被这次整理擦掉）
    - `""`    —— 明确清空（置 NULL）。kind 改成 exam 后旧笔记必须消失，否则学习页里
                 还留着一篇"给试卷写的要点"，正是这张卡要治的污染
    - 其他    —— 正常写入
    """
    sets = [
        "title=COALESCE(NULLIF(?, ''), title)", "category=?", "tags=?", "summary=?",
        "key_points=?", "truncated=?", "status='ready'", "updated_at=?",
    ]
    args: list = [
        title or "", category, dumps(tags), summary, dumps(key_points),
        1 if truncated else 0, now_iso(),
    ]
    if structured_note is not None:
        # NULLIF：空串落成 NULL，和"从没写过笔记"是同一个状态（前端按 falsy 判断）
        sets.append("structured_note=NULLIF(?, '')")
        args.append(structured_note)
        if reset_note_edited:
            # 只有**用户点过确认框的「重新整理」**才走这里：那一刻他同意了覆盖手改内容，
            # 手改的那份笔记随即不存在，标记要跟着归零。
            # 自动整理与批量整理都不能传 True —— 它们没有确认框，
            # 归零会让"用户手改过"这条保护在下一轮采集时凭空失效。
            sets.append("note_edited=0")
    args.append(item_id)
    conn.execute(
        f"UPDATE knowledge_item SET {', '.join(sets)} WHERE id=?", args
    )
