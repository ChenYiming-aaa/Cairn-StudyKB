"""接口契约回归：v0.7 新界面所需字段 / 筛选 / 错误形状。

不调模型、不联网：整理自动任务由 conftest 的 `CAIRN_NO_AUTO_ORGANIZE=1` 关掉，
问答的 LLM 调用用假流替换（与本仓库 verify_m3/m4 同一做法）。
"""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.db.conn import get_conn
from app.main import app
from app.services.agents import asker


@pytest.fixture(scope="module")
def _ready(data_dir):
    """本模块自己建一次库：不能用 conftest 的 `db` fixture——它每例删文件重建，
    而 WAL keepalive 连接在 Windows 上占着文件（PermissionError）。改为每例清表。"""
    from app.db.migrate import init_db

    init_db(data_dir / "data.db")
    yield


@pytest.fixture()
def client(_ready):
    conn = get_conn()
    try:
        with conn:
            for table in ("knowledge_item", "item_file", "agent_task", "ask_log",
                          "html_artifact", "workspace", "llm_call_log", "study_session"):
                conn.execute(f"DELETE FROM {table}")
    finally:
        conn.close()
    c = TestClient(app)
    try:
        yield c
    finally:
        c.close()


def _create(client: TestClient, title: str, body: str) -> int:
    resp = client.post("/api/knowledge", json={"title": title, "raw_content": body})
    assert resp.status_code == 201, resp.text
    return int(resp.json()["id"])


def _sql(query: str, args: tuple = ()):
    conn = get_conn()
    try:
        with conn:
            return conn.execute(query, args).fetchall()
    finally:
        conn.close()


# ── 列表摘要（v0.7 §5 必做字段）────────────────────────────

def test_list_items_exposes_trimmed_summary_and_empty_string(client: TestClient):
    with_summary = _create(client, "带摘要", "正文一：摘要截断测试。" * 8)
    without_summary = _create(client, "无摘要", "正文二：摘要为空测试。" * 8)

    long_summary = "甲" * 70 + "   "
    _sql("UPDATE knowledge_item SET summary=? WHERE id=?", (long_summary, with_summary))

    listing = client.get("/api/knowledge", params={"page_size": 100}).json()
    by_id = {item["id"]: item for item in listing["items"]}

    assert by_id[with_summary]["summary"] == "甲" * 60
    assert isinstance(by_id[without_summary]["summary"], str)
    assert by_id[without_summary]["summary"] == ""
    # 详情仍然保留完整摘要（列表只截前 60 字，不改库）
    detail = client.get(f"/api/knowledge/{with_summary}").json()
    assert detail["summary"] == long_summary


# ── 分类筛选：展示名「未分类」必须能筛到 NULL / 空串 ─────────

def test_category_filter_matches_display_name_uncategorized(client: TestClient):
    uncategorized = _create(client, "未分类一", "未分类正文一。" * 8)
    empty_category = _create(client, "空分类二", "空分类正文二。" * 8)
    target = _create(client, "有分类", "有分类正文。" * 8)

    assert client.patch(f"/api/knowledge/{empty_category}", json={"category": ""}).status_code == 200
    assert client.patch(f"/api/knowledge/{target}", json={"category": "学习方法"}).status_code == 200

    listed = client.get("/api/knowledge", params={"category": "未分类", "page_size": 100}).json()
    ids = {item["id"] for item in listed["items"]}
    assert listed["total"] == 2
    assert {uncategorized, empty_category} <= ids and target not in ids

    named = client.get("/api/knowledge", params={"category": "学习方法", "page_size": 100}).json()
    assert named["total"] == 1 and named["items"][0]["id"] == target

    # 分类树 / 状态计数与列表筛选同一口径（「未分类」也按展示名聚合）
    tree = client.get("/api/knowledge/categories", params={"category": "未分类"}).json()
    node = next(c for c in tree["categories"] if c["name"] == "未分类")
    assert node["count"] >= 2
    assert tree["counts"]["total"] == 2


# ── 任务中心：状态页签筛选 + offset 分页 ─────────────────────

def test_tasks_status_groups_and_pagination(client: TestClient):
    statuses = ("queued", "running", "done", "failed")
    for i, status in enumerate(statuses):
        _sql(
            """INSERT INTO agent_task
               (id, type, status, progress, input_json, output_json, created_at, updated_at)
               VALUES (?, 'organize', ?, 0, NULL, NULL, ?, ?)""",
            (f"task-{i}", status, f"2026-12-19T10:0{i}:00+08:00", f"2026-12-19T10:0{i}:00+08:00"),
        )

    active = client.get("/api/tasks", params={"status": "active"}).json()
    assert active["total"] == 2
    assert {item["status"] for item in active["items"]} == {"queued", "running"}

    multi = client.get("/api/tasks", params={"status": "done,failed"}).json()
    assert multi["total"] == 2
    assert {item["status"] for item in multi["items"]} == {"done", "failed"}

    failed = client.get("/api/tasks", params={"status": "failed"}).json()
    assert failed["total"] == 1 and failed["items"][0]["id"] == "task-3"

    page = client.get("/api/tasks", params={"limit": 1, "offset": 1}).json()
    assert page["total"] == 4 and len(page["items"]) == 1
    assert page["items"][0]["id"] == "task-2"   # created_at 倒序的第二条

    bad = client.get("/api/tasks", params={"status": "nope"})
    assert bad.status_code == 422
    body = bad.json()
    assert body["error"]["code"] == "TASK_BAD_STATUS"
    assert "active" in body["error"]["detail"]


