"""向量模型下载的有界重试（2026-12-05）。

验的是**口径**而不是网速：源连不上时不许让 hub 客户端自己去退避重试，
必须当场失败、留一条可重试的记录，并且冷却期内不再派新任务。
所以用例里全部打桩，不碰真实网络 —— 真去撞 hf-mirror 的话，
绿不绿取决于对方限不限流。
"""
from __future__ import annotations

import time
from pathlib import Path

import httpx
import pytest


class _Settings:
    """只带 `_probe_source` / `schedule` 会用到的几项。"""

    embed_model = "BAAI/bge-small-zh-v1.5"
    vector_enabled = True

    def __init__(self, models_dir: Path):
        self.models_dir = models_dir


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch, tmp_path):
    from app.services import embedder

    embedder.reset_for_tests()
    monkeypatch.setattr(embedder, "get_settings", lambda: _Settings(tmp_path / "models"))
    yield
    embedder.reset_for_tests()


def _fake_get(exc: Exception | None = None, status: int = 200, calls: list | None = None):
    def _get(url, **kwargs):
        if calls is not None:
            calls.append(url)
        if exc is not None:
            raise exc
        return httpx.Response(status_code=status, request=httpx.Request("GET", url))

    return _get


def test_源连不上就当场失败_不等重试(monkeypatch):
    from app.services import embedder

    calls: list[str] = []
    monkeypatch.setattr(httpx, "get", _fake_get(exc=httpx.ConnectError("boom"), calls=calls))

    started = time.monotonic()
    with pytest.raises(embedder.EmbedModelError) as info:
        embedder.get_model()
    cost = time.monotonic() - started

    assert info.value.code == "EMBED_MODEL_UNAVAILABLE"
    assert "下载源" in info.value.message
    assert cost < 2.0, f"失败花了 {cost:.1f}s，应该在探测这一步就结束"
    assert len(calls) == 1


def test_冷却期内不再探源也不派任务(monkeypatch):
    from app.services import dispatch, embedder

    calls: list[str] = []
    monkeypatch.setattr(httpx, "get", _fake_get(exc=httpx.ConnectError("boom"), calls=calls))
    with pytest.raises(embedder.EmbedModelError):
        embedder.get_model()
    assert len(calls) == 1

    # 第二次：冷却期直接失败，不再打网络
    with pytest.raises(embedder.EmbedModelError) as info:
        embedder.get_model()
    assert "秒后可以重试" in info.value.message
    assert len(calls) == 1

    # 调度侧：冷却期内不派新任务（否则任务中心会多出一批注定失败的记录）
    monkeypatch.setattr(embedder, "usable", lambda: True)
    monkeypatch.setattr(dispatch, "submit", lambda *a, **kw: pytest.fail("冷却期不该派任务"))
    assert embedder.schedule() is None


def test_限流给出可读原因(monkeypatch):
    from app.services import embedder

    monkeypatch.setattr(httpx, "get", _fake_get(status=429))
    with pytest.raises(embedder.EmbedModelError) as info:
        embedder._probe_source()
    assert "HTTP 429" in info.value.message


def test_模型已在本地就不探源(monkeypatch, tmp_path):
    from app.services import embedder

    model_file = tmp_path / "models" / "embedding" / "fake" / "model.safetensors"
    model_file.parent.mkdir(parents=True, exist_ok=True)
    model_file.write_bytes(b"stub")
    monkeypatch.setattr(httpx, "get", _fake_get(exc=AssertionError("不该探源")))

    embedder._probe_source()          # 不抛即通过：请求路径绝不允许触发下载
