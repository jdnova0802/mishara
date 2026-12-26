"""PECOS × LEIE sieve: PAC clustering says no; filter never says UNPAID."""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pecos_leie as sieve  # noqa: E402


def leie_row(**kw):
    base = {
        "LASTNAME": "",
        "FIRSTNAME": "",
        "MIDNAME": "",
        "CITY": "X",
        "STATE": "NY",
        "ZIP": "10001",
        "NPI": "0000000000",
        "EXCLTYPE": "1128a1",
        "EXCLDATE": "20200120",
        "REINDATE": "",
        "DOB": "19500101",
        "ADDRESS": "1 MAIN",
        "GENERAL": "BUS OWNER/EXEC",
        "SPECIALTY": "NURSING HOME",
    }
    base.update(kw)
    return base


def owner_row(**kw):
    base = {
        "ENROLLMENT ID": "E1",
        "TYPE - OWNER": "I",
        "ROLE TEXT - OWNER": "5% OR GREATER DIRECT OWNERSHIP INTEREST",
        "ASSOCIATION DATE - OWNER": "01/01/2010",
        "FIRST NAME - OWNER": "",
        "MIDDLE NAME - OWNER": "",
        "LAST NAME - OWNER": "",
        "TITLE - OWNER": "",
        "ASSOCIATE ID - OWNER": "PAC1",
        "PERCENTAGE OWNERSHIP": "8.5",
        "ZIP CODE - OWNER": "",
    }
    base.update(kw)
    return base


def enroll(eid, ccn, state="NY", name="FAC"):
    return {
        "ENROLLMENT ID": eid,
        "CCN": ccn,
        "STATE": state,
        "ORGANIZATION NAME": name,
        "DOING BUSINESS AS NAME": name,
    }


def pay(ccn, amt):
    return {"PRVDR_ID": ccn, "TOT_MDCR_PYMT_AMT": str(amt)}


def run(leie, owners, enrolls, pays, **kw):
    return sieve.sieve(
        leie,
        owners,
        enrolls,
        pays,
        pay_ccn_col="PRVDR_ID",
        pay_amt_col="TOT_MDCR_PYMT_AMT",
        **kw,
    )


