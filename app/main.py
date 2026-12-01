"""FastAPI 应用：mock 后端 + H5 静态托管（单端口一条命令启动）。

    uvicorn app.main:app --port 8078

契约 v1 对齐任务 1；任务 2 新增 H5 会话/同意/自助隐私/故障注入接口。
"""
from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import contract as C
from .store import BizError, Store

app = FastAPI(title="rider-hiring-task2-h5", version="1.0.0")
store = Store()

# 故障注入与撤回放行名单：注入 503 时这些接口仍可用（否则无法恢复）
_FAULT_EXEMPT = {"/api/v1/admin/fault", "/api/v1/healthz"}


@app.exception_handler(BizError)
async def biz_error_handler(_req: Request, exc: BizError):
    return JSONResponse(status_code=exc.status,
                        content={"code": exc.code, "message": exc.message})


@app.middleware("http")
async def fault_middleware(request: Request, call_next):
    path = request.url.path
    if (path.startswith("/api/") and path not in _FAULT_EXEMPT
            and store.in_fault()):
        return JSONResponse(status_code=store.fault_status,
                            content={"code": C.E_SERVICE_UNAVAILABLE,
                                     "message": "mock 服务故障注入中，请稍后重试"})
    return await call_next(request)


# ── 健康 ─────────────────────────────────────────────────────────────
@app.get("/api/v1/healthz")
def healthz():
    return {"ok": True, "service": "rider-hiring-task2-h5", "contract": "v1"}


# ── H5 会话与同意 ────────────────────────────────────────────────────
@app.post("/api/v1/h5/session")
async def h5_session(body: dict):
    channel = (body or {}).get("source_channel", "direct")
    s = store.create_session(str(channel)[:32])
    return {"session_id": s["id"], "source_channel": s["source_channel"],
            "consent_doc_id": C.CONSENT_DOC_ID, "consent_version": C.CONSENT_VERSION}


@app.post("/api/v1/h5/consent")
async def h5_consent(body: dict):
    sid = (body or {}).get("session_id", "")
    accepted = bool((body or {}).get("accepted"))
    return store.record_consent(sid, accepted)


@app.get("/api/v1/h5/consent/{sid}")
async def h5_consent_get(sid: str):
    s = store.get_session(sid)
    return {"session_id": sid, "consent": s["consent"],
            "consent_version": s["consent_version"], "consent_at": s["consent_at"]}


# ── 7 项采集（契约字段）──────────────────────────────────────────────
@app.post("/api/v1/h5/fields/{sid}/{key}")
async def h5_field(sid: str, key: str, body: dict):
    value = ((body or {}).get("value") or "")
    return store.submit_field(sid, key, str(value))


@app.get("/api/v1/h5/progress/{sid}")
async def h5_progress(sid: str):
    return store.progress(store.get_session(sid))


# ── 政策问答（必带出处）─────────────────────────────────────────────
@app.get("/api/v1/agent/policy/answer")
async def policy_answer(q: str):
    return store.policy_answer(q)


# ── 站点 / 时段 / 预约 ───────────────────────────────────────────────
@app.get("/api/v1/agent/stations")
async def stations():
    return {"stations": store.list_stations()}


@app.get("/api/v1/agent/slots")
async def slots(station_id: str):
    return store.list_slots(station_id)


@app.post("/api/v1/h5/bookings")
async def bookings(body: dict):
    b = (body or {})
    return store.create_booking(b.get("session_id", ""), b.get("station_id", ""),
                                b.get("slot_start", ""))


# ── 个人信息自助四项：查看 / 更正 / 删除 / 撤回授权 ──────────────────
@app.get("/api/v1/privacy/me/{sid}")
async def privacy_me(sid: str):
    return store.privacy_me(sid)


@app.post("/api/v1/privacy/correct")
async def privacy_correct(body: dict):
    b = (body or {})
    return store.privacy_correct(b.get("session_id", ""), b.get("field", ""),
                                 str(b.get("value") or ""))


@app.post("/api/v1/privacy/delete")
async def privacy_delete(body: dict):
    return store.privacy_delete((body or {}).get("session_id", ""))


@app.post("/api/v1/privacy/withdraw")
async def privacy_withdraw(body: dict):
    return store.privacy_withdraw((body or {}).get("session_id", ""))


# ── 故障注入（断网恢复测试用）────────────────────────────────────────
@app.post("/api/v1/admin/fault")
async def admin_fault(body: dict):
    b = (body or {})
    return store.inject_fault(int(b.get("status", 503)), int(b.get("seconds", 10)))


@app.get("/api/v1/admin/fault")
async def admin_fault_get():
    return {"active": store.in_fault(),
            "until": store.fault_until.isoformat(timespec="seconds") if store.fault_until else None}


@app.delete("/api/v1/admin/fault")
async def admin_fault_clear():
    return store.clear_fault()


# ── H5 静态托管（SPA 单页）───────────────────────────────────────────
_STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")


@app.get("/")
async def index():
    return FileResponse(os.path.join(_STATIC, "index.html"),
                        headers={"Cache-Control": "no-store"})


app.mount("/static", StaticFiles(directory=_STATIC), name="static")
