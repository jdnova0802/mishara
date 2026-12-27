"""Tests for Mishara three-product surface."""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

_fd, _db = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["MISHARA_DB_PATH"] = _db
os.environ["MISHARA_PAYMENTS"] = "dev"
os.environ["MISHARA_ALLOW_DEV_PAY"] = "1"
os.environ.pop("STRIPE_SECRET_KEY", None)

import mishara_app as app  # noqa: E402

FAKE_VELARU = {
    "user": {"classification": "VIOLATION", "reason": "No adverse action notice", "confidence": 0.91},
    "ai": {},
    "user_entry_hash": "testhash001abc",
    "user_signature": "sig",
    "user_timestamp": "2026-09-11T12:00:00Z",
    "verify_url": "https://velaru.xyz/verify",
    "permalink": "https://velaru.xyz/r/testhash001abc",
    "rfc3161_authority": "freetsa.org",
    "anchor_status": "published",
}


class MisharaProductsTest(unittest.TestCase):
    def setUp(self):
        app.PAYMENTS_MODE = "dev"
        app.DB_PATH = _db
        app.init_db()
        self.c = app.app.test_client()

    def test_products_json_has_three_skus(self):
        r = self.c.get("/products.json")
        self.assertEqual(r.status_code, 200)
        ids = [p["id"] for p in r.get_json()["products"]]
        self.assertEqual(ids, ["harm_receipt", "demand_pack", "advocate_bundle"])

    def test_health(self):
        r = self.c.get("/health")
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body["service"], "mishara")
        self.assertEqual(body["products"], ["harm_receipt", "demand_pack", "advocate_bundle"])

    def test_home_and_about_render(self):
        self.assertEqual(self.c.get("/").status_code, 200)
        self.assertEqual(self.c.get("/about").status_code, 200)
        text = self.c.get("/").get_data(as_text=True)
        self.assertIn("Harm Receipt", text)
        self.assertIn("Demand Pack", text)
        self.assertIn("Advocate Bundle", text)

    def test_home_leads_with_receipt_not_price(self):
        text = self.c.get("/").get_data(as_text=True)
        punch = text.find("The AI already said no.")
        cta = text.find("Get Harm Receipt")
        price = text.find("$99")
        flow = text.find('id="flow"')
        products = text.find('id="products"')
        self.assertNotEqual(punch, -1)
        self.assertLess(punch, price)
        self.assertLess(cta, price)
        self.assertLess(flow, products)
        self.assertNotIn("Gate welds", text)
        self.assertIn("Get a receipt a stranger can check", text)

    def _submit(self):
        with mock.patch.object(app, "velaru_classify", return_value=(FAKE_VELARU, None)):
            with mock.patch.object(
                app, "plain_english_explanation", return_value="Here is what you should know."
            ):
                return self.c.post(
                    "/submit",
                    json={
                        "description": "Automated tenant screening denied my rental with no adverse action notice.",
                        "platform": "SafeRent Test",
                        "harm_type": "housing",
                        "incident_date": "2026-08-01",
                        "contribute_pattern": True,
                    },
                )

    def test_harm_receipt_submit(self):
        r = self._submit()
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["product"]["id"], "harm_receipt")
        self.assertEqual(data["receipt"]["hash"], "testhash001abc")
        self.assertEqual(
            data["receipt"]["verify_url"],
            "https://velaru.xyz/verify?entry_id=testhash001abc",
        )
        self.assertEqual(data["receipt"]["verify_url"].count("entry_id="), 1)
        self.assertEqual(self.c.get(f"/receipt/{data['receipt']['hash']}").status_code, 200)

    def test_verify_url_does_not_double_entry_id(self):
        hashed = "49412921bc7fce489496147c05dc03706e3a7c9598a5781ccd49a36ea3ea6787"
        already = f"https://velaru.xyz/verify?entry_id={hashed}"
        self.assertEqual(app.stranger_verify_url(already, hashed), already)
        self.assertEqual(app.stranger_verify_url(already, hashed).count("entry_id="), 1)
        self.assertEqual(
            app.stranger_verify_url("https://velaru.xyz/verify", hashed),
            f"https://velaru.xyz/verify?entry_id={hashed}",
        )
        self.assertEqual(
            app.stranger_verify_url(f"https://velaru.xyz/verify?entry_id={hashed}?entry_id={hashed}", hashed),
            already,
        )
        extra = app.stranger_verify_url("https://velaru.xyz/verify?lang=en", hashed)
        self.assertIn("lang=en", extra)
        self.assertEqual(extra.count("entry_id="), 1)

    def test_demand_pack_dev_checkout_and_letter(self):
        receipt = self._submit().get_json()["receipt"]
        with mock.patch.object(app, "generate_demand_letter", return_value="DEMAND LETTER"):
            ch = self.c.post(
                "/checkout", json={"product_id": "demand_pack", "receipt_hash": receipt["hash"]}
            )
            self.assertEqual(ch.status_code, 200, ch.get_data(as_text=True))
            payload = ch.get_json()
            self.assertEqual(payload["mode"], "dev")
            token = payload["unlock_token"]
            page = self.c.get(f"/unlock/{token}")
            self.assertEqual(page.status_code, 200, page.get_data(as_text=True)[:400])
            self.assertIn("Demand Pack", page.get_data(as_text=True))
            fulfilled = self.c.post(
                f"/unlock/{token}",
                json={
                    "description": "Automated tenant screening denied my rental with no adverse action notice."
                },
                headers={"Accept": "application/json"},
            )
            self.assertEqual(fulfilled.status_code, 200, fulfilled.get_data(as_text=True))
            body = fulfilled.get_json()
            self.assertEqual(body["letter"], "DEMAND LETTER")
            self.assertNotIn("export", body)

    def test_advocate_bundle_export(self):
        receipt = self._submit().get_json()["receipt"]
        with mock.patch.object(app, "generate_demand_letter", return_value="DEMAND LETTER"):
            ch = self.c.post(
                "/checkout",
                json={"product_id": "advocate_bundle", "receipt_hash": receipt["hash"]},
            )
            token = ch.get_json()["unlock_token"]
            fulfilled = self.c.post(
                f"/unlock/{token}",
                json={
                    "description": "Automated tenant screening denied my rental with no adverse action notice.",
                    "email": "counsel@example.com",
                },
                headers={"Accept": "application/json"},
            )
            self.assertEqual(fulfilled.status_code, 200, fulfilled.get_data(as_text=True))
            body = fulfilled.get_json()
            self.assertIn("export", body)
            self.assertIn("export_txt", body)
            self.assertEqual(body["export"]["spec"], "mishara-advocate-export-v1")

    def test_paid_gate_on_demand_letter(self):
        r = self.c.post("/demand-letter", json={"unlock_token": "nope", "description": "x" * 40})
        self.assertEqual(r.status_code, 402)



    def test_paid_query_param_does_not_unlock_without_stripe(self):
        """Live vulnerability regression: ?paid=1 must not mark stripe unlocks paid."""
        receipt = self._submit().get_json()["receipt"]
        token = app.mint_unlock_token(receipt["hash"], "demand_pack")
        app.store_unlock(
            token,
            receipt["hash"],
            "demand_pack",
            "checkout_open",
            stripe_session_id="cs_test_fake_session_001",
        )
        app.PAYMENTS_MODE = "stripe"
        app.STRIPE_SECRET_KEY = "sk_test_dummy"
        page = self.c.get(f"/unlock/{token}?paid=1")
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertNotIn("Generate deliverable", html)
        row = app.get_unlock(token)
        self.assertEqual(row["status"], "checkout_open")
        # Fulfillment must still be gated (unpaid POST must not return a letter)
        blocked = self.c.post(
            f"/unlock/{token}",
            json={"description": "Automated tenant screening denied my rental with no adverse action notice."},
            headers={"Accept": "application/json"},
        )
        body = blocked.get_json(silent=True) or {}
        self.assertNotIn("letter", body)
        self.assertEqual(app.get_unlock(token)["status"], "checkout_open")

    def test_stripe_session_id_unlocks_only_when_paid(self):
        receipt = self._submit().get_json()["receipt"]
        token = app.mint_unlock_token(receipt["hash"], "demand_pack")
        app.store_unlock(
            token,
            receipt["hash"],
            "demand_pack",
            "checkout_open",
            stripe_session_id="cs_test_real_session_001",
        )
        app.PAYMENTS_MODE = "stripe"
        app.STRIPE_SECRET_KEY = "sk_test_dummy"

        unpaid = {
            "id": "cs_test_real_session_001",
            "payment_status": "unpaid",
            "metadata": {"unlock_token": token, "product_id": "demand_pack", "receipt_hash": receipt["hash"]},
            "client_reference_id": token,
        }
        with mock.patch.object(app, "fetch_stripe_checkout_session", return_value=unpaid):
            page = self.c.get(f"/unlock/{token}?session_id=cs_test_real_session_001")
            self.assertEqual(page.status_code, 200)
            self.assertEqual(app.get_unlock(token)["status"], "checkout_open")

        paid = {
            "id": "cs_test_real_session_001",
            "payment_status": "paid",
            "metadata": {"unlock_token": token, "product_id": "demand_pack", "receipt_hash": receipt["hash"]},
            "client_reference_id": token,
        }
        with mock.patch.object(app, "fetch_stripe_checkout_session", return_value=paid):
            with mock.patch.object(app, "generate_demand_letter", return_value="DEMAND LETTER"):
                page = self.c.get(f"/unlock/{token}?session_id=cs_test_real_session_001")
                self.assertEqual(page.status_code, 200)
                self.assertEqual(app.get_unlock(token)["status"], "paid")
                fulfilled = self.c.post(
                    f"/unlock/{token}",
                    json={
                        "description": "Automated tenant screening denied my rental with no adverse action notice."
                    },
                    headers={"Accept": "application/json"},
                )
                self.assertEqual(fulfilled.status_code, 200, fulfilled.get_data(as_text=True))
                self.assertEqual(fulfilled.get_json()["letter"], "DEMAND LETTER")

    def test_stripe_session_for_other_token_rejected(self):
        receipt = self._submit().get_json()["receipt"]
        token = app.mint_unlock_token(receipt["hash"], "demand_pack")
        app.store_unlock(
            token,
            receipt["hash"],
            "demand_pack",
            "checkout_open",
            stripe_session_id="cs_test_bound_session",
        )
        app.PAYMENTS_MODE = "stripe"
        app.STRIPE_SECRET_KEY = "sk_test_dummy"
        foreign = {
            "id": "cs_test_foreign_session",
            "payment_status": "paid",
            "metadata": {"unlock_token": "someone-else", "product_id": "demand_pack", "receipt_hash": receipt["hash"]},
            "client_reference_id": "someone-else",
        }
        with mock.patch.object(app, "fetch_stripe_checkout_session", return_value=foreign):
            self.c.get(f"/unlock/{token}?session_id=cs_test_foreign_session")
            self.assertEqual(app.get_unlock(token)["status"], "checkout_open")

    def test_demand_letter_body_includes_draft_disclaimer(self):
        """Generated letter itself must carry draft/not-legal-advice — not only site footer."""
        with mock.patch.object(app, "openai_text", return_value=None):
            letter = app.generate_demand_letter(
                platform="SafeRent Test",
                description="Denied rental with no adverse action notice.",
                classification="VIOLATION",
                velaru_domain="housing",
                receipt_hash="testhash001abc",
                reason="No adverse action notice",
            )
        self.assertIn("IMPORTANT — DRAFT ONLY / NOT LEGAL ADVICE", letter)
        self.assertIn("not legal advice", letter.lower())
        self.assertIn("does not create an attorney", letter.lower())
        self.assertTrue(letter.startswith("IMPORTANT — DRAFT ONLY / NOT LEGAL ADVICE"))
        # Fulfillment path must surface the same body (no stripping).
        receipt = self._submit().get_json()["receipt"]
        token = app.mint_unlock_token(receipt["hash"], "demand_pack")
        app.store_unlock(token, receipt["hash"], "demand_pack", "paid")
        with mock.patch.object(app, "openai_text", return_value=None):
            fulfilled = self.c.post(
                f"/unlock/{token}",
                json={"description": "Denied rental with no adverse action notice."},
                headers={"Accept": "application/json"},
            )
        self.assertEqual(fulfilled.status_code, 200, fulfilled.get_data(as_text=True))
        body_letter = fulfilled.get_json()["letter"]
        self.assertIn("IMPORTANT — DRAFT ONLY / NOT LEGAL ADVICE", body_letter)
        print("DEMAND_LETTER_DISCLAIMER_EVIDENCE", {"prefix": body_letter[:80], "len": len(body_letter)})

    def test_demand_disclaimer_not_duplicated_when_model_already_includes_it(self):
        already = (
            "IMPORTANT — DRAFT ONLY / NOT LEGAL ADVICE\n"
            "Model already said draft.\n\n"
            "[DATE]\nSafeRent\n"
        )
        with mock.patch.object(app, "openai_text", return_value=already):
            letter = app.generate_demand_letter(
                "SafeRent", "x", "VIOLATION", "housing", "hash123", "reason"
            )
        self.assertEqual(letter.count("IMPORTANT — DRAFT ONLY / NOT LEGAL ADVICE"), 1)


if __name__ == "__main__":
    unittest.main()
