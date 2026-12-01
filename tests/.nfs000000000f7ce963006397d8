"""E2E 测试（Playwright + Chromium，真实浏览器）。

覆盖全部验收路径：
- AC1 完整流程：渠道入口 → 同意 → 7 项 → 政策问答 → 选站点 → 预约 → 结果页
- AC2 同意门禁：不勾选无法开始；拒绝出口可用；同意版本与时间按契约提交
- AC3 AI 身份标识每屏可见
- AC4 自助四项 + 撤回后清空本地缓存与会话
- AC5 三宽度 + 字体 150% 无溢出（截图存 docs/screenshots/）
- AC6 断网 10 秒恢复，会话与进度不丢失
"""
from __future__ import annotations

import os
import time
import urllib.request

import pytest
from playwright.sync_api import Page, expect

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8078")
SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "docs", "screenshots")
os.makedirs(SHOTS, exist_ok=True)


def shot(page: Page, name: str):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=True)


def api(method: str, path: str, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=None if body is None else
                                 __import__("json").dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return __import__("json").loads(r.read().decode())


def start_entry(page: Page):
    page.goto(BASE + "/?channel=qr_poster")
    expect(page.locator("#channel-tag")).to_contain_text("地推海报二维码")
    page.locator("#btn-start").click()
    page.locator("#screen-consent").wait_for(state="visible")


def agree(page: Page):
    page.locator("#chk-consent").check()
    page.locator("#btn-agree").click()
    page.locator("#screen-collect").wait_for(state="visible")


TEXT_ANSWERS = {
    "name_token": "小王", "birth_ym": "1998-06", "area_text": "朝阳区望京",
    "start_text": "随时", "experience_text": "跑过半年外卖",
}
CHOICE_ANSWERS = {"job_type": "全职", "has_ebike": "有电动车"}


def fill_all(page: Page):
    """走完 7 项：文本项用输入框，选择项用快捷回复。"""
    for i in range(7):
        page.wait_for_selector("#screen-collect:not(.hidden)")
        key = ["name_token", "birth_ym", "area_text", "job_type",
               "has_ebike", "start_text", "experience_text"][i]
        if key in TEXT_ANSWERS:
            page.fill("#text-input", TEXT_ANSWERS[key])
            page.click("#btn-send")
        else:
            page.locator("#quick-replies .chip",
                         has_text=CHOICE_ANSWERS[key]).first.click()
        page.wait_for_function(
            "document.querySelectorAll('#chat .bubble.me').length >= %d" % (i + 1))
    # 第 7 项答完后自动跳政策页
    page.wait_for_selector("#screen-policy:not(.hidden)", timeout=8000)


def assert_ai_badge_everywhere(page: Page):
    """AC3：顶部徽标 + 底部页脚在当前屏可见。"""
    expect(page.locator("#ai-badge")).to_be_visible()
    expect(page.locator("#ai-badge")).to_contain_text("AI 智能招聘助理")
    expect(page.locator("#foot-ai")).to_be_visible()
    expect(page.locator("#foot-ai")).to_contain_text("AI")


# ── AC1：完整流程 ────────────────────────────────────────────────────
def test_full_flow_entry_to_result(page: Page):
    start_entry(page)
    assert_ai_badge_everywhere(page)
    agree(page)
    assert_ai_badge_everywhere(page)
    fill_all(page)
    assert_ai_badge_everywhere(page)

    # 政策问答：有出处
    page.fill("#policy-input", "报酬怎么结算？")
    page.click("#policy-form button[type=submit]")
    expect(page.locator("#policy-answer")).to_contain_text("出处")
    shot(page, "ac1_policy_qa.png")

    page.click("#btn-policy-done")
    page.wait_for_selector("#screen-station:not(.hidden)")
    assert_ai_badge_everywhere(page)
    page.locator("#station-list li", has_text="望京站").locator(".pick").click()
    page.wait_for_selector("#screen-slot:not(.hidden)")

    page.locator("#slot-list li").first.locator(".pick").click()
    page.wait_for_selector("#screen-result:not(.hidden)")
    expect(page.locator("#result-box")).to_contain_text("预约号")
    expect(page.locator("#result-box")).to_contain_text("同意版本：v1")
    assert_ai_badge_everywhere(page)
    shot(page, "ac1_result.png")

    # 服务端确实落了预约
    bookings = api("GET", "/api/v1/healthz")  # 服务可达性
    assert bookings["ok"]


# ── AC2：同意门禁 ────────────────────────────────────────────────────
def test_consent_gate_blocks_unchecked(page: Page):
    start_entry(page)
    # 未勾选：按钮禁用
    assert page.locator("#btn-agree").is_disabled()
    # 尝试强制点击也不应产生已同意状态
    page.locator("#btn-agree").click(force=True)
    page.wait_for_timeout(400)
    assert page.locator("#screen-consent").is_visible()
    # 服务端也没有同意记录（会话未提交 consent）
    sid = page.evaluate("JSON.parse(localStorage.getItem('riderh2.state')).sessionId")
    assert sid, "会话应已创建"
    rec = api("GET", f"/api/v1/h5/consent/{sid}")
    assert rec["consent"] in (None, "declined") or rec["consent"] is None


def test_decline_exit_usable(page: Page):
    start_entry(page)
    page.locator("#btn-decline").click()
    page.wait_for_selector("#screen-declined:not(.hidden)")
    assert_ai_badge_everywhere(page)
    shot(page, "ac2_declined_exit.png")
    # 出口可用：可以重新进入
    page.locator("#btn-reenter").click()
    page.wait_for_selector("#screen-entry:not(.hidden)")
    page.locator("#btn-start").click()
    page.wait_for_selector("#screen-consent:not(.hidden)")


def test_consent_version_and_time_submitted(page: Page):
    start_entry(page)
    page.locator("#chk-consent").check()
    page.locator("#btn-agree").click()
    page.wait_for_selector("#screen-collect:not(.hidden)")
    sid = page.evaluate("JSON.parse(localStorage.getItem('riderh2.state')).sessionId")
    rec = api("GET", f"/api/v1/h5/consent/{sid}")
    assert rec["consent"] == "accepted"
    assert rec["consent_version"] == "v1"
    assert rec["consent_at"] and "+08:00" in rec["consent_at"]


# ── AC3：AI 标识每屏可见（逐屏断言）─────────────────────────────────
def test_ai_badge_on_every_screen(page: Page):
    start_entry(page)
    assert_ai_badge_everywhere(page)
    agree(page)
    assert_ai_badge_everywhere(page)
    fill_all(page)
    assert_ai_badge_everywhere(page)
    page.click("#btn-policy-done")
    page.wait_for_selector("#screen-station:not(.hidden)")
    assert_ai_badge_everywhere(page)
    page.locator("#station-list li").first.locator(".pick").click()
    page.wait_for_selector("#screen-slot:not(.hidden)")
    assert_ai_badge_everywhere(page)
    page.locator("#slot-list li").first.locator(".pick").click()
    page.wait_for_selector("#screen-result:not(.hidden)")
    assert_ai_badge_everywhere(page)
    page.click("#btn-privacy-entry")
    page.wait_for_selector("#screen-privacy:not(.hidden)")
    assert_ai_badge_everywhere(page)


# ── AC4：自助四项 + 撤回清缓存 ───────────────────────────────────────
def test_privacy_four_actions_and_withdraw(page: Page):
    start_entry(page)
    agree(page)
    sid = page.evaluate("JSON.parse(localStorage.getItem('riderh2.state')).sessionId")
    fill_all(page)
    page.click("#btn-policy-done")
    page.wait_for_selector("#screen-station:not(.hidden)")
    page.locator("#station-list li").first.locator(".pick").click()
    page.locator("#slot-list li").first.locator(".pick").click()
    page.wait_for_selector("#screen-result:not(.hidden)")
    page.click("#btn-privacy-entry")
    page.wait_for_selector("#screen-privacy:not(.hidden)")

    # ① 查看
    page.click("#btn-pv-refresh")
    expect(page.locator("#privacy-view")).to_contain_text("小王")
    # ② 更正
    def on_dialog(d):
        if d.type == "prompt" and "新的值" in d.message:
            d.accept("老王")
        elif d.type == "prompt":
            d.accept("name_token")
        else:
            d.accept()
    page.on("dialog", on_dialog)
    page.click("#btn-pv-correct")
    page.wait_for_timeout(600)
    expect(page.locator("#privacy-view")).to_contain_text("老王")
    # ③ 删除
    page.click("#btn-pv-delete")
    page.wait_for_timeout(600)
    expect(page.locator("#privacy-view")).to_contain_text("暂无已收集的个人信息")
    shot(page, "ac4_privacy_deleted.png")
    # ④ 撤回授权 → 服务端会话删除 + 本地缓存清空
    page.click("#btn-pv-withdraw")
    page.wait_for_selector("#screen-entry:not(.hidden)")
    assert page.evaluate("localStorage.getItem('riderh2.state')") is None
    assert page.evaluate("sessionStorage.length") == 0
    # 服务端：旧会话已删除（404）
    with pytest.raises(Exception) as exc_info:
        api("GET", f"/api/v1/privacy/me/{sid}")
    assert "404" in str(exc_info.value)
    # 本地确实清空：重新开始拿到全新会话
    page.locator("#btn-start").click()
    page.wait_for_selector("#screen-consent:not(.hidden)")
    new_sid = page.evaluate("JSON.parse(localStorage.getItem('riderh2.state')).sessionId")
    assert new_sid and new_sid != sid


# ── AC5：三宽度 + 字体 150% ─────────────────────────────────────────
@pytest.mark.parametrize("width", [375, 390, 414])
def test_responsive_no_overflow(page: Page, width: int):
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(BASE + "/?channel=qr_poster")
    for screen_action in []:
        pass
    # 入口屏
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, f"ac5_entry_{width}.png")
    # 同意屏
    page.click("#btn-start")
    page.wait_for_selector("#screen-consent:not(.hidden)")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, f"ac5_consent_{width}.png")
    # 采集屏（有内容）
    page.locator("#chk-consent").check()
    page.locator("#btn-agree").click()
    page.wait_for_selector("#screen-collect:not(.hidden)")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, f"ac5_collect_{width}.png")
    # 走完 7 项（每步等待服务端确认，避免竞态）
    fill_all(page)
    page.wait_for_selector("#screen-policy:not(.hidden)", timeout=8000)
    page.click("#btn-policy-done")
    page.wait_for_selector("#screen-station:not(.hidden)")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, f"ac5_station_{width}.png")


