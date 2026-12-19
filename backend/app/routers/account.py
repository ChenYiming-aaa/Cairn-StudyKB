"""账号接口（v7，2026-12-19）：注册（账号 + 密码 + 验证码）、登录、退出、当前用户。

为什么前缀是 `/api/account` 而不是 `/api/auth`：`/api/auth/*` 是 M2 的「站点登录」
（B 站 / 知乎的受控浏览器登录态），语义完全不同；不改旧命名，避免破坏既有契约与调用方。

验证码投递：
- 配了 `SMTP_HOST` 且账号是邮箱 → 发邮件（`delivery="email"`，响应不带验证码）；
- 否则本机递送（`delivery="local"`，验证码写进响应由界面展示）—— 只适合单机 / 自托管试用。
"""
from __future__ import annotations

import logging
import re
import secrets
import smtplib
import sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from fastapi import APIRouter, Header
from pydantic import BaseModel

from app.config import get_settings
from app.db.conn import get_conn
from app.db.repo import accounts as repo
from app.errors import ApiError
from app.services.account_auth import bearer_token, resolve_session

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/account", tags=["account"])

CODE_TTL_SECONDS = 600
CODE_RESEND_SECONDS = 60
CODE_MAX_ATTEMPTS = 5
SESSION_TTL_DAYS = 30

# 账号：字母/数字/下划线/短横线/中文 3–64 位，或邮箱（≤254）。注册时保留原写法，查重与登录用小写。
_ACCOUNT_RE = re.compile(r"^[A-Za-z0-9_\-\u4e00-\u9fff][A-Za-z0-9_.\-\u4e00-\u9fff]{2,63}$")
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


class CodeBody(BaseModel):
    account: str
    purpose: str = "register"


class RegisterBody(BaseModel):
    account: str
    password: str
    code: str


class LoginBody(BaseModel):
    account: str
    password: str


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _is_email(account: str) -> bool:
    return bool(_EMAIL_RE.match(account)) and len(account) <= 254


def _validate_account(raw: str) -> tuple[str, str]:
    """返回 (展示用原写法, 归一化账号)。"""
    account = str(raw or "").strip()
    if not (_is_email(account) or _ACCOUNT_RE.match(account)):
        raise ApiError(
            "ACCOUNT_INVALID",
            "账号格式不对：3–64 位字母、数字、下划线、短横线或中文，也可以填邮箱",
            status=422,
        )
    return account, account.lower()


def _validate_password(password: str) -> None:
    if not isinstance(password, str) or not (8 <= len(password) <= 72) or not password.strip():
        raise ApiError("PASSWORD_INVALID", "密码要 8–72 位，不能全是空格", status=422)


def _delivery_for(account: str) -> str:
    return "email" if get_settings().smtp_host and _is_email(account) else "local"


def _send_code_email(to: str, code: str) -> None:
    cfg = get_settings()
    from_addr = cfg.smtp_from or cfg.smtp_user or "no-reply@cairn.local"
    msg = EmailMessage()
    msg["Subject"] = "Cairn 注册验证码"
    msg["From"] = from_addr
    msg["To"] = to
    msg.set_content(
        f"你的 Cairn 注册验证码是 {code}，{CODE_TTL_SECONDS // 60} 分钟内有效。\n"
        "如果不是你本人操作，请忽略这封邮件。"
    )
    if cfg.smtp_port == 465:
        server = smtplib.SMTP_SSL(cfg.smtp_host, cfg.smtp_port, timeout=10)
    else:
        server = smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10)
        if cfg.smtp_starttls:
            server.starttls()
    with server:
        if cfg.smtp_user:
            server.login(cfg.smtp_user, cfg.smtp_password)
        server.send_message(msg)


def _session_payload(conn: sqlite3.Connection, user_id: int, token: str, expires_at: str) -> dict:
    row = repo.get_user(conn, user_id)
    return {"user": repo.user_public(row), "token": token, "expires_at": expires_at}


@router.post("/code")
def send_code(body: CodeBody) -> dict:
    """发注册验证码。60 秒内同一账号只能发一次；旧码一发出即作废。"""
    if body.purpose != "register":
        raise ApiError("VALIDATION_ERROR", "验证码用途只支持注册", status=422)
    account, norm = _validate_account(body.account)
    now = _now()
    stamp = repo.iso(now)

    conn = get_conn()
    try:
        if repo.get_user_by_norm(conn, norm) is not None:
            raise ApiError("ACCOUNT_EXISTS", "这个账号已经注册过了，直接登录", status=409)

        latest = repo.latest_code(conn, norm, "register")
        if latest is not None:
            created = datetime.fromisoformat(str(latest["created_at"]))
            wait = CODE_RESEND_SECONDS - int((now - created).total_seconds())
            if wait > 0:
                raise ApiError(
                    "CODE_TOO_FREQUENT",
                    f"验证码发得太频繁，{wait} 秒后再试",
                    detail=f"retry_after={wait}",
                    status=429,
                )

        delivery = _delivery_for(account)
        code = f"{secrets.randbelow(1_000_000):06d}"
        if delivery == "email":
            try:
                _send_code_email(account, code)
            except Exception as exc:  # smtplib / 网络 / 认证失败：不把半截状态留给用户
                log.warning("验证码邮件发送失败: %s", type(exc).__name__)
                raise ApiError(
                    "CODE_SEND_FAILED", "验证码邮件没发出去，稍后再试", detail=type(exc).__name__, status=502
                ) from exc

        with conn:
            repo.purge_expired(conn, stamp)
            repo.consume_codes(conn, norm, "register", stamp)
            repo.insert_code(
                conn,
                account_norm=norm,
                purpose="register",
                code_hash=repo.hash_code(code),
                now=stamp,
                expires_at=repo.iso(now + timedelta(seconds=CODE_TTL_SECONDS)),
            )
        payload = {
            "sent": True,
            "delivery": delivery,
            "expires_in": CODE_TTL_SECONDS,
            "resend_after": CODE_RESEND_SECONDS,
        }
        # 本机递送：没有邮件/短信通道时把验证码交给界面展示（契约里写明了只适合单机/自托管）
        if delivery == "local":
            payload["code"] = code
        return payload
    finally:
        conn.close()


