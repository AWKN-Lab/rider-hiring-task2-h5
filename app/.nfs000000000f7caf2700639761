"""共用接口契约 v1 —— 与任务 1（AWKN-Lab/rider-hiring-agent）保持一致的部分。

7 项报名字段、candidate 字段、错误码、API 前缀均逐项对齐任务 1 的 app/contract.py。
任务 2 自己的 H5 会话/同意/自助隐私接口放在 app/main.py。
"""
from __future__ import annotations

API_PREFIX = "/api/v1"

# ── 候选人 candidate（契约原文字段）────────────────────────────────────
CANDIDATE_FIELDS = [
    "id", "name_token", "phone_token", "birth_ym", "area_text", "job_type",
    "has_ebike", "start_text", "experience_text", "health_cert",
    "source_channel", "station_id", "status", "consent_version", "consent_at",
    "retention_until", "created_at", "updated_at",
]
JOB_TYPES = ["fulltime", "parttime", "undecided"]
HEALTH_CERTS = ["none", "holding", "processing", "unknown"]

# ── 会话 7 项（顺序即采集顺序，与任务 1 SLOTS 一致）────────────────────
SLOTS = [
    ("name_token", "称呼"),
    ("birth_ym", "出生年月"),
    ("area_text", "意向区域"),
    ("job_type", "岗位意向"),
    ("has_ebike", "车辆"),
    ("start_text", "到岗时间"),
    ("experience_text", "配送经验"),
]
SLOT_KEYS = [k for k, _ in SLOTS]
SLOT_LABELS = dict(SLOTS)

# ── 错误码（沿用任务 1 + 任务 2 新增）─────────────────────────────────
E_UNKNOWN_SESSION = "AGENT_SESSION_UNKNOWN"
E_CONSENT_REQUIRED = "CONSENT_REQUIRED"          # 任务2新增：未同意不得开始
E_CONSENT_ALREADY = "CONSENT_ALREADY_RECORDED"
E_FIELD_INVALID = "AGENT_FIELD_INVALID"
E_BAD_REQUEST = "BAD_REQUEST"
E_SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"    # 故障注入时返回
E_SESSION_GONE = "SESSION_WITHDRAWN"             # 撤回授权后

# ── 同意契约 ──────────────────────────────────────────────────────────
CONSENT_DOC_ID = "consent-pi-2026-v1"            # 同意文书版本号
CONSENT_VERSION = "v1"

# ── 站点 / 时段 / 预约 ────────────────────────────────────────────────
STATION_FIELDS = ["id", "name", "lat", "lng", "open_quota"]
BOOKING_FIELDS = ["id", "candidate_id", "station_id", "slot_start", "status"]
