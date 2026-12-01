"""单元测试：直接测 app.store 业务逻辑（不依赖 HTTP / 浏览器）。

覆盖：同意门禁、同意版本与时间、7 项校验、政策出处与转人工、
预约、自助四项（查看/更正/删除/撤回）、故障注入。
"""
from __future__ import annotations

import unittest

from app import contract as C
from app.store import BizError, Store, next_slots


class Base(unittest.TestCase):
    def setUp(self):
        self.s = Store()
        self.sid = self.s.create_session("qr_poster")["id"]

    def consent(self):
        self.s.record_consent(self.sid, True)


class TestConsent(Base):
    def test_cannot_submit_without_consent(self):
        with self.assertRaises(BizError) as ctx:
            self.s.submit_field(self.sid, "name_token", "小王")
        self.assertEqual(ctx.exception.code, C.E_CONSENT_REQUIRED)

    def test_cannot_book_without_consent(self):
        with self.assertRaises(BizError) as ctx:
            self.s.create_booking(self.sid, "st-bj-01", next_slots()[0])
        self.assertEqual(ctx.exception.code, C.E_CONSENT_REQUIRED)

    def test_consent_version_and_time_recorded(self):
        out = self.s.record_consent(self.sid, True)
        self.assertEqual(out["consent_version"], "v1")
        self.assertTrue(out["consent_at"])
        self.assertIn("+08:00", out["consent_at"])

    def test_declined_exit_recorded(self):
        out = self.s.record_consent(self.sid, False)
        self.assertEqual(out["consent"], "declined")
        self.assertIsNone(out["consent_version"])  # 拒绝不留版本/时间

    def test_double_consent_rejected(self):
        self.s.record_consent(self.sid, True)
        with self.assertRaises(BizError) as ctx:
            self.s.record_consent(self.sid, True)
        self.assertEqual(ctx.exception.code, C.E_CONSENT_ALREADY)


class TestFields(Base):
    def test_all_seven_fields_progress(self):
        self.consent()
        values = {"name_token": "小王", "birth_ym": "1998-06",
                  "area_text": "朝阳区望京", "job_type": "fulltime",
                  "has_ebike": "yes", "start_text": "随时",
                  "experience_text": "跑过半年"}
        for k, v in values.items():
            p = self.s.submit_field(self.sid, k, v)
        self.assertTrue(p["complete"])
        self.assertEqual(p["collected"], 7)
        self.assertEqual(p["total"], 7)

    def test_birth_format_validated(self):
        self.consent()
        with self.assertRaises(BizError) as ctx:
            self.s.submit_field(self.sid, "birth_ym", "1998年6月")
        self.assertEqual(ctx.exception.code, C.E_FIELD_INVALID)

    def test_job_type_enum(self):
        self.consent()
        with self.assertRaises(BizError):
            self.s.submit_field(self.sid, "job_type", "随便")

    def test_unknown_session_404(self):
        with self.assertRaises(BizError) as ctx:
            self.s.get_session("sess-nope")
        self.assertEqual(ctx.exception.status, 404)


class TestPolicy(Base):
    def test_answer_has_source(self):
        out = self.s.policy_answer("报酬怎么结算？")
        self.assertFalse(out["handoff"])
        self.assertIn("doc_id", out["source"])
        self.assertIn("title", out["source"])

    def test_unknown_policy_handoff_not_fabricated(self):
        out = self.s.policy_answer("火星上跑单要办证吗")
        self.assertTrue(out["handoff"])
        self.assertIsNone(out["answer"])


class TestBooking(Base):
    def test_booking_flow(self):
        self.consent()
        slots = self.s.list_slots("st-bj-01")["slots"]
        b = self.s.create_booking(self.sid, "st-bj-01", slots[0])
        self.assertEqual(b["status"], "booked")
        self.assertEqual(b["station_id"], "st-bj-01")

    def test_bad_slot_rejected(self):
        self.consent()
        with self.assertRaises(BizError):
            self.s.create_booking(self.sid, "st-bj-01", "2099-01-01T09:00:00+08:00")


class TestPrivacy(Base):
    def fill(self):
        self.consent()
        self.s.submit_field(self.sid, "name_token", "小王")
        self.s.submit_field(self.sid, "birth_ym", "1998-06")

    def test_me_view(self):
        self.fill()
        me = self.s.privacy_me(self.sid)
        self.assertEqual(me["answers"]["name_token"], "小王")

    def test_correct(self):
        self.fill()
        out = self.s.privacy_correct(self.sid, "name_token", "老王")
        self.assertEqual(out["corrected"], "name_token")
        self.assertEqual(self.s.privacy_me(self.sid)["answers"]["name_token"], "老王")

    def test_delete(self):
        self.fill()
        self.s.privacy_delete(self.sid)
        self.assertEqual(self.s.privacy_me(self.sid)["answers"], {})

    def test_withdraw_removes_session(self):
        self.fill()
        out = self.s.privacy_withdraw(self.sid)
        self.assertTrue(out["withdrawn"])
        with self.assertRaises(BizError) as ctx:
            self.s.get_session(self.sid)
        self.assertEqual(ctx.exception.status, 404)


class TestFault(Base):
    def test_fault_injection_window(self):
        self.assertFalse(self.s.in_fault())
        self.s.inject_fault(503, 10)
        self.assertTrue(self.s.in_fault())
        self.s.clear_fault()
        self.assertFalse(self.s.in_fault())


if __name__ == "__main__":
    unittest.main()