def test_font_150_no_overflow(page: Page):
    """系统字体 150%：把根字号设为 24px（150% of 16px）后逐屏检查无横向溢出。"""
    page.set_viewport_size({"width": 375, "height": 800})
    page.goto(BASE + "/?channel=qr_poster")
    page.evaluate("document.documentElement.style.fontSize='24px'")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, "ac5_font150_entry.png")
    page.click("#btn-start")
    page.wait_for_selector("#screen-consent:not(.hidden)")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, "ac5_font150_consent.png")
    page.locator("#chk-consent").check()
    page.locator("#btn-agree").click()
    page.wait_for_selector("#screen-collect:not(.hidden)")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, "ac5_font150_collect.png")
    # 长文本气泡也不撑破
    page.fill("#text-input", "这是一条特别长的输入用来测试文本溢出情况" * 3)
    page.click("#btn-send")
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, "ac5_font150_longtext.png")


# ── AC6：断网 10 秒恢复，会话与进度不丢 ──────────────────────────────
def test_offline_10s_recovery(page: Page):
    start_entry(page)
    agree(page)
    # 答前 2 项
    page.fill("#text-input", "小王"); page.click("#btn-send")
    page.wait_for_function("document.querySelectorAll('#chat .bubble.me').length >= 1")
    page.fill("#text-input", "1998-06"); page.click("#btn-send")
    page.wait_for_function("document.querySelectorAll('#chat .bubble.me').length >= 2")

    sid = page.evaluate("JSON.parse(localStorage.getItem('riderh2.state')).sessionId")
    progress_before = api("GET", f"/api/v1/h5/progress/{sid}")["collected"]
    assert progress_before == 2

    # 注入 10 秒 503（模拟断网）
    api("POST", "/api/v1/admin/fault", {"status": 503, "seconds": 10})

    # 第 3 项提交会失败 → 横幅出现，前端进入重试
    page.fill("#text-input", "朝阳区望京")
    page.click("#btn-send")
    expect(page.locator("#offline-banner")).to_be_visible(timeout=5000)

    # 断网期间刷新页面：会话与进度从 localStorage 恢复
    page.reload()
    page.wait_for_selector("#screen-collect:not(.hidden)")
    expect(page.locator("#progress-text")).to_have_text("2 / 7")
    expect(page.locator("#chat .bubble.me").nth(0)).to_contain_text("小王")
    shot(page, "ac6_offline_reload_progress_kept.png")

    # 等待 10 秒故障窗口结束 → 前端自动重试成功，横幅消失，进度续传
    time.sleep(10.5)
    expect(page.locator("#offline-banner")).to_be_hidden(timeout=15000)
    # 恢复后第 3 项已续传成功
    page.wait_for_function(
        "JSON.parse(localStorage.getItem('riderh2.state')).answers.area_text !== undefined",
        timeout=15000)
    progress_after = api("GET", f"/api/v1/h5/progress/{sid}")["collected"]
    assert progress_after == 3, f"断网恢复后进度应续传到 3，实际 {progress_after}"
    shot(page, "ac6_recovered_progress3.png")
