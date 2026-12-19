"""账号与跨设备阅读记录接口测试（v7，2026-12-19）。

不联网、不调模型：验证码走本机递送（响应里的 `code`），SMTP 分支不测。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db.conn import get_conn
from app.main import app

PASSWORD = "password123"


@pytest.fixture(scope="module")
def _ready(data_dir):
    from app.db.migrate import init_db

    init_db(data_dir / "data.db")
    yield


@pytest.fixture()
def client(_ready):
    conn = get_conn()
    try:
        with conn:
            for table in (
                "reading_progress", "user_session", "auth_code", "app_user",
                "knowledge_item", "item_file", "agent_task", "ask_log",
                "html_artifact", "workspace", "llm_call_log", "study_session",
            ):
                conn.execute(f"DELETE FROM {table}")
    finally:
        conn.close()
    c = TestClient(app)
    try:
        yield c
    finally:
        c.close()


def _sql(query: str, args: tuple = ()):
    conn = get_conn()
    try:
        with conn:
            return conn.execute(query, args).fetchall()
    finally:
        conn.close()


def _create_item(client: TestClient, title: str = "测试内容") -> int:
    resp = client.post(
        "/api/knowledge",
        json={"title": title, "raw_content": f"{title} 的正文内容，用来测阅读进度。" * 4},
    )
    assert resp.status_code == 201, resp.text
    return int(resp.json()["id"])


def _request_code(client: TestClient, account: str) -> str:
    resp = client.post("/api/account/code", json={"account": account})
    assert resp.status_code == 200, resp.text
    return resp.json()["code"]


def _register(client: TestClient, account: str = "reader_01", password: str = PASSWORD):
    code = _request_code(client, account)
    resp = client.post(
        "/api/account/register",
        json={"account": account, "password": password, "code": code},
    )
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    return {"Authorization": f"Bearer {payload['token']}"}, payload


# ── 验证码 ───────────────────────────────────────────────────


def test_send_code_local_delivery_validation_and_cooldown(client: TestClient):
    bad = client.post("/api/account/code", json={"account": "ab"})
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "ACCOUNT_INVALID"

    ok = client.post("/api/account/code", json={"account": "Reader_01"})
    assert ok.status_code == 200
    data = ok.json()
    assert data["sent"] is True
    assert data["delivery"] == "local"
    assert data["expires_in"] == 600
    assert data["resend_after"] == 60
    code = data["code"]
    assert len(code) == 6 and code.isdigit()

    # 库里不存明文验证码
    row = _sql("SELECT code_hash FROM auth_code WHERE account_norm=?", ("reader_01",))[0]
    assert code not in row["code_hash"]

    again = client.post("/api/account/code", json={"account": "reader_01"})
    assert again.status_code == 429
    assert again.json()["error"]["code"] == "CODE_TOO_FREQUENT"

    bad_purpose = client.post("/api/account/code", json={"account": "x_user", "purpose": "reset"})
    assert bad_purpose.status_code == 422

    email_like = client.post("/api/account/code", json={"account": "not-an-email@"})
    assert email_like.status_code == 422
    assert email_like.json()["error"]["code"] == "ACCOUNT_INVALID"


def test_register_requires_valid_single_use_code(client: TestClient):
    short_pw = client.post(
        "/api/account/register", json={"account": "reader_02", "password": "123", "code": "000000"}
    )
    assert short_pw.status_code == 422
    assert short_pw.json()["error"]["code"] == "PASSWORD_INVALID"

    no_code = client.post(
        "/api/account/register", json={"account": "reader_02", "password": PASSWORD, "code": ""}
    )
    assert no_code.status_code == 400
    assert no_code.json()["error"]["code"] == "CODE_REQUIRED"

    code = _request_code(client, "Reader_02")
    wrong = "000000" if code != "000000" else "111111"
    bad = client.post(
        "/api/account/register",
        json={"account": "Reader_02", "password": PASSWORD, "code": wrong},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "CODE_INVALID"
    attempts = _sql("SELECT attempts FROM auth_code WHERE account_norm=?", ("reader_02",))[0]
    assert attempts["attempts"] == 1

    ok = client.post(
        "/api/account/register",
        json={"account": "Reader_02", "password": PASSWORD, "code": code},
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["user"]["account"] == "Reader_02"  # 保留原写法
    assert body["token"] and len(body["token"]) >= 32
    assert body["expires_at"]

    stored = _sql("SELECT account_norm, password_hash FROM app_user")[0]
    assert stored["account_norm"] == "reader_02"
    assert stored["password_hash"].startswith("pbkdf2_sha256$")
    assert PASSWORD not in stored["password_hash"]

    # 验证码一次性：再次注册同一账号报已存在；请求新码也报已存在
    reuse = client.post(
        "/api/account/register",
        json={"account": "reader_02", "password": PASSWORD, "code": code},
    )
    assert reuse.status_code == 409
    assert reuse.json()["error"]["code"] == "ACCOUNT_EXISTS"
    exists = client.post("/api/account/code", json={"account": "reader_02"})
    assert exists.status_code == 409


def test_code_expiry_and_attempt_limit(client: TestClient):
    code = _request_code(client, "expired_user")
    _sql(
        "UPDATE auth_code SET expires_at=? WHERE account_norm=?",
        ("2000-01-01T00:00:00+00:00", "expired_user"),
    )
    expired = client.post(
        "/api/account/register",
        json={"account": "expired_user", "password": PASSWORD, "code": code},
    )
    assert expired.status_code == 400
    assert expired.json()["error"]["code"] == "CODE_EXPIRED"

    # 退回过期码的冷却时间后重新发码
    _sql(
        "UPDATE auth_code SET created_at=? WHERE account_norm=?",
        ("2000-01-01T00:00:00+00:00", "expired_user"),
    )
    fresh = _request_code(client, "expired_user")
    wrong = "000000" if fresh != "000000" else "111111"
    for _ in range(5):
        resp = client.post(
            "/api/account/register",
            json={"account": "expired_user", "password": PASSWORD, "code": wrong},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "CODE_INVALID"
    # 第 6 次连正确验证码也不再比对
    locked = client.post(
        "/api/account/register",
        json={"account": "expired_user", "password": PASSWORD, "code": fresh},
    )
    assert locked.status_code == 429
    assert locked.json()["error"]["code"] == "CODE_TOO_MANY_ATTEMPTS"


# ── 登录会话 ─────────────────────────────────────────────────


def test_login_me_logout_and_session_expiry(client: TestClient):
    headers, payload = _register(client, "Login_User")
    token = payload["token"]
    assert headers["Authorization"] == f"Bearer {token}"

    me = client.get("/api/account/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["user"]["account"] == "Login_User"

    # 令牌原文不入库
    session_row = _sql("SELECT token_hash FROM user_session")[0]
    assert token not in session_row["token_hash"]

    assert client.get("/api/account/me").status_code == 401
    assert client.get("/api/account/me").json()["error"]["code"] == "AUTH_REQUIRED"

    bad_pw = client.post(
        "/api/account/login", json={"account": "login_user", "password": "wrong-password"}
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["error"]["code"] == "ACCOUNT_BAD_CREDENTIALS"

    # 账号大小写不敏感
    relogin = client.post(
        "/api/account/login", json={"account": "LOGIN_USER", "password": PASSWORD}
    )
    assert relogin.status_code == 200
    second = relogin.json()["token"]
    assert second != token

    out = client.post("/api/account/logout", headers={"Authorization": f"Bearer {second}"})
    assert out.status_code == 200 and out.json() == {"ok": True}
    assert client.get(
        "/api/account/me", headers={"Authorization": f"Bearer {second}"}
    ).status_code == 401
    # 只退出当前会话，另一台设备的令牌仍有效
    assert client.get("/api/account/me", headers=headers).status_code == 200

    _sql("UPDATE user_session SET expires_at=?", ("2000-01-01T00:00:00+00:00",))
    gone = client.get("/api/account/me", headers=headers)
    assert gone.status_code == 401
    assert gone.json()["error"]["code"] == "AUTH_EXPIRED"


# ── 阅读记录 ─────────────────────────────────────────────────


def test_reading_progress_requires_auth_and_merges(client: TestClient):
    assert client.get("/api/me/reading").status_code == 401
    assert client.put("/api/me/reading/1", json={"progress": 0.5}).status_code == 401
    assert client.post("/api/me/reading/sync", json={"items": [{"item_id": 1, "progress": 0.5}]}).status_code == 401

    headers, _ = _register(client, "reader_progress")
    item_id = _create_item(client, "进度合并")

    first = client.put(
        f"/api/me/reading/{item_id}",
        headers=headers,
        json={"progress": 0.4, "updated_at": "2026-12-10T00:00:00Z"},
    )
    assert first.status_code == 200
    assert first.json()["progress"] == 0.4
    assert first.json()["position"] == 0.4
    assert first.json()["percent"] == 40
    assert first.json()["completed"] is False

    # 较新的上报：progress 取 max（不因回翻倒退），position 用新的
    second = client.put(
        f"/api/me/reading/{item_id}",
        headers=headers,
        json={"progress": 0.2, "position": 0.15, "updated_at": "2026-12-11T00:00:00Z"},
    )
    assert second.json()["progress"] == 0.4
    assert second.json()["position"] == 0.15
    assert second.json()["updated_at"].startswith("2026-12-11T00:00:00")

    # 较旧的上报：progress 若更大仍推进最远记录，但 position / updated_at 保持较新的那次
    third = client.put(
        f"/api/me/reading/{item_id}",
        headers=headers,
        json={"progress": 0.7, "position": 0.6, "updated_at": "2026-12-09T00:00:00Z"},
    )
    body = third.json()
    assert body["progress"] == 0.7
    assert body["position"] == 0.15
    assert body["updated_at"].startswith("2026-12-11T00:00:00")

    done = client.put(f"/api/me/reading/{item_id}", headers=headers, json={"progress": 0.98})
    assert done.json()["completed"] is True
    assert done.json()["percent"] == 98

    bad_value = client.put(f"/api/me/reading/{item_id}", headers=headers, json={"progress": 1.2})
    assert bad_value.status_code == 422
    assert bad_value.json()["error"]["code"] == "VALIDATION_ERROR"

    bad_time = client.put(
        f"/api/me/reading/{item_id}", headers=headers, json={"progress": 0.5, "updated_at": "昨天"}
    )
    assert bad_time.status_code == 422

    missing = client.put("/api/me/reading/999999", headers=headers, json={"progress": 0.5})
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "ITEM_NOT_FOUND"


def test_reading_records_pagination_and_load_more(client: TestClient):
    headers, _ = _register(client, "reader_pages")
    ids = [_create_item(client, f"分页内容 {i}") for i in range(1, 6)]
    for index, item_id in enumerate(ids, start=1):
        resp = client.put(
            f"/api/me/reading/{item_id}",
            headers=headers,
            json={"progress": index / 10, "updated_at": f"2026-12-0{index}T00:00:00Z"},
        )
        assert resp.status_code == 200

    page1 = client.get("/api/me/reading", headers=headers, params={"limit": 2}).json()
    assert page1["total"] == 5
    assert page1["has_more"] is True
    assert [row["item_id"] for row in page1["items"]] == [ids[4], ids[3]]
    assert page1["next_cursor"]

    page2 = client.get(
        "/api/me/reading", headers=headers, params={"limit": 2, "cursor": page1["next_cursor"]}
    ).json()
    assert [row["item_id"] for row in page2["items"]] == [ids[2], ids[1]]
    assert page2["has_more"] is True

    page3 = client.get(
        "/api/me/reading", headers=headers, params={"limit": 2, "cursor": page2["next_cursor"]}
    ).json()
    assert [row["item_id"] for row in page3["items"]] == [ids[0]]
    assert page3["has_more"] is False
    assert page3["next_cursor"] is None
    # 列表带展示字段（标题 / 进度 / 分类 / 时间）
    first = page1["items"][0]
    assert first["title"] == "分页内容 5"
    assert first["percent"] == 50
    assert first["completed"] is False
    assert first["updated_at"].startswith("2026-12-05T00:00:00")

    bad_cursor = client.get("/api/me/reading", headers=headers, params={"cursor": "not-a-cursor"})
    assert bad_cursor.status_code == 422
    assert bad_cursor.json()["error"]["code"] == "READING_BAD_CURSOR"

    too_big = client.get("/api/me/reading", headers=headers, params={"limit": 51})
    assert too_big.status_code == 422
    assert too_big.json()["error"]["code"] == "VALIDATION_ERROR"


def test_reading_sync_merges_local_progress_and_missing(client: TestClient):
    headers, _ = _register(client, "reader_sync")
    a = _create_item(client, "同步 A")
    b = _create_item(client, "同步 B")
    c = _create_item(client, "同步 C")

    client.put(
        f"/api/me/reading/{a}",
        headers=headers,
        json={"progress": 0.5, "position": 0.5, "updated_at": "2026-12-10T00:00:00Z"},
    )
    client.put(
        f"/api/me/reading/{b}",
        headers=headers,
        json={"progress": 0.7, "position": 0.7, "updated_at": "2026-12-01T00:00:00Z"},
    )

    resp = client.post(
        "/api/me/reading/sync",
        headers=headers,
        json={
            "items": [
                # 旧设备离线进度：进度更远，但时间更早 → progress 取 0.9，位置保持服务端较新的 0.5
                {"item_id": a, "progress": 0.9, "position": 0.2, "updated_at": "2026-12-05T00:00:00Z"},
                # 新设备进度：时间较新 → 位置与时间用新的，progress 保留更远的 0.7
                {"item_id": b, "progress": 0.3, "position": 0.3, "updated_at": "2026-12-12T00:00:00Z"},
                # 本机新增
                {"item_id": c, "progress": 0.1, "updated_at": "2026-12-12T01:00:00Z"},
                # 已删除的内容：进 missing，不整批失败
                {"item_id": 999999, "progress": 0.5},
            ]
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    by_id = {row["item_id"]: row for row in body["items"]}
    assert body["missing"] == [999999]
    assert body["total"] == 3

    assert by_id[a]["progress"] == 0.9
    assert by_id[a]["position"] == 0.5
    assert by_id[a]["updated_at"].startswith("2026-12-10T00:00:00")
    assert by_id[b]["progress"] == 0.7
    assert by_id[b]["position"] == 0.3
    assert by_id[b]["updated_at"].startswith("2026-12-12T00:00:00")
    assert by_id[c]["progress"] == 0.1

    listed = client.get("/api/me/reading", headers=headers).json()
    assert listed["total"] == 3
    assert listed["items"][0]["item_id"] == c  # 最近更新的排最前

    bad = client.post(
        "/api/me/reading/sync",
        headers=headers,
        json={"items": [{"item_id": a, "progress": 0.2, "updated_at": "not-a-time"}]},
    )
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "VALIDATION_ERROR"


def test_reading_records_are_user_isolated_and_cascade(client: TestClient):
    headers_a, _ = _register(client, "reader_a")
    headers_b, _ = _register(client, "reader_b")
    item1 = _create_item(client, "隔离 1")
    item2 = _create_item(client, "隔离 2")

    client.put(f"/api/me/reading/{item1}", headers=headers_a, json={"progress": 0.5})
    client.put(f"/api/me/reading/{item2}", headers=headers_b, json={"progress": 0.2})

    list_a = client.get("/api/me/reading", headers=headers_a).json()
    list_b = client.get("/api/me/reading", headers=headers_b).json()
    assert list_a["total"] == 1 and [r["item_id"] for r in list_a["items"]] == [item1]
    assert list_b["total"] == 1 and [r["item_id"] for r in list_b["items"]] == [item2]
    assert list_b["items"][0]["progress"] == 0.2

    # 内容删除 → 阅读记录级联清掉
    dropped = client.delete(f"/api/knowledge/{item1}")
    assert dropped.status_code in (200, 204)
    assert client.get("/api/me/reading", headers=headers_a).json()["total"] == 0
    assert client.get("/api/me/reading", headers=headers_b).json()["total"] == 1


def test_send_code_email_delivery_when_smtp_configured(client: TestClient, monkeypatch):
    """配置 SMTP + 邮箱账号 → 发邮件（响应不带验证码）；用邮件里的码能注册；SMTP 失败 502。"""
    import re
    import smtplib
    from types import SimpleNamespace

    from app.routers import account as account_router

    events: list[tuple] = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            events.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            events.append(("starttls",))

        def login(self, user, password):
            events.append(("login", user))

        def send_message(self, msg):
            events.append(("mail", msg["To"], msg.get_content()))

    cfg = SimpleNamespace(
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="bot@example.com",
        smtp_password="secret",
        smtp_from="bot@example.com",
        smtp_starttls=True,
    )
    monkeypatch.setattr(account_router, "get_settings", lambda: cfg)
    monkeypatch.setattr(account_router.smtplib, "SMTP", FakeSMTP)

    resp = client.post("/api/account/code", json={"account": "Reader@Example.com"})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["delivery"] == "email"
    assert "code" not in data
    assert ("starttls",) in events
    assert ("login", "bot@example.com") in events
    mail = next(item for item in events if item[0] == "mail")
    assert mail[1] == "Reader@Example.com"
    code = re.search(r"\b\d{6}\b", mail[2]).group(0)

    reg = client.post(
        "/api/account/register",
        json={"account": "Reader@Example.com", "password": PASSWORD, "code": code},
    )
    assert reg.status_code == 200, reg.text

    class BoomSMTP:
        def __init__(self, *args, **kwargs):
            raise smtplib.SMTPException("connect failed")

    monkeypatch.setattr(account_router.smtplib, "SMTP", BoomSMTP)
    fail = client.post("/api/account/code", json={"account": "other@example.com"})
    assert fail.status_code == 502
    assert fail.json()["error"]["code"] == "CODE_SEND_FAILED"
    # 发信失败不留可用验证码
    rows = _sql("SELECT COUNT(*) AS n FROM auth_code WHERE account_norm=?", ("other@example.com",))
    assert rows[0]["n"] == 0
