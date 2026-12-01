"""内存态业务逻辑：会话、同意、7 项采集、政策、站点、预约、自助隐私、故障注入。

纯标准库实现，FastAPI 层（app/main.py）只做参数校验与路由。
单元测试直接测这一层，不依赖 HTTP。
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from . import contract as C

SH = timezone(timedelta(hours=8))  # Asia/Shanghai


def now_iso() -> str:
    return datetime.now(SH).isoformat(timespec="seconds")


class BizError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


# ── 校验规则（与 H5 前端提示一致）─────────────────────────────────────
BIRTH_RE = re.compile(r"^\d{4}-\d{2}$")


def validate_field(key: str, value: str) -> str:
    value = (value or "").strip()
    if not value:
        raise BizError(C.E_FIELD_INVALID, f"{C.SLOT_LABELS[key]}不能为空")
    if key == "birth_ym" and not BIRTH_RE.match(value):
        raise BizError(C.E_FIELD_INVALID, "出生年月请用 YYYY-MM 格式，例如 1998-06")
    if key == "job_type" and value not in C.JOB_TYPES:
        raise BizError(C.E_FIELD_INVALID, "岗位意向请选择 fulltime / parttime / undecided")
    if key == "has_ebike" and value not in ("yes", "no"):
        raise BizError(C.E_FIELD_INVALID, "车辆请选择 yes / no")
    return value


# ── 政策（合成语料，与任务 1 同源风格，必带出处）──────────────────────
POLICIES = [
    {"id": "doc-bj-guarantee", "city": "BJ", "version": "v1",
     "title": "骑手配送保障政策（合成样例）",
     "text": "骑手每月享有配送保障补贴，具体标准以站点公示为准，遇到极端天气按公司通知执行。",
     "keywords": ["保障", "补贴", "极端天气"]},
    {"id": "doc-bj-settle", "city": "BJ", "version": "v1",
     "title": "骑手结算与报酬口径（合成样例）",
     "text": "骑手报酬由配送单单价与阶梯奖励构成，结算周期为每月，具体金额以当月公示的阶梯表为准。",
     "keywords": ["结算", "报酬", "单价", "阶梯", "工资"]},
    {"id": "doc-bj-rest", "city": "BJ", "version": "v1",
     "title": "骑手休息与申诉流程（合成样例）",
     "text": "骑手可在线申请休息时段，申诉由站点主管在三个工作日内处理。",
     "keywords": ["休息", "申诉", "主管"]},
    {"id": "doc-bj-onboard", "city": "BJ", "version": "v2",
     "title": "骑手入职材料清单（合成样例）",
     "text": "入职需要本人到场签署告知书并完成健康证登记，身份证信息由平台在服务端保管，不需要在对话中提供。",
     "keywords": ["入职", "材料", "身份证", "健康证", "到场"]},
    {"id": "doc-all-privacy", "city": "ALL", "version": "v1",
     "title": "个人信息最小必要原则（合成样例）",
     "text": "我们只收集完成报名所必需的信息；你可以在“我的信息”里查看、更正、删除或撤回授权。",
     "keywords": ["个人信息", "隐私", "撤回", "删除", "更正"]},
]

STATIONS = [
    {"id": "st-bj-01", "name": "朝阳门站", "lat": 39.9242, "lng": 116.4340, "open_quota": 12},
    {"id": "st-bj-02", "name": "望京站", "lat": 39.9962, "lng": 116.4810, "open_quota": 8},
    {"id": "st-bj-03", "name": "亦庄站", "lat": 39.7970, "lng": 116.5060, "open_quota": 5},
]


def next_slots() -> list[str]:
    """从明天起 3 个上午时段（合成数据，确定性好测）。"""
    base = datetime.now(SH) + timedelta(days=1)
    out = []
    for i in range(3):
        d = base + timedelta(days=i)
        out.append(d.strftime("%Y-%m-%dT09:00:00+08:00"))
    return out


class Store:
    """全部状态在内存；进程重启即清空（mock 定位，README 已说明）。"""

    def __init__(self):
        self.sessions: dict[str, dict[str, Any]] = {}
        self.bookings: dict[str, dict[str, Any]] = {}
        self.fault_until: datetime | None = None
        self.fault_status: int = 503
        self._seq = 0

    # ── 基础 ──────────────────────────────────────────────────────────
    def _id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:06d}"

    def in_fault(self) -> bool:
        return self.fault_until is not None and datetime.now(SH) < self.fault_until

    def inject_fault(self, status: int, seconds: int) -> dict:
        self.fault_status = status
        self.fault_until = datetime.now(SH) + timedelta(seconds=seconds)
        return {"injected": True, "status": status, "seconds": seconds,
                "until": self.fault_until.isoformat(timespec="seconds")}

    def clear_fault(self) -> dict:
        self.fault_until = None
        return {"injected": False}

    # ── 会话与同意 ────────────────────────────────────────────────────
    def create_session(self, channel: str) -> dict:
        sid = self._id("sess")
        self.sessions[sid] = {
            "id": sid,
            "source_channel": channel or "direct",
            "consent": None,  # None|accepted|declined
            "consent_version": None,
            "consent_at": None,
            "answers": {},
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        return dict(self.sessions[sid])

    def get_session(self, sid: str) -> dict:
        s = self.sessions.get(sid)
        if not s:
            raise BizError(C.E_UNKNOWN_SESSION, "session not found", status=404)
        return s

    def record_consent(self, sid: str, accepted: bool) -> dict:
        s = self.get_session(sid)
        if s["consent"] == "accepted":
            raise BizError(C.E_CONSENT_ALREADY, "consent already recorded", status=409)
        s["consent"] = "accepted" if accepted else "declined"
        if accepted:
            # 契约：同意版本 + 时间一起落库
            s["consent_version"] = C.CONSENT_VERSION
            s["consent_at"] = now_iso()
        s["updated_at"] = now_iso()
        return {"session_id": sid, "consent": s["consent"],
                "consent_version": s["consent_version"], "consent_at": s["consent_at"]}

    # ── 7 项采集 ──────────────────────────────────────────────────────
    def submit_field(self, sid: str, key: str, value: str) -> dict:
        s = self.get_session(sid)
        if s["consent"] != "accepted":
            raise BizError(C.E_CONSENT_REQUIRED, "必须先同意个人信息处理授权才能开始报名", status=403)
        if key not in C.SLOT_KEYS:
            raise BizError(C.E_FIELD_INVALID, f"unknown field {key}")
        if key in s["answers"]:
            raise BizError(C.E_FIELD_INVALID, f"{C.SLOT_LABELS[key]}已提交，如需修改请到“我的信息”更正")
        s["answers"][key] = validate_field(key, value)
        s["updated_at"] = now_iso()
        return self.progress(s)

    def progress(self, s: dict) -> dict:
        collected = [k for k in C.SLOT_KEYS if k in s["answers"]]
        return {"collected": len(collected), "total": len(C.SLOT_KEYS),
                "answers": dict(s["answers"]), "complete": len(collected) == len(C.SLOT_KEYS)}

    # ── 政策问答（必带出处，查不到转人工）─────────────────────────────
    def policy_answer(self, q: str) -> dict:
        q = (q or "").strip()
        if not q:
            raise BizError(C.E_BAD_REQUEST, "q is required")
        hits = []
        for p in POLICIES:
            score = sum(1 for kw in p["keywords"] if kw in q) + (2 if p["title"].split("（")[0] in q else 0)
            if any(kw in q for kw in p["keywords"]):
                score += 1
            if score > 0:
                hits.append((score, p))
        hits.sort(key=lambda x: -x[0])
        if not hits:
            return {"answer": None, "handoff": True,
                    "message": "没有在政策库中找到依据，已转人工处理，不会编造答案。"}
        p = hits[0][1]
        return {"answer": p["text"], "handoff": False,
                "source": {"doc_id": p["id"], "title": p["title"],
                           "version": p["version"], "city": p["city"]}}

    # ── 站点 / 时段 / 预约 ────────────────────────────────────────────
    def list_stations(self) -> list[dict]:
        return [dict(x) for x in STATIONS]

    def list_slots(self, station_id: str) -> dict:
        if not any(x["id"] == station_id for x in STATIONS):
            raise BizError(C.E_BAD_REQUEST, f"unknown station {station_id}", status=404)
        return {"station_id": station_id, "slots": next_slots()}

    def create_booking(self, sid: str, station_id: str, slot_start: str) -> dict:
        s = self.get_session(sid)
        if s["consent"] != "accepted":
            raise BizError(C.E_CONSENT_REQUIRED, "必须先同意授权才能预约", status=403)
        if not any(x["id"] == station_id for x in STATIONS):
            raise BizError(C.E_BAD_REQUEST, f"unknown station {station_id}")
        if slot_start not in next_slots():
            raise BizError(C.E_BAD_REQUEST, "slot not available")
        bid = self._id("bk")
        self.bookings[bid] = {"id": bid, "candidate_id": sid, "station_id": station_id,
                              "slot_start": slot_start, "status": "booked",
                              "created_at": now_iso()}
        return dict(self.bookings[bid])

    # ── 个人信息自助四项：查看 / 更正 / 删除 / 撤回授权 ────────────────
    def privacy_me(self, sid: str) -> dict:
        s = self.get_session(sid)
        return {"session_id": sid, "answers": dict(s["answers"]),
                "consent": s["consent"], "consent_version": s["consent_version"],
                "consent_at": s["consent_at"]}

    def privacy_correct(self, sid: str, key: str, value: str) -> dict:
        s = self.get_session(sid)
        if key not in C.SLOT_KEYS:
            raise BizError(C.E_FIELD_INVALID, f"unknown field {key}")
        s["answers"][key] = validate_field(key, value)
        s["updated_at"] = now_iso()
        return {"corrected": key, "progress": self.progress(s)}

    def privacy_delete(self, sid: str) -> dict:
        s = self.get_session(sid)
        s["answers"] = {}
        s["updated_at"] = now_iso()
        return {"deleted": True, "progress": self.progress(s)}

    def privacy_withdraw(self, sid: str) -> dict:
        """撤回授权：服务端删除会话与全部个人信息。"""
        self.get_session(sid)
        del self.sessions[sid]
        gone = [b for b in self.bookings.values() if b["candidate_id"] == sid]
        for b in gone:
            b["status"] = "cancelled"
        return {"withdrawn": True, "session_id": sid,
                "bookings_cancelled": len(gone)}
