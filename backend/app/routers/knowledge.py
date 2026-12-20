"""条目 CRUD + 切块（T1.7）+ 整理触发（T1.8）。所有端点用同步 def（总纲 §7）。"""
from __future__ import annotations

import json
import logging
import re
import sqlite3
import tempfile
import zipfile
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field, field_validator

from app.db.conn import get_conn
from app.db.repo import files as file_repo
from app.db.repo import items as repo
from app.db.repo import pages as page_repo
from app.db.repo import questions as question_repo
from app.db.repo import workspaces as workspace_repo
from app.errors import ApiError, error_payload
from app.services import dispatch
from app.services import embedder
from app.services import files as file_store
from app.services import ingest_file, mindmap, ocr, pdf_pages
from app.services import extractors
from app.services import llm_route
from app.services import locate as locate_service
from app.services import tasks as task_queue
from app.services import schemas
from app.services.agents import organizer

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])
log = logging.getLogger(__name__)


class CreateBody(BaseModel):
    title: str | None = None
    raw_content: str = Field(min_length=1)
    source_type: Literal["text", "web", "video", "file"] = "text"


class PatchBody(BaseModel):
    # 标题上限 20 个汉字宽（2026-11-06 裁决）：AI 生成与手改同一口径，超长直接 422。
    # 2026-12-05 改为按显示宽度判：`Field(max_length=20)` 数的是字符，
    # 一条 13 个汉字 + 9 个英文字符的正常标题会被判超长
    title: str | None = Field(default=None, min_length=1)
    category: str | None = None
    tags: list[str] | None = None
    structured_note: str | None = None
    # 显式给 null = 移出工作区；不带这个键 = 不改（靠 exclude_unset 区分，见 patch_item）
    workspace_id: int | None = None

    @field_validator("title")
    @classmethod
    def _title_fits(cls, value: str | None) -> str | None:
        if value is not None and schemas.half_width(value) > schemas.TITLE_HALF_UNITS:
            raise ValueError(f"标题最多 {schemas.MAX_TITLE} 个字（英文按半个字算）")
        return value


def _not_found() -> JSONResponse:
    return JSONResponse(status_code=404, content=error_payload("ITEM_NOT_FOUND", "条目不存在"))


LIST_SUMMARY_CHARS = 60


def _list_shape(row: sqlite3.Row) -> dict:
    item = repo.row_to_item(row)
    return {
        "id": item["id"], "title": item["title"],
        # v0.7 列表第二行要一行摘要：详情里本来就有 summary，列表只截前 60 字带出
        # （不改表、不加查询列；空值给空串，前端按「没有摘要」处理）
        "summary": (item.get("summary") or "").strip()[:LIST_SUMMARY_CHARS],
        "source_type": item["source_type"], "category": item["category"],
        "tags": item["tags"], "status": item["status"],
        # T10.5：练习页要分「材料出题」与「按卷练」，列表里就得知道哪条是试卷
        "kind": item.get("kind") or "material",
        # T9.9：列表项要显示「属于哪个工作区」，名字由前端按 id 映射（不多查一次 SQL）
        "workspace_id": item["workspace_id"],
        "created_at": item["created_at"],
    }


def _file_shape(conn: sqlite3.Connection, item_id: int) -> dict | None:
    """详情里的原件信息（T9.3）。一份内容可能有多份原件，这里只给主原件。

    绝对路径不出接口：`stored_path` 是数据目录相对路径，前端要字节流走
    `GET /api/knowledge/{id}/file`（T9.10），自己不拼路径。
    """
    rows = file_repo.list_by_item(conn, item_id)
    if not rows:
        return None
    row = next((r for r in rows if r["role"] == "main"), rows[0])
    return {
        "id": row["id"], "original_name": row["original_name"], "ext": row["ext"],
        "mime": row["mime"], "size": row["size"], "page_count": row["page_count"],
        "has_text_layer": row["has_text_layer"], "ocr_status": row["ocr_status"],
    }


def _detail_shape(row: sqlite3.Row, conn: sqlite3.Connection) -> dict:
    item = repo.row_to_item(row)
    item["chunks"] = repo.list_chunks(conn, item["id"])
    # kind / workspace_id 已在 row_to_item 的列里；原件要单独查一次
    item["file"] = _file_shape(conn, item["id"])
    return item