@router.post("/register")
def register(body: RegisterBody) -> dict:
    """账号 + 密码 + 验证码注册；成功即登录并返回令牌。"""
    account, norm = _validate_account(body.account)
    _validate_password(body.password)
    code = str(body.code or "").strip()
    now = _now()
    stamp = repo.iso(now)

    conn = get_conn()
    try:
        if repo.get_user_by_norm(conn, norm) is not None:
            raise ApiError("ACCOUNT_EXISTS", "这个账号已经注册过了，直接登录", status=409)
        if not code:
            raise ApiError("CODE_REQUIRED", "先获取验证码，再完成注册", status=400)

        latest = repo.latest_code(conn, norm, "register")
        if latest is None:
            raise ApiError("CODE_REQUIRED", "先获取验证码，再完成注册", status=400)
        if str(latest["expires_at"]) < stamp:
            raise ApiError("CODE_EXPIRED", "验证码过期了，重新获取一个", status=400)
        if int(latest["attempts"] or 0) >= CODE_MAX_ATTEMPTS:
            raise ApiError("CODE_TOO_MANY_ATTEMPTS", "验证码试错次数太多，重新获取一个", status=429)
        if not repo.verify_code(code, str(latest["code_hash"])):
            with conn:
                attempts = repo.bump_code_attempts(conn, int(latest["id"]))
            left = max(0, CODE_MAX_ATTEMPTS - attempts)
            raise ApiError("CODE_INVALID", "验证码不对，再核对一下", detail=f"还可以再试 {left} 次", status=400)

        token = repo.new_token()
        expires = repo.iso(now + timedelta(days=SESSION_TTL_DAYS))
        try:
            with conn:
                repo.mark_code_consumed(conn, int(latest["id"]), stamp)
                user_id = repo.create_user(
                    conn,
                    account=account,
                    account_norm=norm,
                    password_hash=repo.hash_password(body.password),
                    now=stamp,
                )
                repo.touch_login(conn, user_id, stamp)
                repo.create_session(
                    conn,
                    user_id=user_id,
                    token_hash=repo.token_digest(token),
                    now=stamp,
                    expires_at=expires,
                )
                repo.purge_expired(conn, stamp)
        except sqlite3.IntegrityError:
            raise ApiError("ACCOUNT_EXISTS", "这个账号已经注册过了，直接登录", status=409) from None
        return _session_payload(conn, user_id, token, expires)
    finally:
        conn.close()


@router.post("/login")
def login(body: LoginBody) -> dict:
    account = str(body.account or "").strip()
    if not account:
        raise ApiError("ACCOUNT_INVALID", "把账号填上再登录", status=422)
    norm = account.lower()
    now = _now()
    stamp = repo.iso(now)
    conn = get_conn()
    try:
        row = repo.get_user_by_norm(conn, norm)
        if row is None or not repo.verify_password(body.password, str(row["password_hash"])):
            raise ApiError("ACCOUNT_BAD_CREDENTIALS", "账号或密码不对", status=401)

        token = repo.new_token()
        expires = repo.iso(now + timedelta(days=SESSION_TTL_DAYS))
        with conn:
            repo.touch_login(conn, int(row["id"]), stamp)
            repo.create_session(
                conn,
                user_id=int(row["id"]),
                token_hash=repo.token_digest(token),
                now=stamp,
                expires_at=expires,
            )
            repo.purge_expired(conn, stamp)
        return _session_payload(conn, int(row["id"]), token, expires)
    finally:
        conn.close()


@router.post("/logout")
def logout(authorization: str | None = Header(default=None)) -> dict:
    """退出当前会话；令牌已失效或没带令牌也返回成功（幂等）。"""
    token = bearer_token(authorization)
    if token:
        conn = get_conn()
        try:
            with conn:
                repo.delete_session(conn, repo.token_digest(token))
        finally:
            conn.close()
    return {"ok": True}


@router.get("/me")
def me(authorization: str | None = Header(default=None)) -> dict:
    conn = get_conn()
    try:
        session = resolve_session(conn, authorization)
        return {"user": repo.user_public(session["user"]), "expires_at": session["expires_at"]}
    finally:
        conn.close()
