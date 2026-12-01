# rider-hiring-task2-h5 — 骑手招聘 Agent 化信息收集平台 · 任务 2/5

**求职者端 H5**（ClawHunt #1807）。与任务 1（[AWKN-Lab/rider-hiring-agent](https://github.com/AWKN-Lab/rider-hiring-agent)）共用契约 v1：
7 项报名字段（称呼 / 出生年月 / 意向区域 / 岗位意向 / 车辆 / 到岗时间 / 配送经验）、
同意版本与时间落库、政策问答必带出处。

一句话：**渠道入口 → 同意 → 7 项报名 → 政策问答 → 选站点 → 预约 → 结果页**，一条命令可走完；
断网 10 秒不丢会话与进度，恢复后自动续传。

---

## 一、一条命令启动（H5 + mock 服务，同端口）

```bash
bash scripts/start.sh
# 打开 http://127.0.0.1:8078/?channel=qr_poster 开始走完整流程
```

- 技术栈：FastAPI（mock 后端 + 静态托管）+ 原生 HTML/JS 单页 H5（无重框架）。
- mock 定位：状态在内存（进程重启即清空），政策为合成语料（与任务 1 同源风格）。
- 断网演练：`curl -X POST http://127.0.0.1:8078/api/v1/admin/fault -H 'Content-Type: application/json' -d '{"status":503,"seconds":10}'`
  前端会显示离线横幅、本地暂存待提交项，恢复后自动续传。

## 二、一条命令跑全部测试

```bash
bash scripts/run_tests.sh
# = 启动被测服务 → 18 项单元测试 → 11 条 Playwright E2E（含截图）
# 期望末行：全部通过。截图见 docs/screenshots/
```

E2E 覆盖（真实 Chromium）：

| AC | 用例 |
|---|---|
| AC1 完整流程 | `test_full_flow_entry_to_result` |
| AC2 同意门禁 / 拒绝出口 / 版本时间 | `test_consent_gate_blocks_unchecked` `test_decline_exit_usable` `test_consent_version_and_time_submitted` |
| AC3 AI 标识每屏可见 | `test_ai_badge_on_every_screen` |
| AC4 自助四项 + 撤回清缓存 | `test_privacy_four_actions_and_withdraw` |
| AC5 三宽度 + 字体 150% | `test_responsive_no_overflow[375/390/414]` `test_font_150_no_overflow` |
| AC6 断网 10 秒恢复 | `test_offline_10s_recovery` |

浏览器二进制：`python -m playwright install chromium`（本仓库 E2E 用 Playwright 1.54 + Chromium，
验证环境已有缓存，见 `docs/verification.md` 的环境说明）。

## 三、接口一览（契约 v1 对齐任务 1）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/v1/h5/session` | 创建 H5 会话（带 `source_channel` 渠道来源）|
| POST | `/api/v1/h5/consent` | 提交同意/拒绝（同意版本 + 时间一起落库）|
| GET | `/api/v1/h5/consent/{sid}` | 查询同意状态 |
| POST | `/api/v1/h5/fields/{sid}/{key}` | 提交 7 项之一（key 与任务 1 `SLOT_KEYS` 一致）|
| GET | `/api/v1/h5/progress/{sid}` | 进度 x/7 |
| GET | `/api/v1/agent/policy/answer?q=` | 政策问答（必带出处，查不到转人工）|
| GET | `/api/v1/agent/stations` · `/api/v1/agent/slots` | 站点 / 时段 |
| POST | `/api/v1/h5/bookings` | 创建预约 |
| GET/POST | `/api/v1/privacy/me/{sid}` · `correct` · `delete` · `withdraw` | 个人信息自助四项 |
| POST/GET/DELETE | `/api/v1/admin/fault` | 故障注入（断网演练）|

错误体统一 `{code, message}`；未同意提交字段返回 403 `CONSENT_REQUIRED`。

## 四、目录

```
app/contract.py   契约 v1 常量（与任务 1 对齐）
app/store.py      业务逻辑（纯标准库，单元测试直接测）
app/main.py       FastAPI 路由 + 静态托管
static/           H5 单页（index.html / app.js / style.css）
tests/            test_unit.py（18 项）+ test_e2e.py（11 条 Playwright）
scripts/          start.sh（启动）· run_tests.sh（一条命令全测）
docs/             verification.md（验证记录）+ screenshots/（E2E 截图）
```

## 五、诚实说明

- mock 后端为内存态，进程重启数据清空（任务 2 定位为 H5 与流程验证；持久化属任务 1/3 范畴）。
- 「断网」用服务端 503 故障注入模拟（真实断网的网络层行为在沙箱中不可控），
  前端对 503 与网络错误走同一条重试 + 本地暂存路径。