@router.post("")
def create_item(body: CreateBody) -> JSONResponse:
    first_line = (body.raw_content.strip().splitlines() or ["未命名条目"])[0].strip()
    # 占位标题只用于整理前列表可读；整理后会被 AI 生成的标题覆盖（≤20 字）。
    # 只取前 16 字加省略号：40 字整句会把列表一行占满、详情标题折成两行，失败时也像坏数据
    if body.title:
        title = body.title.strip()
    elif len(first_line) > 16:
        title = first_line[:16].rstrip() + "…"
    else:
        title = first_line or "未命名条目"
    conn = get_conn()
    try:
        with conn:
            row, duplicated = repo.create_item(
                conn, title=title, raw_content=body.raw_content,
                source_type=body.source_type,
            )
            if duplicated:
                chunk_count = repo.count_chunks(conn, row["id"])
            else:
                chunk_count = repo.rebuild_chunks(conn, row["id"], body.raw_content, "raw")
        payload = {
            "id": row["id"], "title": row["title"], "status": row["status"],
            "chunk_count": chunk_count, "duplicated": duplicated,
        }
    finally:
        conn.close()
    # 提交之后再派任务：补向量要读到已落库的 chunk（M3 §6.2）
    embedder.schedule(row["id"])
    # 粘贴进来就整理（2026-11-17）：单条来源自动整理，省掉「再去列表点一下开始整理」。
    # 重复粘贴（duplicated）不排：那条内容多半已经整理过，`organize_if_pending`
    # 也会按状态挡掉，但少发一次请求总是好的。
    if not duplicated:
        task_id = dispatch.organize_if_pending(int(row["id"]))
        if task_id:
            payload["status"] = "organizing"
            payload["organize_task_id"] = task_id
    return JSONResponse(status_code=201, content=payload)


