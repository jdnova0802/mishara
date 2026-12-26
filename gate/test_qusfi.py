"""QUSFI lookup, confirmation-channel HALT, Nacha Phase 2 stamp."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-qusfi.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import mouths as mouths_mod  # noqa: E402
import qusfi  # noqa: E402


class QusfiTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_bank_score(self):
        r = self.client.get("/.well-known/qusfi.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-qusfi-v1")
        self.assertEqual(data["current"]["as_of"], "2026-11-30")
        self.assertEqual(
            data["current"]["pdf_sha256"],
            "5d796da1b18c8a9fb8be679467fae9d171f53c96d948c98b1e81a3c7762f706f",
        )
        self.assertEqual(data["current"]["institution_count"], 145)
        self.assertEqual(data["prior"]["as_of"], "2025-12-31")
        self.assertEqual(
            data["prior"]["pdf_sha256"],
            "d989ac5a588a69339ce8a8fb646b9a8b443b82535e8f341656d45bbdd12c6c69",
        )
        self.assertIn("not a general bank creditworthiness score", data["scope"].lower())
        self.assertFalse(data["confirmation"]["call_to_confirm_path"])
        self.assertTrue(data["confirmation"]["confirmer"]["blank_is_not_block"])
        self.assertTrue(data["confirmation"]["name_resolve"]["not_a_score"])
        self.assertIn("/v1/qusfi/diff", data["urls"]["diff"])
        self.assertIn("/v1/qusfi/part4", data["urls"]["part4"])
        self.assertIn("/v1/qusfi/receipt.json", data["urls"]["receipt_json"])
        self.assertEqual(data["clocks"]["lloyds_six_month_confirm"]["bulletin"], "Y5410")
        self.assertIn("not naic", data["clocks"]["lloyds_six_month_confirm"]["scope"].lower())
        self.assertEqual(data["clocks"]["publication"]["cadence"], "monthly")
        self.assertIn("/watch/qusfi.py", data["urls"]["watch"])
        self.assertIn("/.well-known/keep.json", data["urls"]["keep"])
        self.assertNotIn("their_production", data)

    def test_ccb_off_current_on_prior(self):
        r = self.client.get("/v1/qusfi?aba=26014685")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertFalse(data["current"]["on_list"])
        self.assertTrue(data["prior"]["on_list"])
        self.assertIn("China Construction Bank", data["prior"]["institution"]["label"])
        self.assertEqual(
            data["claim"],
            "This issuer is off the current list, so the next evergreen/renewal cannot "
            "support surplus credit.",
        )
        self.assertIn("not automatically dead", data["not_a_claim"])

    def test_boc_and_abc_remain_on_both(self):
        for aba in (qusfi.BOC_NY_ABA, qusfi.ABC_NY_ABA):
            data = self.client.get(f"/v1/qusfi?aba={aba}").get_json()
            self.assertTrue(data["current"]["on_list"], aba)
            self.assertTrue(data["prior"]["on_list"], aba)

    def test_phone_and_email_halt_even_for_on_list_issuer(self):
        for channel in ("phone", "email_on_instrument", "voice", "call"):
            r = self.client.post(
                "/v1/qusfi/check",
                json={
                    "aba": qusfi.BOC_NY_ABA,
                    "confirmation_channel": channel,
                    "event": "renewal",
                },
            )
            body = r.get_json()
            self.assertEqual(body["word"], "HALT", channel)
            self.assertTrue(body["halt"], channel)
            self.assertFalse(body["call_to_confirm_path"])

    def test_blank_confirmer_is_not_block_on_lookup(self):
        data = self.client.get("/v1/qusfi?aba=26014685").get_json()
        self.assertFalse(data["confirmer"]["named"])
        self.assertTrue(data["confirmer"]["blank_is_not_block"])
        self.assertIsNone(data["qualified_via"])
        self.assertEqual(
            data["claim"],
            "This issuer is off the current list, so the next evergreen/renewal cannot "
            "support surplus credit.",
        )

    def test_named_confirmer_on_list_qualifies_off_list_issuer(self):
        data = self.client.get(
            f"/v1/qusfi?aba=26014685&confirmer_aba={qusfi.BOC_NY_ABA}"
        ).get_json()
        self.assertTrue(data["confirmer"]["named"])
        self.assertTrue(data["confirmer"]["on_current_list"])
        self.assertEqual(data["qualified_via"], "confirmer")
        self.assertNotIn("claim", data)
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "26014685",
                "confirmer_aba": qusfi.BOC_NY_ABA,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "CLEAR")
        self.assertFalse(body["halt"])
        self.assertEqual(body["qualified_via"], "confirmer")
        self.assertIn("Model 786", body["reason"])

    def test_named_confirmer_off_list_does_not_save_off_list_issuer(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "26014685",
                "confirmer_aba": "26014685",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertTrue(body["confirmer"]["named"])
        self.assertFalse(body["confirmer"]["on_current_list"])
        self.assertIn("named confirmer", body["reason"])

    def test_off_list_confirmer_does_not_block_on_list_issuer(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "confirmer_aba": "26014685",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "CLEAR")
        self.assertEqual(body["qualified_via"], "issuer")
        self.assertTrue(body["confirmer"]["named"])
        self.assertFalse(body["confirmer"]["on_current_list"])

    def test_blank_confirmer_renewal_still_halts_off_list_issuer(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "26014685",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertFalse(body["confirmer"]["named"])
        self.assertTrue(body["confirmer"]["blank_is_not_block"])
        self.assertIsNone(body["qualified_via"])

    def test_schedule_f_name_uniquely_resolves_ccb(self):
        r = self.client.get(
            "/v1/qusfi?name=China%20Construction%20Bank%20Corporation,%20New%20York%20Branch"
        )
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["id"], "26014685")
        self.assertEqual(data["name_resolve"]["match"], "unique")
        self.assertTrue(data["name_resolve"]["not_a_score"])
        self.assertFalse(data["current"]["on_list"])
        self.assertTrue(data["prior"]["on_list"])
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "issuer_name": "China Construction Bank Corporation, New York Branch",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertEqual(body["id"], "26014685")
        self.assertIn("next evergreen/renewal cannot support surplus credit", body["reason"])

    def test_ambiguous_bank_of_family_halts_without_a_score(self):
        r = self.client.get("/v1/qusfi?name=Federal%20Home%20Loan%20Bank")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["name_resolve"]["match"], "ambiguous")
        self.assertGreaterEqual(data["name_resolve"]["candidate_count"], 2)
        self.assertNotIn("confidence", data)
        self.assertNotIn("score", data)
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "issuer_name": "Federal Home Loan Bank",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertIn("not a similarity score", body["reason"].lower())

    def test_confirmer_name_qualifies_off_list_issuer(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "issuer_name": "China Construction Bank",
                "confirmer_name": "Bank of China New York Branch",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "CLEAR")
        self.assertEqual(body["qualified_via"], "confirmer")
        self.assertEqual(body["confirmer"]["id"], qusfi.BOC_NY_ABA)
        self.assertTrue(body["confirmer_name_resolve"]["not_a_score"])

    def test_name_aba_conflict_halts(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "issuer_name": "China Construction Bank",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertTrue(body["name_resolve"]["conflict"])

    def test_mt760_renewal_halts_when_off_current_list(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "26014685",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertIn("next evergreen/renewal cannot support surplus credit", body["reason"])

    def test_grandfathered_existing_letter_is_hold_not_dead(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "26014685",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "existing",
            },
        ).get_json()
        self.assertEqual(body["word"], "HOLD")
        self.assertFalse(body["halt"])
        self.assertIn("not automatically dead", body["not_a_claim"])

    def test_y5410_empty_confirm_halts_fal_not_surplus_credit(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "existing",
                "lloyds_fal": "yes",
                "as_of": "2026-10-27",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertTrue(body["halt"])
        self.assertTrue(body["lloyds_y5410"]["applied"])
        self.assertFalse(body["lloyds_y5410"]["ok"])
        self.assertIn("Funds at Lloyd's", body["reason"])
        self.assertIn("not NAIC", body["not_a_claim_y5410"])
        skipped = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "existing",
            },
        ).get_json()
        self.assertEqual(skipped["word"], "CLEAR")
        self.assertFalse(skipped["lloyds_y5410"]["applied"])

    def test_y5410_fresh_confirm_clears_when_qusfi_clears(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "existing",
                "lloyds_fal": "yes",
                "issuing_bank_confirm_at": "2026-04-27",
                "as_of": "2026-10-27",
            },
        ).get_json()
        self.assertEqual(body["word"], "CLEAR")
        self.assertEqual(body["lloyds_y5410"]["due"], "2026-10-27")
        late = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "existing",
                "lloyds_fal": "yes",
                "issuing_bank_confirm_at": "2026-04-26",
                "as_of": "2026-10-27",
            },
        ).get_json()
        self.assertEqual(late["word"], "HALT")
        self.assertEqual(late["lloyds_y5410"]["due"], "2026-10-26")

    def test_diff_drops_ccb_and_keeps_boc(self):
        r = self.client.get("/v1/qusfi/diff?from=2025-12-31&to=2026-09-30")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        dropped_ids = [row["id"] for row in data["dropped"]]
        added_ids = [row["id"] for row in data["added"]]
        self.assertIn("26014685", dropped_ids)
        self.assertEqual(data["example"]["id"], "26014685")
        self.assertIn("next evergreen/renewal cannot support surplus credit", data["claim_when_dropped"])
        self.assertNotIn("26003269", dropped_ids)
        self.assertNotIn("133951245", dropped_ids)
        self.assertNotIn("26003269", added_ids)
        self.assertIn("not a credit rating", data["not_a_score"].lower())
        bad = self.client.get("/v1/qusfi/diff?from=1999-01-01")
        self.assertEqual(bad.status_code, 400)

    def test_qusfi_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/qusfi").get_data(as_text=True)
        self.assertIn("Paste the bank on the letter", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)

    def test_qusfi_result_offers_bind_room(self):
        text = self.client.get("/qusfi?q=26014685").get_data(as_text=True)
        self.assertIn("OFF LIST", text)
        self.assertIn("Book Bind Room · $1,750", text)
        self.assertIn('href="/bind-room"', text)

    def test_diligence_keeps_grandfather_and_refuses_call_to_confirm(self):
        html = self.client.get("/diligence").get_data(as_text=True).lower()
        self.assertIn("november 30, 2026", html)
        self.assertNotIn("september 30, 2026", html)
        self.assertIn("next evergreen/renewal cannot support surplus credit", html)
        self.assertIn("model 786", html)
        self.assertIn("y5410", html)
        self.assertIn("funds at lloyd", html)
        self.assertIn("not naic surplus credit", html)
        self.assertNotIn("call to confirm", html)
        self.assertNotIn('href="tel:', html)

    def test_nacha_phase2_practical_june_22(self):
        wk = self.client.get("/.well-known/nacha-false-pretenses.json").get_json()
        self.assertEqual(wk["phase2_rule_date"], "2026-06-19")
        self.assertEqual(wk["phase2_practical_effective"], "2026-06-22")
        fp = self.client.post(
            "/v1/nacha-false-pretenses",
            json={
                "role": "odfi",
                "false_pretenses_suspected": "yes",
                "who_what_payee_sealed": "no",
            },
        ).get_json()
        self.assertEqual(fp["word"], "NEVER")
        self.assertEqual(fp["phase2_practical_effective"], "2026-06-22")
        self.assertIn("Jun 22, 2026", mouths_mod.evaluate_nacha_false_pretenses.__doc__)

    def test_qusfi_watch_script_and_vendored_hash(self):
        import watch_qusfi

        current = watch_qusfi.vendored_current()
        self.assertEqual(current["as_of"], "2026-11-30")
        self.assertEqual(
            current["pdf_sha256"],
            "5d796da1b18c8a9fb8be679467fae9d171f53c96d948c98b1e81a3c7762f706f",
        )
        r = self.client.get("/watch/qusfi.py")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"gate-qusfi-watch/1", r.data)

    def test_fednow_4a207_known_mismatch_is_never(self):
        never = mouths_mod.evaluate_fednow_prepush(
            {
                "rail": "fednow",
                "payee_sealed": "yes",
                "first_time_payee": "no",
                "fraud_suspected": "no",
                "name_number": "mismatch_known",
            }
        )
        self.assertEqual(never["word"], "NEVER")
        self.assertIn("4A-207", never["plain"])
        hold = mouths_mod.evaluate_fednow_prepush(
            {
                "rail": "fednow",
                "payee_sealed": "yes",
                "first_time_payee": "no",
                "fraud_suspected": "no",
            }
        )
        self.assertEqual(hold["word"], "HOLD")
        clear = mouths_mod.evaluate_fednow_prepush(
            {
                "rail": "fednow",
                "payee_sealed": "yes",
                "first_time_payee": "no",
                "fraud_suspected": "no",
                "name_number": "match",
            }
        )
        self.assertEqual(clear["word"], "CLEAR")

    def test_mga_terminated_without_30_day_notice_blocks(self):
        import weld

        hop = {"verdict": True, "state": "LIVE"}
        blocked = weld.mga_authority(
            hop,
            200,
            premium=1000,
            authority_limit=50000,
            line="GL",
            state="KS",
            allowed_lines=None,
            allowed_states=None,
            mga_contract_terminated="yes",
            commissioner_notice_within_30_days="no",
        )
        self.assertEqual(blocked["result"], "BLOCK")
        self.assertIn("model_225_30_day_commissioner_notice_missing", blocked["reasons"])
        noticed = weld.mga_authority(
            hop,
            200,
            premium=1000,
            authority_limit=50000,
            line="GL",
            state="KS",
            allowed_lines=None,
            allowed_states=None,
            mga_contract_terminated="yes",
            commissioner_notice_within_30_days="yes",
        )
        self.assertEqual(noticed["result"], "ALLOW")

    def test_public_box_empty_is_form_not_halt(self):
        r = self.client.get("/qusfi")
        self.assertEqual(r.status_code, 200)
        text = r.get_data(as_text=True)
        self.assertIn("Paste the bank on the letter", text)
        self.assertIn('name="q"', text)
        self.assertIn("no login", text.lower())
        self.assertIn("How did this arrive", text)
        self.assertNotIn("their_production", text)

    def test_public_box_ccb_aba_is_off_list(self):
        r = self.client.get("/qusfi?q=26014685")
        text = r.get_data(as_text=True)
        self.assertIn("OFF LIST", text)
        self.assertIn("next evergreen", text.lower())
        self.assertIn("not automatically dead", text.lower())
        self.assertIn("How did this arrive", text)
        self.assertIn('name="channel"', text)

    def test_public_box_pdf_channel_halts_without_killing_monday_aba(self):
        monday = qusfi.public_box("26014685")
        self.assertEqual(monday["word"], "OFF LIST")
        pdf = self.client.get("/qusfi?q=26014685&channel=pdf").get_data(as_text=True)
        self.assertIn("HALT", pdf)
        self.assertIn("A PDF is not delivery", pdf)
        self.assertIn("Vesttoo letters", pdf)
        self.assertIn("Book still: OFF LIST", pdf)
        self.assertIn("Book Bind Room · $1,750", pdf)
        mt799 = self.client.get("/qusfi?q=26014685&channel=mt799").get_data(as_text=True)
        self.assertIn("MT799 is free-format", mt799)
        mt760 = self.client.get(
            "/qusfi?q=26014685&channel=advised_mt760_via_own_bank"
        ).get_data(as_text=True)
        self.assertIn("OFF LIST", mt760)
        self.assertNotIn("Vesttoo letters", mt760)
        self.assertIn("MT760 advised", mt760)

    def test_public_box_unique_name_and_confirmer(self):
        off = self.client.get("/qusfi?q=China+Construction+Bank+Corporation").get_data(
            as_text=True
        )
        self.assertIn("OFF LIST", off)
        on = self.client.get(
            f"/qusfi?q=26014685&confirmer={qusfi.BOC_NY_ABA}"
        ).get_data(as_text=True)
        self.assertIn("ON LIST", on)
        self.assertIn("via confirmer", on.lower())
        self.assertIn("Bank of China", on)

    def test_public_box_ambiguous_name_halts(self):
        r = self.client.get("/qusfi?q=Federal+Home+Loan+Bank")
        text = r.get_data(as_text=True)
        self.assertIn("HALT", text)
        self.assertIn("not a similarity score", text.lower())
        self.assertIn("Not a pick-list", text)

    def test_head_lists_html_page(self):
        data = self.client.get("/.well-known/qusfi.json").get_json()
        self.assertTrue(data["urls"]["page"].endswith("/qusfi"))
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/qusfi", sm)

    def test_nine_digit_aba_checksum_typo_halts(self):
        self.assertTrue(qusfi.aba_check_digit_ok("111000025"))
        self.assertFalse(qusfi.aba_check_digit_ok("111000026"))
        self.assertIsNone(qusfi.aba_check_digit_ok("26014685"))
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "111000026",
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertIn("check digit", body["reason"].lower())
        html = self.client.get("/qusfi?q=111000026").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("check digit", html.lower())

    def test_lei_checksum_and_evergreen_and_part4_are_not_a_pdf(self):
        self.assertIsNone(qusfi.lei_check_digit_ok("26014685"))
        bad_lei = "AAAAAAAAAAAAAAAAAAAA"
        self.assertFalse(qusfi.lei_check_digit_ok(bad_lei))
        lei_halt = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": bad_lei,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
            },
        ).get_json()
        self.assertEqual(lei_halt["word"], "HALT")
        self.assertIn("LEI", lei_halt["reason"])
        short = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": qusfi.BOC_NY_ABA,
                "confirmation_channel": "advised_mt760_via_own_bank",
                "event": "renewal",
                "evergreen": "short",
            },
        ).get_json()
        self.assertEqual(short["word"], "HALT")
        self.assertIn("30 days", short["reason"])
        html = self.client.get(
            f"/qusfi?q={qusfi.BOC_NY_ABA}&channel=advised_mt760_via_own_bank&evergreen=short"
        ).get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("30 days", html)
        part4 = self.client.post(
            "/v1/qusfi/part4",
            json={
                "text": "26014685\tChina Construction Bank\t1000\n"
                f"{qusfi.BOC_NY_ABA}\tBank of China New York Branch\t2000"
            },
        ).get_json()
        self.assertEqual(part4["spec"], "gate-qusfi-part4-v1")
        self.assertEqual(part4["row_count"], 2)
        self.assertGreaterEqual(part4["halt_count"], 1)
        self.assertEqual(part4["word"], "HALT")
        self.assertTrue(part4.get("receipt_json"))
        rec = self.client.get(f"/v1/qusfi/receipt.json?event_id={part4['event_id']}")
        self.assertEqual(rec.status_code, 200)
        payload = rec.get_json()
        self.assertEqual(payload["spec"], "gate-receipt-payload-v1")
        self.assertEqual(payload["event_id"], part4["event_id"])
        form = self.client.post(
            "/qusfi",
            data={"part4": "26014685\tChina Construction Bank\t1000"},
        )
        html = form.get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("Part 4", html)
        self.assertIn("26014685", html)
        self.assertNotIn("<li></li>", html)

    def test_check_and_html_stamp_a_stranger_receipt(self):
        body = self.client.post(
            "/v1/qusfi/check",
            json={
                "aba": "26014685",
                "confirmation_channel": "pdf",
            },
        ).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertTrue(body.get("event_id"))
        self.assertIn("/v1/verify?event_id=", body.get("verify_url") or "")
        self.assertTrue(body.get("receipt_hash"))
        html = self.client.get("/qusfi?q=26014685&channel=pdf").get_data(as_text=True)
        self.assertIn("stranger verify", html.lower())
        self.assertIn("No letter uploaded", html)

    def test_finemark_leading_zero_and_comerica_successor(self):
        for aba in (qusfi.FINEMARK_ABA, "67016231"):
            data = self.client.get(f"/v1/qusfi?aba={aba}").get_json()
            self.assertFalse(data["current"]["on_list"], aba)
            self.assertTrue(data["prior"]["on_list"], aba)
            self.assertIn("FineMark", data["prior"]["institution"]["label"])
            self.assertEqual(data["successor"]["successor_aba"], "101000019")
            self.assertTrue(data["successor"]["on_current_list"])
            self.assertIn("cannot keep the old bank", data["successor"]["claim"])
        comerica = self.client.get(f"/v1/qusfi?aba={qusfi.COMERICA_ABA}").get_json()
        self.assertFalse(comerica["current"]["on_list"])
        self.assertEqual(comerica["successor"]["successor_aba"], "042000314")
        self.assertTrue(comerica["successor"]["on_current_list"])
        self.assertIn("Fifth Third", comerica["successor"]["successor_name"])
        html = self.client.get(f"/qusfi?q={qusfi.COMERICA_ABA}").get_data(as_text=True)
        self.assertIn("Fifth Third", html)
        self.assertIn("cannot keep the old bank", html)

    def test_first_interstate_ein_maps_to_aba_and_receipt_has_verify_url(self):
        ein = self.client.get(f"/v1/qusfi?aba={qusfi.FIRST_INTERSTATE_EIN}").get_json()
        self.assertNotIn("check digit", (ein.get("reason") or "").lower())
        self.assertTrue(ein["prior"]["on_list"])
        self.assertFalse(ein["current"]["on_list"])
        aba = self.client.get(f"/v1/qusfi?aba={qusfi.FIRST_INTERSTATE_ABA}").get_json()
        self.assertTrue(aba["prior"]["on_list"])
        part4 = self.client.post(
            "/v1/qusfi/part4",
            json={"text": f"{qusfi.COMERICA_ABA}\tComerica\t4444000000"},
        ).get_json()
        self.assertEqual(part4["word"], "HALT")
        self.assertTrue(part4["rows"][0]["successor"]["on_current_list"])
        rec = self.client.get(f"/v1/qusfi/receipt.json?event_id={part4['event_id']}").get_json()
        self.assertIn("/v1/verify?event_id=", rec.get("verify_url") or "")


if __name__ == "__main__":
    unittest.main()
