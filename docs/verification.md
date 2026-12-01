# 验证记录（#1807 · 任务 2/5 · 求职者端 H5）

> 规则：**命令 + 输入 + 期望输出**三者都写清楚，复跑可得同样结论。以下输出均为真实运行原文。

## 0) 环境自查（沙箱限制如实记录）

| 项 | 结果 |
|---|---|
| PyPI | **可达**（阿里云镜像），`pip install -r requirements.txt` 成功 |
| Playwright 浏览器 | 沙箱已缓存 Chromium（`/root/.cache/ms-playwright/chromium-1181`，对应 Playwright 1.54.0），`requirements.txt` 固定 `playwright==1.54.0` 以匹配缓存；无需下载 |
| Docker | 未使用（本任务无容器要求，FastAPI 直接跑）|
| Python | 3.12.3（Linux）|
| gh CLI | 2.45.0，已登录 AWKN-Lab |

无降级路径：**Playwright E2E 是真实 Chromium 浏览器测试**，非 requests 级替代。

## 1) 一条命令全测（AC1–AC7 汇总证据）

```bash
bash scripts/run_tests.sh
```

实测输出（2026-12-01，退出码 0）：

```
== 1/3 启动被测服务（H5 + mock API，端口 8078）==
服务就绪：http://127.0.0.1:8078

== 2/3 单元测试（后端逻辑）==
…
Ran 18 tests in 0.001s

OK

== 3/3 E2E 测试（Playwright）==
tests/test_e2e.py::test_full_flow_entry_to_result PASSED                 [  9%]
tests/test_e2e.py::test_consent_gate_blocks_unchecked PASSED             [ 18%]
tests/test_e2e.py::test_decline_exit_usable PASSED                       [ 27%]
tests/test_e2e.py::test_consent_version_and_time_submitted PASSED        [ 36%]
tests/test_e2e.py::test_ai_badge_on_every_screen PASSED                  [ 45%]
tests/test_e2e.py::test_privacy_four_actions_and_withdraw PASSED         [ 54%]
tests/test_e2e.py::test_responsive_no_overflow[375] PASSED               [ 63%]
tests/test_e2e.py::test_responsive_no_overflow[390] PASSED               [ 72%]
tests/test_e2e.py::test_responsive_no_overflow[414] PASSED               [ 81%]
tests/test_e2e.py::test_font_150_no_overflow PASSED                      [ 90%]
tests/test_e2e.py::test_offline_10s_recovery PASSED                      [100%]

============================= 11 passed in 27.27s ==============================

全部通过。截图见 docs/screenshots/
```

## 2) 逐条 AC 证据

### AC1 一条命令启动 + 完整流程
- 启动：`bash scripts/start.sh`（H5 + mock API 同端口 8078）。
- 流程：E2E `test_full_flow_entry_to_result` 从渠道入口（`?channel=qr_poster`，页面显示
  「渠道来源：地推海报二维码」）→ 同意 → 7 项 → 政策问答 → 选站点（望京站）→ 预约 → 结果页，
  断言结果页含「预约号」「同意版本：v1」。
- 截图：`docs/screenshots/ac1_policy_qa.png`、`ac1_result.png`。

### AC2 同意门禁 / 拒绝出口 / 版本与时间
- `test_consent_gate_blocks_unchecked`：未勾选时按钮 `disabled`，强制点击后仍停留同意页，
  服务端同意状态为空（`GET /api/v1/h5/consent/{sid}` → `consent: null`）。
- `test_decline_exit_usable`：点「不同意，退出」→ 退出页（截图 `ac2_declined_exit.png`）→
  「重新进入」可用，回到入口可再次开始。
- `test_consent_version_and_time_submitted`：同意后服务端记录
  `consent_version="v1"`、`consent_at` 含 `+08:00` 时区（契约：版本 + 时间一起落库）。
- 单元测试：`test_consent_version_and_time_recorded`、`test_declined_exit_recorded`、
  `test_double_consent_rejected`、`test_cannot_submit_without_consent`（未同意提交字段 → 403 `CONSENT_REQUIRED`）。

### AC3 AI 身份标识每屏可见
- 固定顶栏徽标「AI 智能招聘助理」+ 固定底栏「本页面由 AI 招聘助理提供服务 · 人工智能生成」，
  E2E `test_ai_badge_on_every_screen` 在入口/同意/采集/政策/站点/时段/结果/自助八屏逐一断言可见。
- 所有截图（`docs/screenshots/`）顶部与底部均可见该标识。

### AC4 个人信息自助四项 + 撤回清缓存
- E2E `test_privacy_four_actions_and_withdraw`：查看（含「小王」）→ 更正（小王→老王）→
  删除（显示「暂无已收集的个人信息」）→ 撤回授权。
- 撤回后断言：`localStorage` 无 `riderh2.state`、`sessionStorage` 长度为 0、
  服务端旧会话 `GET /api/v1/privacy/me/{sid}` 返回 404、重新开始获得全新 session_id。
- 截图：`ac4_privacy_deleted.png`。

### AC5 三宽度 + 字体 150%
- `test_responsive_no_overflow[375/390/414]`：三种视口在入口/同意/采集/站点屏断言
  `document.documentElement.scrollWidth <= window.innerWidth`（无横向错位）。
- `test_font_150_no_overflow`：根字号设为 24px（150% of 16px）后逐屏断言无溢出，
  含长文本气泡输入（45 字符 ×3）。
- 截图：`ac5_entry_375/390/414.png`、`ac5_consent_*.png`、`ac5_collect_*.png`、
  `ac5_station_*.png`、`ac5_font150_*.png`（共 17 张）。

### AC6 断网 10 秒恢复
- E2E `test_offline_10s_recovery`：
  1. 答前 2 项 → 服务端进度 `collected=2`；
  2. `POST /api/v1/admin/fault {"status":503,"seconds":10}` 注入 10 秒故障；
  3. 提交第 3 项 → 离线横幅出现（「网络中断，进度已保存在本机，恢复后自动续传…」）；
  4. **故障期间刷新页面** → 会话与进度从 localStorage 恢复（进度 2/7、历史气泡可见，
     截图 `ac6_offline_reload_progress_kept.png`）；
  5. 等待故障窗口结束 → 前端自动重试成功、横幅消失、待提交项自动续传，
     服务端进度变为 `collected=3`（截图 `ac6_recovered_progress3.png`）。
- 实现说明：前端把待提交项写入 `state.pendingEntry` 并持续落 localStorage；
  请求失败/503 时每 1.5s 重试；页面加载时若存在未提交项则自动续传。
- 「断网」以服务端 503 注入模拟（真实网络层断开在沙箱中不可控），前端对 503 与
  `TypeError`（网络错误）走同一重试路径，README 已如实说明。

### AC7 E2E 一条命令全绿
- 见第 1 节：`bash scripts/run_tests.sh` 退出码 0，`11 passed`（Playwright 真实 Chromium）。

## 3) 未完全满足项

无。所有 AC 均以真实运行输出与截图留证；无编造输出，无降级替代。