@router.get("")
def list_items(
    source_type: str | None = None,
    category: str | None = None,
    status: str | None = None,
    q: str | None = None,
    tag: str | None = None,
    workspace_id: int | Literal["none"] | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    """`workspace_id="none"` = 只看未归类（契约 §3.1：哨兵值不用 0）。

    `int | Literal["none"]` 让 FastAPI 直接 422 掉 `workspace_id=abc`，
    不需要在函数体里再写一次类型判断。
    """
    conn = get_conn()
    try:
        rows, total = repo.list_items(
            conn, source_type=source_type, category=category, status=status,
            q=q, tag=tag, workspace_id=workspace_id, page=page, page_size=page_size,
        )
        return {"items": [_list_shape(r) for r in rows], "total": total}
    finally:
        conn.close()


@router.get("/categories")
def list_categories(
    category: str | None = None,
    tag: str | None = None,
    workspace_id: int | Literal["none"] | None = None,
) -> dict:
    """分类 / 标签两级计数 + 状态计数（左侧树与「整理全部」的气泡都用它）。

    `category` / `tag` / `workspace_id` 只收窄 `counts`，分类树本身仍是全库
    （树是导航，不该自我截断）。左栏选中筛选后，状态行与「开始整理 N 条」都跟着
    变成当前范围的数量 —— 三处口径必须一致（T9.9 把工作区也接进来）。

    必须注册在 `/{item_id}` 之前，否则 "categories" 会被当成 item_id 解析成 422。
    """
    conn = get_conn()
    try:
        return repo.category_tree(
            conn, category=category, tag=tag, workspace_id=workspace_id
        )
    finally:
        conn.close()


# 文件类内容建好时正文是 `[文件] 原名`，识别/抽取跑完才被 replace_raw_content 覆盖。
# 这段时间里它是 status='pending'，会出现在「待整理」里；点一下就拿着占位正文
# 写出一篇废话笔记（T9.11 的前置闸，2026-11-12 发现）。
PLACEHOLDER_PREFIX = "[文件] "


def _organize_blocked(conn: sqlite3.Connection, row: sqlite3.Row) -> JSONResponse | None:
    """这份内容现在能不能整理；不能就返回 409 的响应体。

    **只有「一个字都还没读出来」才拦**：正文还是占位，或原件的读字状态停在
    `pending` / `running` / `failed` / `none`。
    `partial`（xlsx 超 200 行、超长文本被截）**放行** —— 那是有真实内容但不算全，
    拦掉等于「261 行的 Excel 永远不能整理」，比写出偏窄的摘要更糟；界面上另有「内容不全」提示。
    """
    file = _main_file(conn, int(row["id"]))
    if file is None:
        return None
    body = str(row["raw_content"] or "")
    status = str(file["ocr_status"] or "")
    if body.startswith(PLACEHOLDER_PREFIX) or status in ("pending", "running", "failed", "none"):
        return JSONResponse(
            status_code=409,
            content=error_payload("FILE_NOT_READY", "这个文件还在读字，读完再整理"),
        )
    return None


@router.post("/organize-pending")
def organize_pending(
    limit: int = Query(default=20, ge=1, le=100),
    category: str | None = None,
    tag: str | None = None,
    workspace_id: int | Literal["none"] | None = None,
) -> dict:
    """批量整理 status='pending' 的条目。逐条派发独立任务，返回 item→task 映射。

    `category` / `tag` / `workspace_id` 与列表筛选同一口径：左栏筛着某分类或某个
    工作区时，「开始整理 N 条」整理的就是这 N 条，不是全库的待整理。
    """
    llm_route.require_key("organizer")
    conn = get_conn()
    try:
        item_ids = repo.list_ids_by_status(
            conn, "pending", limit, category=category, tag=tag, workspace_id=workspace_id
        )
        queued: list[dict] = []
        skipped: list[int] = []
        for item_id in item_ids:
            row = repo.get_item(conn, item_id)
            if row is None or _organize_blocked(conn, row) is not None:
                # 还在读字的那几条跳过：不能让一条没读完的把整批挡住
                skipped.append(item_id)
                continue
            with conn:
                claimed = repo.claim_organize(conn, item_id, only_pending=True)
            if not claimed:
                # 刚好被另一路抢走（自动整理、或另一个人点了同一次批量）：
                # 跳过而不是再派一条，否则同一条内容会跑两遍模型、两遍结果互相覆盖
                skipped.append(item_id)
                continue
            queued.append({
                "item_id": item_id,
                "task_id": task_queue.submit("organize", organizer.run, {"item_id": item_id}),
            })
        return {"items": queued, "total": len(queued), "skipped": skipped}
    finally:
        conn.close()


# ── 批量删除 / 批量下载（2026-12-10）────────────────────────
# 声明位置必须在这两个端点之前：`/bulk/...` 会被 `/{item_id}/...` 先匹配掉
# （item_id 是 int，"bulk" 转不过去 → 422），放在后面等于没注册。
class BulkIdsBody(BaseModel):
    ids: list[int] = Field(default_factory=list)


def _delete_one(conn: sqlite3.Connection, item_id: int) -> bool:
    """库里删一行 + 盘上清原件与页图；返回是否真删掉。

    单条与批量共用：页图按 file_id 建目录，删内容前先把 file_id 拿到
    （级联删完就查不到了）。文件清理放在事务之后 —— 事务回滚了不能把盘上的东西删了。
    """
    file_ids = [int(r["id"]) for r in file_repo.list_by_item(conn, item_id)]
    with conn:
        deleted = repo.delete_item(conn, item_id)
    if not deleted:
        return False
    file_store.purge_item(item_id)
    for file_id in file_ids:
        pdf_pages.purge_file(file_id)
    return True


@router.post("/bulk/delete")
def bulk_delete(body: BulkIdsBody | None = None) -> dict:
    """按 id 批量删。不存在的 id 只记进 `missing`，不当失败 —— 另一处删过了也算删掉。

    不做「全成功或全失败」：一条失败就整批回滚，用户点第二次还是一样卡在那一条。
    请求体可以不带（`ids` 缺省就是空）：那样该回「没有选中任何内容」，
    而不是 FastAPI 那条英文的 422 —— 它会被前端原样摆到用户面前。
    """
    ids = [int(x) for x in (body.ids if body else [])][:500]
    if not ids:
        raise ApiError("EMPTY_SELECTION", "没有选中任何内容")
    deleted: list[int] = []
    missing: list[int] = []
    conn = get_conn()
    try:
        for item_id in ids:
            if _delete_one(conn, item_id):
                deleted.append(item_id)
            else:
                missing.append(item_id)
    finally:
        conn.close()
    return {"deleted": deleted, "missing": missing, "total": len(deleted)}


# 文件名里不能出现的字符：Windows 那九个 + 控制字符。换行也要挡，
# zip 的 arcname 里带换行会让解压出来的名字多一行。
_BAD_NAME = re.compile(r'[\\/:*?"<>|\x00-\x1f\x7f]')


def _safe_name(name: str, fallback: str) -> str:
    cleaned = _BAD_NAME.sub("_", str(name or "")).strip().strip(".")
    # 100 是解压端的心理上限：再长 Windows 资源管理器会报「文件名过长」
    return cleaned[:100] or fallback


def _item_markdown(item: dict) -> str:
    """没有原件的内容导成一篇 Markdown（原始文件不存在时的替身）。

    顺序照「一篇文章该有的读法」：标题 → 出处 → 摘要 → 要点 → 笔记 → 原文。
    只写库里真有的段落，空段整段不出现（不留 `## 要点` 下面一片空白）。
    """
    lines = [f"# {item.get('title') or '未命名'}", ""]
    meta = []
    if item.get("source_url"):
        meta.append(f"- 来源：{item['source_url']}")
    if item.get("category"):
        meta.append(f"- 分类：{item['category']}")
    if item.get("tags"):
        meta.append("- 标签：" + "、".join(item["tags"]))
    if item.get("created_at"):
        meta.append(f"- 收录：{str(item['created_at'])[:10]}")
    if meta:
        lines += meta + [""]
    if (item.get("summary") or "").strip():
        lines += ["## 摘要", "", item["summary"].strip(), ""]
    points = item.get("key_points") or []
    if points:
        lines += ["## 要点", ""] + [f"{i}. {p}" for i, p in enumerate(points, 1)] + [""]
    note = (item.get("structured_note") or "").strip()
    if note:
        lines += ["## 笔记", "", note, ""]
    raw = (item.get("raw_content") or "").strip()
    if raw:
        lines += ["## 原文", "", raw, ""]
    return "\n".join(lines).rstrip() + "\n"


@router.get("/bulk/file")
def bulk_file(ids: str = Query(description="逗号分隔的条目 id")):
    """把选中的几条打包成一个 zip。

    - 有原件的：放原件，用原名（已压缩过的格式直存，不再压一遍浪费时间）
    - 没有原件的（贴进来的网页/视频/纯文本）：导成同名 `.md`
    - 另外附一份 `来源链接.txt`：条目里存的网址全列进去，粘到别处还能回到原处
    """
    wanted: list[int] = []
    for raw in str(ids or "").split(","):
        raw = raw.strip()
        if raw.isdigit():
            wanted.append(int(raw))
    wanted = wanted[:200]  # 一次最多 200 条：再多就不是「挑几条」，该整库备份
    if not wanted:
        raise ApiError("EMPTY_SELECTION", "没有选中任何内容")

    conn = get_conn()
    try:
        entries: list[tuple[dict, sqlite3.Row | None]] = []
        for item_id in wanted:
            row = repo.get_item(conn, item_id)
            if row is None:
                continue  # 另一处已经删了：跳过，别让整包失败
            entries.append((repo.row_to_item(row), _main_file(conn, item_id)))
    finally:
        conn.close()
    if not entries:
        raise ApiError("NOT_FOUND", "选中的内容都不在了", status=404)

    # 大文件不能整包进内存：32 MB 之后自动落到临时文件（进程退出即消失）
    spool = tempfile.SpooledTemporaryFile(max_size=32 * 1024 * 1024)
    used: set[str] = set()
    links: list[str] = []

    def claim(name: str) -> str:
        """同名加 (2)(3)：zip 里两个同名条目解压时会互相覆盖，只剩后一个"""
        base, dot, ext = name.rpartition(".")
        if not dot:
            base, ext = name, ""
        candidate, n = name, 1
        while candidate in used:
            n += 1
            # `dot` 要留着：rpartition 把点切下去了，不拼回来就成了「重名测试 (2)md」
            candidate = f"{base} ({n}){dot}{ext}"
        used.add(candidate)
        return candidate

    with zipfile.ZipFile(spool, "w") as zf:
        for item, main in entries:
            label = item.get("title") or f"item-{item['id']}"
            if main is not None:
                path = file_store.abs_path(str(main["stored_path"] or ""))
                if path.is_file():
                    zf.write(
                        path,
                        claim(_safe_name(main["original_name"] or path.name, f"item-{item['id']}")),
                        compress_type=zipfile.ZIP_STORED,
                    )
                    if item.get("source_url"):
                        links.append(f"{label}\t{item['source_url']}")
                    continue
                # 记了原件但盘上没有了：退回导 Markdown，别在包里留一个坏条目
                log.warning("item %s 的原件不在了，导出为 Markdown", item["id"])
            zf.writestr(
                claim(_safe_name(label, f"item-{item['id']}") + ".md"),
                _item_markdown(item).encode("utf-8"),
                compress_type=zipfile.ZIP_DEFLATED,
            )
            if item.get("source_url"):
                links.append(f"{label}\t{item['source_url']}")

        if links:
            zf.writestr(
                "来源链接.txt",
                ("标题\t链接\n" + "\n".join(links) + "\n").encode("utf-8"),
                compress_type=zipfile.ZIP_DEFLATED,
            )

    size = spool.tell()
    spool.seek(0)
    filename = f"知识库-{len(entries)}条.zip"

    def stream():
        try:
            while True:
                chunk = spool.read(256 * 1024)
                if not chunk:
                    break
                yield chunk
        finally:
            spool.close()

    return StreamingResponse(
        stream(),
        media_type="application/zip",
        headers={
            # 文件名是中文：走 RFC 5987 的 filename*，别指望 ascii 的 filename
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
            "Content-Length": str(size),
            "Cache-Control": "no-store",
        },
    )


@router.post("/{item_id}/organize")
def organize_item(item_id: int):
    """触发整理，返回 task_id（202）；同一时刻只允许一个整理任务在同一条目上跑。"""
    llm_route.require_key("organizer")
    conn = get_conn()
    try:
        row = repo.get_item(conn, item_id)
        if row is None:
            return _not_found()
        if row["status"] == "organizing":
            return JSONResponse(
                status_code=409,
                content=error_payload("ITEM_BUSY", "该条目正在整理中，请等待完成"),
            )
        blocked = _organize_blocked(conn, row)
        if blocked is not None:
            # 正文还是占位就整理 = 拿 `[文件] 原名` 写摘要，既浪费模型又污染学习页
            return blocked
        with conn:
            claimed = repo.claim_organize(conn, item_id)
        if not claimed:
            # 上面那次读 status 只是快速挡一次；真正的抢占在条件 UPDATE 里做，
            # 两个请求同时进来时只有一个 rowcount=1，另一个走这里
            return JSONResponse(
                status_code=409,
                content=error_payload("ITEM_BUSY", "该条目正在整理中，请等待完成"),
            )
        task_id = task_queue.submit(
            "organize", organizer.run,
            # overwrite_note：界面在 note_edited=1 时弹过一次确认框，用户点了继续 ——
            # 这次整理完成后把手改标记清掉，让之后的采集恢复自动整理
            {"item_id": item_id, "overwrite_note": bool(row["note_edited"])},
        )
        return JSONResponse(status_code=202, content={"task_id": task_id})
    finally:
        conn.close()


@router.get("/{item_id}/mindmap")
def get_mindmap(
    item_id: int,
    theme: str = "paper",
    mode: Literal["light", "dark"] = "light",
):
    """T3.7：现场从 structured_note 生成 SVG（ADR-019 不落库、不缓存）。

    `theme` 传主题 id（paper / notes / chestnut / docs / study / teal），配色按该主题派生；
    也兼容老契约 `theme=light|dark`（直接当明暗处理）。`mode` 只在传主题 id 时生效。

    `no-store` 是刻意的：笔记一改导图必须立刻变，浏览器缓存会直接违背这条 DoD。
    """
    conn = get_conn()
    try:
        row = repo.get_item(conn, item_id)
        if row is None:
            return _not_found()
        svg = mindmap.render_item_svg(
            row["title"], row["structured_note"], repo.loads(row["key_points"]) or [], theme, mode
        )
        return Response(
            content=svg,
            media_type="image/svg+xml; charset=utf-8",
            headers={"Cache-Control": "no-store"},
        )
    finally:
        conn.close()


@router.get("/{item_id}/questions")
def get_item_questions(item_id: int):
    """这条内容下已有的题（「做已有题」入口，方案 §3.2）。

    交卷之后只剩错题本（只有答错的）和复习队列（只有到期的），「我做过的那批题」没有去处；
    这里把该内容的题一次给全，形状与按卷练（`GET /api/quiz/paper/{id}`）一致，
    前端可以直接喂给同一个答题组件。

    **没有题不是错误**：回 `questions: []` + `total: 0`，前端据此不渲染入口。
    真回 404 的话，练习页每次选中一条没出过题的内容都要处理一次异常。
    """
    conn = get_conn()
    try:
        row = repo.get_item(conn, item_id)
        if row is None:
            return _not_found()
        questions = question_repo.list_for_item(conn, item_id)
    finally:
        conn.close()
    return {
        "item_id": item_id,
        "title": row["title"],
        "kind": row["kind"],
        "total": len(questions),
        # payload 兜底成 {}：与按卷练同一形状，前端不必判断字段在不在
        "questions": [{**q, "payload": q.get("payload") or {}} for q in questions],
    }


@router.get("/{item_id}")
def get_item(item_id: int):
    conn = get_conn()
    try:
        row = repo.get_item(conn, item_id)
        if row is None:
            return _not_found()
        return _detail_shape(row, conn)
    finally:
        conn.close()


@router.patch("/{item_id}")
def patch_item(item_id: int, body: PatchBody):
    conn = get_conn()
    try:
        with conn:
            if repo.get_item(conn, item_id) is None:
                return _not_found()
            fields = body.model_dump(exclude_unset=True)
            # workspace_id 显式给 null 是合法的「移出工作区」，只校验非空值是否存在
            target = fields.get("workspace_id")
            if target is not None and workspace_repo.get(conn, target) is None:
                raise ApiError("WORKSPACE_NOT_FOUND", "工作区不存在，可能已经被删了", status=404)
            row = repo.update_item(conn, item_id, fields)
            if fields.get("structured_note") is not None:
                # 数据契约 §6 / M1 §6.9：删 source='note' 的 chunk 后用同一 chunker 重建
                repo.rebuild_chunks(conn, item_id, fields["structured_note"], "note")
            note_chunk_count = repo.count_chunks(conn, item_id, "note")
        result = {
            "id": row["id"], "updated_at": row["updated_at"],
            "note_edited": row["note_edited"], "note_chunk_count": note_chunk_count,
            "workspace_id": row["workspace_id"],
        }
    finally:
        conn.close()
    if body.structured_note is not None:
        # 笔记改写会重建 note chunk，向量必须跟着补，否则问答引用的还是旧文本
        embedder.schedule(item_id)
    return result


@router.delete("/{item_id}")
def delete_item(item_id: int):
    conn = get_conn()
    try:
        # 删内容连带删原件：item_file 行由外键 CASCADE，盘上的目录得自己清（T9.3 / T9.6）
        # 与批量删除共用 _delete_one，两条路径不会各删一半
        if not _delete_one(conn, item_id):
            return _not_found()
    finally:
        conn.close()
    return {"id": item_id, "deleted": True}


# ── 识别链路（T9.6）──────────────────────────────────────
def _main_file(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row | None:
    rows = file_repo.list_by_item(conn, item_id)
    if not rows:
        return None
    return next((r for r in rows if r["role"] == "main"), rows[0])


def _file_not_found(message: str) -> JSONResponse:
    return JSONResponse(status_code=404, content=error_payload("FILE_NOT_FOUND", message))


def _ocr_progress(conn: sqlite3.Connection, file: sqlite3.Row) -> dict:
    """进度全部从库里推：`item_page` 有行就是这一页处理完了（空页也算）。

    没有单独一张"识别任务"表 —— 状态只有 `item_file.ocr_status` 加页数，
    这样进程被杀也不会丢进度，重启后天然是「已完成 12/30」。
    """
    rows = page_repo.list_by_file(conn, int(file["id"]))
    total = int(file["page_count"] or 0)
    have = {int(r["page_no"]) for r in rows}
    return {
        "status": file["ocr_status"] or "none",
        "done_pages": len(rows),
        "total_pages": total,
        # 没落库的页就是没识别成功的页（整页失败不写行，见 services/ingest_file.py）
        "failed_pages": [n for n in range(1, total + 1) if n not in have],
    }


@router.get("/{item_id}/ocr")
def get_ocr_progress(item_id: int):
    conn = get_conn()
    try:
        if repo.get_item(conn, item_id) is None:
            return _not_found()
        file = _main_file(conn, item_id)
        if file is None:
            return _not_found()
        return _ocr_progress(conn, file)
    finally:
        conn.close()


class OcrBody(BaseModel):
    # 给了 pages 就只重跑这几页（失败重试 / 认错了再跑一次）；不给就是整份
    pages: list[int] | None = None


@router.post("/{item_id}/ocr")
def start_ocr(item_id: int, body: OcrBody | None = None):
    """202 + task_id。读字是后台任务：上传/重读都不许同步等（契约 §3.1）。

    这个端点的语义是**「把这份原件重新读一遍」**，两条路都接受：
    PDF/图片重新识别（可点名页号），docx/pptx/xlsx/txt 重新抽取（整份，没有页号概念）。
    只回 409 不给路的话，"抽取失败"就没有任何重试入口 —— 用户只能删了重传。
    """
    conn = get_conn()
    try:
        if repo.get_item(conn, item_id) is None:
            return _not_found()
        file = _main_file(conn, item_id)
        if file is None:
            return _file_not_found("这条内容没有原件，没什么可读的")
        ext = str(file["ext"] or "").lower()
        is_ocr = ext in ingest_file.OCR_EXT
        if not is_ocr and extractors.for_ext(ext) is None:
            return JSONResponse(
                status_code=409,
                content=error_payload("OCR_NOT_APPLICABLE",
                                      "这个格式没有可用的读取方式"),
            )
        if is_ocr and ocr.available() == "none":
            return JSONResponse(status_code=409, content=error_payload(**ocr.missing_hint()))
        if (file["ocr_status"] or "") == "running":
            return JSONResponse(
                status_code=409,
                content=error_payload("OCR_RUNNING", "这份文件正在读，等它跑完再试"),
            )

        # body 可能是 None：「整份重读一次」的调用方（界面上的「重读」）没有请求体可发。
        # 签名早就写了 `OcrBody | None = None`，这里必须真的容忍 None ——
        # 之前直接 body.pages，点一次「重读」就是 500（2026-11-16 实机踩到）。
        pages = [n for n in ((body.pages if body else None) or []) if n >= 1] if is_ocr else []
        total = int(file["page_count"] or 0)
        if pages and total and max(pages) > total:
            raise ApiError("OCR_PAGE_OUT_OF_RANGE",
                           f"这份文件只有 {total} 页", status=422)

        # 先落 running 再派任务：中间的毫秒级窗口里第二个请求不该又派一份
        with conn:
            file_repo.set_ocr_status(conn, int(file["id"]), "running")
        task_type = dispatch.TASK_OCR_PAGES if is_ocr else dispatch.TASK_EXTRACT_TEXT
        payload = {"file_id": int(file["id"])}
        if is_ocr:
            payload["pages"] = pages or None
        task_id = dispatch.submit(task_type, payload)
        return JSONResponse(status_code=202, content={"task_id": task_id})
    finally:
        conn.close()


def _page_image_url(item_id: int, page_no: int) -> str:
    return f"/api/knowledge/{item_id}/file?page={page_no}"


def _page_html(file_id: int, page_no: int) -> str | None:
    """docx 的版式 HTML（抽取时净化后落盘，T9.7）。抽取不出 HTML 的格式返回 None。

    读盘而不是入库：HTML 只服务原文页签，几十 KB 一条，进库只会撑大 SQLite。
    盘上没这份文件（老数据 / 写盘失败）也只是少一层版式，文字仍在，不算错误。
    """
    path = pdf_pages.file_dir(file_id) / f"{page_no:04d}.html"
    try:
        return path.read_text(encoding="utf-8") if path.is_file() else None
    except OSError as exc:
        log.warning("第 %s 页的版式读不出来（%s）", page_no, exc)
        return None


def _line_conf(raw: str | None) -> list[float] | None:
    """`line_conf` 是 JSON 数组文本；坏数据当没有（标黄是锦上添花，不该让详情 500）。"""
    if not raw:
        return None
    try:
        values = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(values, list):
        return None
    out = [float(v) for v in values if isinstance(v, (int, float))]
    return out or None


@router.get("/{item_id}/pages/{n}")
def get_page(item_id: int, n: int):
    """第 n 页的文字与页图**必须同一次返回**（"认错也看得出来"的保障，数据契约 §6）。"""
    if n < 1:
        raise ApiError("PAGE_NOT_FOUND", "页码从 1 开始", status=404)
    conn = get_conn()
    try:
        if repo.get_item(conn, item_id) is None:
            return _not_found()
        file = _main_file(conn, item_id)
        if file is None:
            return _file_not_found("这条内容没有原件")
        row = page_repo.get(conn, int(file["id"]), n)
        if row is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("PAGE_NOT_FOUND", f"第 {n} 页还没识别出来"),
            )
        return {
            "page_no": n,
            # 校对过的页给别人看的应是校对结果，否则「接受改动」之后原文页签
            # 还是错的字（`page_text()` 早就是这个口径，这里漏了一处）
            "text": row["text_reviewed"] or row["text"] or "",
            "source": row["source"],
            "avg_conf": row["avg_conf"],
            # 抽取来的页（docx/pptx/xlsx/txt）没有页图：给 null，别给一个必然 404 的地址
            "image_url": _page_image_url(item_id, n) if row["image_path"] else None,
            # 行级置信度与 text 逐行对齐；抽取页为 null（没有"认字"这一步）
            "line_conf": _line_conf(row["line_conf"]),
            # docx 的版式 HTML（已过 bleach），原文页签直接 v-html
            "html": _page_html(int(file["id"]), n) if row["source"] == "extract" else None,
        }
    finally:
        conn.close()


@router.get("/{item_id}/locate")
def locate_chunk(item_id: int, chunk_id: int = Query(ge=1), q: str | None = Query(default=None, max_length=200)):
    """这段文字落在第几页第几行（T11.2）。问答点引用 → 原文页签直接翻到那一页并标黄。

    `q` 是**用户真正在找的那几个字**（检索页会带上搜索词）：一个 chunk 常跨好几页，
    只按整段起点落页会把人带到第一页，而他点的是第三页那句话上的结果。

    **落不到页不是错误**：chunk 被重新整理删掉、或这页文字还没读出来，都返回
    `{"page_no": null}`。跳转失败最多是"停在第一页"，弹一个红条只会打断阅读。

    只对**有原件**的内容有意义；没有原件的（粘贴来的文本）走原来的纯文本定位。
    """
    conn = get_conn()
    try:
        if repo.get_item(conn, item_id) is None:
            return _not_found()
        chunk = repo.get_chunk(conn, chunk_id)
        if chunk is None or int(chunk["item_id"]) != item_id:
            return {"page_no": None, "line_from": None, "line_to": None, "matched": ""}
        file = _main_file(conn, item_id)
        if file is None:
            return {"page_no": None, "line_from": None, "line_to": None, "matched": ""}
        rows = page_repo.list_by_file(conn, int(file["id"]))
        pages = [
            (int(row["page_no"]), row["text_reviewed"] or row["text"] or "")
            for row in rows
        ]
        hit = locate_service.locate(str(chunk["content"] or ""), pages, hint=q)
        if hit is None:
            return {"page_no": None, "line_from": None, "line_to": None, "matched": ""}
        return hit
    finally:
        conn.close()


@router.get("/{item_id}/file")
def get_file(item_id: int, page: int | None = Query(default=None, ge=1)):
    """原件字节流（`inline`）；带 `page` 时返回该页页图。

    页图与原件共用一个端点：前端要的是"能显示的图片地址"，多一个端点只是让
    `pages/{n}` 的 `image_url` 指向一个已登记的路径（T9.6）。
    """
    conn = get_conn()
    try:
        if repo.get_item(conn, item_id) is None:
            return _not_found()
        file = _main_file(conn, item_id)
        if file is None:
            return _file_not_found("这条内容没有原件")
        file_id = int(file["id"])

        if page is None:
            path = file_store.abs_path(str(file["stored_path"] or ""))
            if not path.is_file():
                return _file_not_found("原件在盘上找不到了，重新上传一次")
            name = quote(str(file["original_name"] or path.name))
            return FileResponse(
                path, media_type=file["mime"] or "application/octet-stream",
                headers={"Content-Disposition": f"inline; filename*=UTF-8''{name}"},
            )

        row = page_repo.get(conn, file_id, page)
        if row is None or not row["image_path"]:
            return JSONResponse(
                status_code=404,
                content=error_payload("PAGE_NOT_FOUND", f"第 {page} 页还没有页图"),
            )
        image = pdf_pages.abs_path(str(row["image_path"]))
        if not image.is_file():
            return JSONResponse(
                status_code=404,
                content=error_payload("PAGE_NOT_FOUND", f"第 {page} 页的页图不在了，重新识别一次"),
            )
        return FileResponse(image, media_type="image/jpeg")
    finally:
        conn.close()


# 只认「内容哈希 + 位图后缀」：这条正则就是防目录穿越的那道门，
# 名字里出现 `/`、`..`、中文都在第一行被挡掉，不会拼进路径。
_ASSET_NAME = re.compile(r"[0-9a-f]{8,32}\.(?:png|jpe?g|gif|webp|bmp)")


@router.get("/{item_id}/assets/{name}")
def get_asset(item_id: int, name: str):
    """docx 内嵌图片（T11.3）：HTML 里只存地址，字节从这里出来。

    **不进库、不 base64**：一份带图讲义几十张图，进库会把 SQLite 撑大，
    base64 还会让每张图按 4/3 膨胀。盘上按内容哈希命名，同一张校徽只占一份。
    """
    if not _ASSET_NAME.fullmatch(name):
        return JSONResponse(
            status_code=404, content=error_payload("ASSET_NOT_FOUND", "这张图不在")
        )
    conn = get_conn()
    try:
        if repo.get_item(conn, item_id) is None:
            return _not_found()
        file = _main_file(conn, item_id)
        if file is None:
            return _file_not_found("这条内容没有原件")
        file_id = int(file["id"])
    finally:
        conn.close()

    path = pdf_pages.file_dir(file_id) / "assets" / name
    if not path.is_file():
        # 老内容（T11.3 之前读的）没有这份文件：重新读一遍就会补上
        return JSONResponse(
            status_code=404, content=error_payload("ASSET_NOT_FOUND", "这张图还在不在，重新读一遍这份文件")
        )
    return FileResponse(
        path, media_type=file_store.mime_of(name.rsplit(".", 1)[-1]),
        # 名字是内容哈希：同一张图永远不会变，可以放心长缓存
        headers={"Cache-Control": "private, max-age=604800"},
    )