# ── 问答历史：404 走统一错误形状 ────────────────────────────

def test_ask_history_404_and_delete_use_unified_error(client: TestClient):
    missing = client.get("/api/ask/history/999999")
    assert missing.status_code == 404
    body = missing.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == "ASK_HISTORY_NOT_FOUND"
    assert body["error"]["message"] == "问答记录不存在"

    deleted_missing = client.delete("/api/ask/history/999999")
    assert deleted_missing.status_code == 404
    assert deleted_missing.json()["error"]["code"] == "ASK_HISTORY_NOT_FOUND"

    _sql(
        """INSERT INTO ask_log (question, answer, sources_json, no_result, created_at)
           VALUES (?, ?, ?, 0, ?)""",
        ("番茄工作法是什么", "把注意力留在这一轮。", json.dumps([{"n": 1, "position": 0}], ensure_ascii=False),
         "2026-12-19T10:00:00+08:00"),
    )
    log_id = int(_sql("SELECT id FROM ask_log ORDER BY id DESC LIMIT 1")[0]["id"])
    detail = client.get(f"/api/ask/history/{log_id}")
    assert detail.status_code == 200 and detail.json()["sources"][0]["position"] == 0
    gone = client.delete(f"/api/ask/history/{log_id}")
    assert gone.status_code == 200 and gone.json() == {"deleted": log_id}
    assert client.get(f"/api/ask/history/{log_id}").status_code == 404


# ── 全局错误形状：422 校验与未匹配路由 ──────────────────────

def test_validation_and_http_errors_share_error_envelope(client: TestClient):
    missing_body = client.post("/api/knowledge", json={})
    assert missing_body.status_code == 422
    err = missing_body.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["message"] == "请求参数不合法，检查后重试"
    assert "raw_content" in err["detail"]

    bad_page = client.get("/api/knowledge", params={"page": 0})
    assert bad_page.status_code == 422
    assert bad_page.json()["error"]["code"] == "VALIDATION_ERROR"

    unknown = client.get("/api/not-a-real-endpoint")
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "NOT_FOUND"

    not_allowed = client.delete("/api/health")
    assert not_allowed.status_code == 405
    assert not_allowed.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


# ── 检索与问答来源：position 供证据栏显示「第 N 段」 ────────

def test_search_results_and_ask_sources_include_position(client: TestClient, monkeypatch):
    body = ("番茄工作法的核心原理是把注意力留在当前这一轮。" * 40
            + "\n\n" + ("间隔重复依靠检索而不是重读来加固记忆。" * 40))
    item_id = _create(client, "带多段内容", body)

    detail = client.get(f"/api/knowledge/{item_id}").json()
    positions = {chunk["id"]: chunk["position"] for chunk in detail["chunks"]}
    assert len(positions) >= 2

    found = client.get("/api/search", params={"q": "间隔重复依靠检索", "limit": 20}).json()
    hits = [hit for hit in found["items"] if hit["item_id"] == item_id]
    assert hits, found
    for hit in hits:
        assert hit["position"] == positions[hit["chunk_id"]]

    # 问答 SSE：假 Key 检查 + 假模型流，只验 sources 形状与位置字段
    monkeypatch.setattr("app.routers.ask.llm_route.require_key", lambda *args, **kwargs: None)

    def fake_stream(question, sources, items, usage):
        yield "答案第一句[1]。"

    monkeypatch.setattr(asker, "stream", fake_stream)
    with client.stream("POST", "/api/ask", json={"question": "番茄工作法的核心原理是什么"}) as resp:
        assert resp.status_code == 200
        events = [json.loads(line[6:]) for line in resp.iter_lines()
                  if line.startswith("data: ")]
    sources_event = events[0]
    assert sources_event["type"] == "sources" and sources_event["sources"]
    src = sources_event["sources"][0]
    assert isinstance(src["position"], int)
    assert src["position"] == positions[src["chunk_id"]]


def test_asker_sources_carries_position_for_note_and_raw():
    result = asker.sources([
        {"n": 1, "item_id": 7, "item_title": "标题", "chunk_id": 11,
         "position": 2, "source": "note", "snippet": "摘录", "content": "正文"},
        {"n": 2, "item_id": 7, "item_title": "标题", "chunk_id": 12,
         "source": "raw", "snippet": "摘录", "content": "正文"},
    ])
    assert result[0]["position"] == 2
    assert result[1]["position"] == 0