class PecosLeieTests(unittest.TestCase):
    def test_chain_pac_is_drop_not_residue(self):
        leie = [leie_row(LASTNAME="MITCHELL", FIRSTNAME="JOHN")]
        owners = []
        enrolls = []
        pays = []
        for i in range(5):
            eid = f"E{i}"
            ccn = f"33580{i}"
            owners.append(
                owner_row(
                    **{
                        "ENROLLMENT ID": eid,
                        "FIRST NAME - OWNER": "JOHN",
                        "LAST NAME - OWNER": "MITCHELL",
                        "ASSOCIATE ID - OWNER": "PACCHAIN",
                        "ROLE TEXT - OWNER": "CORPORATE OFFICER",
                        "PERCENTAGE OWNERSHIP": "0",
                    }
                )
            )
            enrolls.append(enroll(eid, ccn, name=f"CHAIN {i}"))
            pays.append(pay(ccn, 2_000_000))
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.residue, 0)
        self.assertEqual(out.funnel.chain_pac_dropped, 1)
        self.assertEqual(out.chain[0].word, "DROP")
        self.assertEqual(out.chain[0].drop_reason, "pac_ccn_cap")
        self.assertEqual(out.chain[0].n_ccn_pac, 5)
        self.assertNotEqual(out.chain[0].word, "UNPAID")

    def test_unique_owner_is_residue_never_unpaid(self):
        leie = [leie_row(LASTNAME="WALKER", FIRSTNAME="PRUDENCE", MIDNAME="F")]
        owners = [
            owner_row(
                **{
                    "FIRST NAME - OWNER": "PRUDENCE",
                    "MIDDLE NAME - OWNER": "F",
                    "LAST NAME - OWNER": "WALKER",
                }
            )
        ]
        enrolls = [enroll("E1", "335838")]
        pays = [pay("335838", 11_107_634)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.residue, 1)
        hit = out.residue[0]
        self.assertEqual(hit.word, "RESIDUE")
        self.assertNotEqual(hit.word, "UNPAID")
        blob = json.dumps(out.as_dict())
        self.assertNotIn("UNPAID", [p["word"] for p in out.as_dict()["residue"]])
        self.assertFalse(out.as_dict()["same_person"])
        self.assertEqual(out.as_dict()["word_never"], "UNPAID")
        self.assertIn("11107634", blob.replace(".0", ""))

    def test_hold_names_never_residue(self):
        leie = [leie_row(LASTNAME="JORDAN", FIRSTNAME="DELORES")]
        owners = [
            owner_row(
                **{
                    "FIRST NAME - OWNER": "DELORES",
                    "LAST NAME - OWNER": "JORDAN",
                    "PERCENTAGE OWNERSHIP": "100",
                }
            )
        ]
        enrolls = [enroll("E1", "360001")]
        pays = [pay("360001", 9_000_000)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.residue, 0)
        self.assertEqual(out.funnel.hold_dropped, 1)
        self.assertEqual(out.residue, [])

    def test_middle_mismatch_drops(self):
        leie = [leie_row(LASTNAME="SMITH", FIRSTNAME="PAT", MIDNAME="A")]
        owners = [
            owner_row(
                **{
                    "FIRST NAME - OWNER": "PAT",
                    "MIDDLE NAME - OWNER": "B",
                    "LAST NAME - OWNER": "SMITH",
                }
            )
        ]
        enrolls = [enroll("E1", "100001")]
        pays = [pay("100001", 2_000_000)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.residue, 0)

    def test_below_pay_floor_drops(self):
        leie = [leie_row(LASTNAME="LEE", FIRSTNAME="KIM")]
        owners = [owner_row(**{"FIRST NAME - OWNER": "KIM", "LAST NAME - OWNER": "LEE"})]
        enrolls = [enroll("E1", "100002")]
        pays = [pay("100002", 50_000)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.ownerclass_1m, 0)
        self.assertEqual(out.funnel.residue, 0)

    def test_not_ownerclass_drops(self):
        leie = [
            leie_row(
                LASTNAME="NGUYEN",
                FIRSTNAME="ANN",
                GENERAL="INDIVIDUAL",
                SPECIALTY="NURSE/NURSES AIDE",
            )
        ]
        owners = [
            owner_row(**{"FIRST NAME - OWNER": "ANN", "LAST NAME - OWNER": "NGUYEN"})
        ]
        enrolls = [enroll("E1", "100003")]
        pays = [pay("100003", 3_000_000)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.ownerclass, 0)
        self.assertEqual(out.funnel.residue, 0)

    def test_boarding_home_is_not_ownerclass(self):
        self.assertFalse(
            sieve.is_ownerclass("EMPLOYEE - PRIVATE S", "BOARDING HOME")
        )
        self.assertTrue(sieve.is_ownerclass("BUS OWNER/EXEC", "PHARMACY"))
        self.assertTrue(sieve.is_ownerclass("HOME HEALTH AGENCY", "OWNER/OPERATOR"))

    def test_individual_zip_is_not_a_join_key(self):
        leie = [leie_row(LASTNAME="COLE", FIRSTNAME="RITA", ZIP="11367")]
        owners = [
            owner_row(
                **{
                    "FIRST NAME - OWNER": "RITA",
                    "LAST NAME - OWNER": "COLE",
                    "ZIP CODE - OWNER": "",
                }
            )
        ]
        enrolls = [enroll("E1", "100004")]
        pays = [pay("100004", 2_000_000)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.funnel.with_zip, 0)
        self.assertEqual(out.funnel.residue, 1)

    def test_duplicate_leie_name_not_unique(self):
        leie = [
            leie_row(LASTNAME="JONES", FIRSTNAME="DAVID", CITY="A"),
            leie_row(LASTNAME="JONES", FIRSTNAME="DAVID", CITY="B", EXCLDATE="20100120"),
        ]
        owners = [
            owner_row(**{"FIRST NAME - OWNER": "DAVID", "LAST NAME - OWNER": "JONES"})
        ]
        enrolls = [enroll("E1", "100005")]
        pays = [pay("100005", 2_000_000)]
        out = run(leie, owners, enrolls, pays, require_unique=True)
        self.assertEqual(out.funnel.residue, 0)

    def test_npi_on_leie_is_carried_not_confirmed(self):
        leie = [
            leie_row(
                LASTNAME="PIERCE",
                FIRSTNAME="WILLIAM",
                MIDNAME="HENRY",
                NPI="1104079383",
            )
        ]
        owners = [
            owner_row(
                **{
                    "FIRST NAME - OWNER": "WILLIAM",
                    "LAST NAME - OWNER": "PIERCE",
                    "MIDDLE NAME - OWNER": "",
                }
            )
        ]
        enrolls = [enroll("E1", "150166", state="IN")]
        pays = [pay("150166", 4_848_320)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.residue[0].npi, "1104079383")
        self.assertEqual(out.residue[0].word, "RESIDUE")

    def test_cli_json_never_unpaid(self):
        with tempfile.TemporaryDirectory() as td:
            def w(name, fieldnames, rows):
                path = os.path.join(td, name)
                with open(path, "w", newline="") as fh:
                    wr = __import__("csv").DictWriter(fh, fieldnames=fieldnames)
                    wr.writeheader()
                    wr.writerows(rows)
                return path

            leie_path = w(
                "leie.csv",
                list(leie_row().keys()),
                [leie_row(LASTNAME="WALKER", FIRSTNAME="PRUDENCE")],
            )
            own_path = w(
                "own.csv",
                list(owner_row().keys()),
                [
                    owner_row(
                        **{
                            "FIRST NAME - OWNER": "PRUDENCE",
                            "LAST NAME - OWNER": "WALKER",
                        }
                    )
                ],
            )
            enr_path = w("enr.csv", list(enroll("E1", "1").keys()), [enroll("E1", "335001")])
            pay_path = w("pay.csv", ["PRVDR_ID", "TOT_MDCR_PYMT_AMT"], [pay("335001", 2e6)])
            buf = io.StringIO()
            old = sys.stdout
            sys.stdout = buf
            try:
                rc = sieve.main(
                    [
                        "--leie",
                        leie_path,
                        "--owners",
                        own_path,
                        "--enroll",
                        enr_path,
                        "--pay",
                        pay_path,
                        "--program",
                        "snf",
                        "--json",
                    ]
                )
            finally:
                sys.stdout = old
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertEqual(data["spec"], "gate-pecos-leie-v1")
            self.assertEqual(data["word_never"], "UNPAID")
            self.assertFalse(data["same_person"])
            self.assertEqual(data["funnel"]["residue"], 1)
            self.assertEqual(data["residue"][0]["word"], "RESIDUE")

    def test_assoc_before_exclusion_timing(self):
        leie = [leie_row(LASTNAME="DIAZ", FIRSTNAME="LUZ", EXCLDATE="20200320")]
        owners = [
            owner_row(
                **{
                    "FIRST NAME - OWNER": "LUZ",
                    "LAST NAME - OWNER": "DIAZ",
                    "ASSOCIATION DATE - OWNER": "08/27/2001",
                }
            )
        ]
        enrolls = [enroll("E1", "100006")]
        pays = [pay("100006", 2_000_000)]
        out = run(leie, owners, enrolls, pays)
        self.assertEqual(out.residue[0].facilities[0].timing, "SINCE_BEFORE")
        self.assertEqual(out.residue[0].excldate, date(2020, 3, 20).isoformat())


if __name__ == "__main__":
    unittest.main()
