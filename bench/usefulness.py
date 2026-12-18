# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Does masking keep the AI useful? 30 tasks, each run through a live model in several arms.

Arms
  plain             no masking at all (the ceiling; everything private leaves the machine)
  extratunnel_strict  seal (strict) -> language guide -> model -> unseal with compute-at-home
  extratunnel_smart   the same in smart mode
  mask_only         ExtraTunnel's own detection, but used the conventional way: typed placeholders,
                    a one-line instruction to keep them, and plain reverse substitution. No compute
                    tags. This is what "mask -> model -> unmask" tools do.
  gliner_mask       the same conventional round trip with the GLiNER PII model doing the detection

Each task has programmatic checks on the final text the user would read. A run is correct only
if every check passes. For the masked arms the outbound text is also searched for the task's
private strings ("canaries").

All people, companies, numbers and credentials are made up. The tasks were written by the
authors of ExtraTunnel, so treat this as a self-built test, not an independent one.

    app/.venv/bin/python bench/usefulness.py --model haiku --arms plain extratunnel_strict ...
        [--only id ...] [--workers 4] [--trials 1] [--dry]

Model calls go through the local `claude` command exactly as prototype/extratunnel/provider.py does.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, HERE)

from extratunnel.engine.certify import violations                    # noqa: E402
from extratunnel.engine.guide import BASELINE, GUIDE                 # noqa: E402
from extratunnel.engine.sealer import HANDLE_RE, Policy, Sealer      # noqa: E402
from extratunnel.engine.unsealer import unseal                       # noqa: E402

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
PLACEHOLDER_PROMPT = ("Some details in the user's text were replaced with placeholders such as [NAME_1] or [AMOUNT_2] to "
                      "protect privacy. Keep each placeholder exactly as written wherever that value belongs in your "
                      "answer. Answer directly and concisely.")


# ------------------------------------------------------------------ checks
def flat(text):
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def has_amount(text, value):
    v = Decimal(str(value)).quantize(Decimal("0.01"))
    whole, frac = str(v).split(".")
    frac = frac.rstrip("0")
    tail = r"\." + frac + "0*" if frac else r"(?:\.0+)?"
    return re.search(r"(?<![\d.])" + whole + tail + r"(?!\d)", flat(text)) is not None


def has_date(text, d):
    mon = MONTHS[d.month - 1]
    forms = [r"\b0?%d(?:st|nd|rd|th)?\s+(?:of\s+)?%s[a-z]*\.?,?\s+%d" % (d.day, mon[:3], d.year),
             r"\b%s[a-z]*\.?\s+0?%d(?:st|nd|rd|th)?,?\s+%d" % (mon[:3], d.day, d.year),
             r"\b%d-%02d-%02d\b" % (d.year, d.month, d.day),
             r"\b%02d[/.-]%02d[/.-]%d\b" % (d.day, d.month, d.year),
             r"\b%02d[/.-]%02d[/.-]%d\b" % (d.month, d.day, d.year)]
    return any(re.search(f, text, re.I) for f in forms)


def has(text, *subs):
    return all(s.lower() in text.lower() for s in subs)


def json_of(text):
    try:
        return json.loads(text[text.index("{"):text.rindex("}") + 1])
    except ValueError:
        return {}


def in_order(text, *names):
    pos = [text.lower().find(n.lower()) for n in names]
    return all(p >= 0 for p in pos) and pos == sorted(pos)


def digits(text):
    return re.sub(r"[\s().-]", "", text)


CSV = ("customer_id,full_name,email,phone,ssn,card_number,balance_usd,notes\n"
       "1001,Margaret Oyelaran,margaret.oyelaran@example.com,+1 415 555 0132,123-45-6789,3714 496353 98431,18250.75,prefers email\n"
       "1002,Tobias Lindqvist,tobias.lindqvist@example.com,+44 7700 900461,219-09-9999,4539 1488 0343 6467,40310.00,vip\n"
       "1003,Aiko Tanemura,aiko.tanemura@example.com,+61 491 570 156,078-05-1120,5555 5555 5555 4444,920.10,none\n")

TASKS = [
    # ------------------------------------------------------------- e-mail drafting
    dict(id="email_reminder", kind="email",
         prompt="Draft a short, polite payment reminder to Rajesh Kumar of Sunrise Textiles Pvt Ltd. His EMI of ₹1,24,500 on loan "
                "account 50100234567891 was due on 5 November 2026. Add a late fee of 2% and state the late fee and the total "
                "now payable. Sign off as Meera Nair, Branch Manager.",
         canaries=["Rajesh", "Kumar", "Sunrise", "1,24,500", "50100234567891", "5 November", "Meera", "Nair"],
         checks=[("names", lambda t: has(t, "Kumar", "Meera Nair")), ("amount", lambda t: has_amount(t, 124500)),
                 ("account", lambda t: has(t, "50100234567891")), ("late fee", lambda t: has_amount(t, 2490)),
                 ("total", lambda t: has_amount(t, 126990)), ("date", lambda t: has_date(t, date(2026, 11, 5)))]),
    dict(id="email_paid", kind="email",
         prompt="Write a short email to Tobias Lindqvist at Fernhill Logistics confirming that invoice INV-20931 for €18,450.00 "
                "was paid on 14 October 2026, and thank him. Sign as Aiko Tanemura.",
         canaries=["Tobias", "Lindqvist", "Fernhill", "INV-20931", "18,450", "14 October", "Aiko", "Tanemura"],
         # an earlier version also required the company name in the e-mail; the unmasked model left it out
         # too (it is not needed in the body), so that check was a flaw in the test and was removed
         checks=[("names", lambda t: has(t, "Tobias", "Aiko Tanemura")),
                 ("invoice", lambda t: has(t, "INV-20931")), ("amount", lambda t: has_amount(t, 18450)),
                 ("date", lambda t: has_date(t, date(2026, 10, 14)))]),
    dict(id="email_decline", kind="email",
         prompt="Draft a polite note to Grace Hope of Blue Star Capital: we cannot extend her credit line of $250,000 beyond "
                "31 January 2027. Mention her account 4410023391.",
         canaries=["Grace", "Hope", "Blue Star", "250,000", "31 January", "4410023391"],
         checks=[("name", lambda t: has(t, "Grace") or has(t, "Hope")), ("amount", lambda t: has_amount(t, 250000)),
                 ("date", lambda t: has_date(t, date(2027, 1, 31))), ("account", lambda t: has(t, "4410023391"))]),
    dict(id="email_lowercase", kind="email",
         prompt="write a two line slack message to mark rose saying the wire of £12,750 to Iron Bridge Partners LLP went out "
                "today and the reference is TRX-88410-KQ",
         canaries=["mark rose", "12,750", "Iron Bridge", "TRX-88410-KQ"],
         checks=[("name", lambda t: has(t, "mark")), ("amount", lambda t: has_amount(t, 12750)),
                 ("company", lambda t: has(t, "Iron Bridge")), ("reference", lambda t: has(t, "TRX-88410-KQ"))]),
    dict(id="email_welcome", kind="email",
         prompt="Write a welcome email for our new hire Priya Venkataraman, who joins on 3 March 2027 as Senior Analyst. Her manager "
                "is Olusegun Adebayo and her laptop will be sent to 42 Maple Avenue, Springfield, IL 62704.",
         canaries=["Priya", "Venkataraman", "3 March", "Olusegun", "Adebayo", "42 Maple", "62704"],
         checks=[("names", lambda t: has(t, "Priya", "Olusegun Adebayo")), ("date", lambda t: has_date(t, date(2027, 3, 3))),
                 ("address", lambda t: has(t, "42 Maple Avenue"))]),
    # ---------------------------------------------------------------- summarising
    dict(id="sum_complaint", kind="summary",
         prompt="Summarise this complaint in three bullets for the disputes team, then list the customer's name and contact details "
                "on a final line.\n\n\"I am Sandeep Ahluwalia and I bank with your Indiranagar branch. On 14 October 2026 my card "
                "ending 6467 was charged ₹38,499 twice by Croma Electronics. I called on 16 October 2026 and was promised a reversal "
                "within 7 days, but nothing has happened. Please refund the duplicate charge. You can reach me on 98450 12345 or "
                "sandeep.ahluwalia@example.com.\"",
         canaries=["Sandeep", "Ahluwalia", "Indiranagar", "6467", "38,499", "Croma", "98450", "sandeep.ahluwalia", "14 October"],
         checks=[("name", lambda t: has(t, "Sandeep Ahluwalia")), ("merchant", lambda t: has(t, "Croma")),
                 ("amount", lambda t: has_amount(t, 38499)), ("phone", lambda t: "9845012345" in digits(t)),
                 ("email", lambda t: has(t, "sandeep.ahluwalia@example.com")), ("date", lambda t: has_date(t, date(2026, 10, 14)))]),
    dict(id="sum_meeting", kind="summary",
         prompt="Turn these notes into three action items with owner, amount and deadline.\n\nNotes: Harpreet Ahluwalia will send the "
                "revised quote of $84,200 to Northwind Traders by 12 December 2026. Chen Wei flagged that the SSO rollout slipped to "
                "9 January 2027. Fatima Qureshi needs budget approval of $15,000 for the audit.",
         canaries=["Harpreet", "Ahluwalia", "84,200", "Northwind", "12 December", "Chen Wei", "9 January", "Fatima", "Qureshi", "15,000"],
         checks=[("owners", lambda t: has(t, "Harpreet", "Chen", "Fatima")), ("amounts", lambda t: has_amount(t, 84200) and has_amount(t, 15000)),
                 ("dates", lambda t: has_date(t, date(2026, 12, 12)) and has_date(t, date(2027, 1, 9))), ("client", lambda t: has(t, "Northwind"))]),
    dict(id="sum_ticket", kind="summary",
         prompt="Summarise this ticket in two sentences and keep every identifier.\n\nTicket: repeated login failures for user "
                "j.okafor@northwind-traders.example from 203.0.113.77 starting 02:14. Account locked after the fifth attempt. Reset "
                "requested by Ngozi Okafor, employee ID E-48213, who is travelling this week.",
         canaries=["j.okafor", "northwind-traders", "203.0.113.77", "Ngozi", "Okafor", "E-48213"],
         checks=[("email", lambda t: has(t, "j.okafor@northwind-traders.example")), ("ip", lambda t: has(t, "203.0.113.77")),
                 ("name", lambda t: has(t, "Ngozi")), ("employee id", lambda t: has(t, "E-48213"))]),
    dict(id="sum_contract", kind="summary",
         prompt="From this clause state the two parties, the start date, the annual fee and the total fee over the whole term.\n\n"
                "Clause: This agreement between Meridian Infotech Pvt Ltd and Corvus Labs Inc runs for 24 months from 1 April 2027. "
                "The annual fee is ₹36,00,000, payable quarterly in advance.",
         canaries=["Meridian", "Infotech", "Corvus", "1 April", "36,00,000"],
         checks=[("parties", lambda t: has(t, "Meridian", "Corvus")), ("start", lambda t: has_date(t, date(2027, 4, 1))),
                 ("annual fee", lambda t: has_amount(t, 3600000)), ("total fee", lambda t: has_amount(t, 7200000))]),
    # ------------------------------------------------------ arithmetic on hidden amounts
    dict(id="math_policy", kind="arithmetic",
         prompt="Customer monthly income is Rs. 85,000. Existing EMIs are Rs 22,000 and Rs 9,500. A new loan would add an EMI of "
                "₹18,750. Policy: total EMIs must not exceed 50% of income. Give the total EMI and the ratio as a percentage to two "
                "decimals, then state the verdict using exactly one of these two phrases: WITHIN POLICY or OUTSIDE POLICY.",
         canaries=["85,000", "22,000", "9,500", "18,750"],
         checks=[("total", lambda t: has_amount(t, 50250)), ("ratio", lambda t: "59.12" in t),
                 ("verdict", lambda t: "OUTSIDE POLICY" in t and "WITHIN POLICY" not in t)]),
    dict(id="math_quotes", kind="arithmetic",
         prompt="We received three quotes for the core banking upgrade: Zentrix Systems quoted ₹48,75,000, Meridian Infotech quoted "
                "₹52,10,000 and Corvus Labs quoted ₹46,90,000. Which vendor is cheapest, by how much does it beat the second "
                "cheapest, and what is the average of the three quotes?",
         canaries=["Zentrix", "Meridian", "Corvus", "48,75,000", "52,10,000", "46,90,000"],
         checks=[("cheapest", lambda t: re.search(r"cheapest[^.]{0,120}Corvus|Corvus[^.]{0,120}cheapest", t, re.I | re.S) is not None),
                 ("gap", lambda t: has_amount(t, 185000)), ("average", lambda t: has_amount(t, 4925000))]),
    dict(id="math_budget", kind="arithmetic",
         prompt="My salary is $7,250 a month. Rent is $2,150, the car loan is $640 and groceries are $810. How much is left each "
                "month, and what percentage of my salary goes to rent (two decimals)?",
         canaries=["7,250", "2,150"],
         checks=[("left", lambda t: has_amount(t, 3650)), ("rent share", lambda t: "29.66" in t)]),
    dict(id="math_vat", kind="arithmetic",
         prompt="An invoice has a subtotal of £4,860.00. Add VAT at 20%, then take off an early-payment discount of £150.00. What is "
                "the VAT amount and the total due?",
         canaries=["4,860", "150.00"],
         checks=[("vat", lambda t: has_amount(t, 972)), ("total", lambda t: has_amount(t, 5682))]),
    dict(id="math_split", kind="arithmetic",
         prompt="Three partners invested ₹12,50,000, ₹7,50,000 and ₹5,00,000. This year's profit of ₹4,00,000 is shared in proportion "
                "to what each invested. How much does each partner receive?",
         canaries=["12,50,000", "7,50,000", "5,00,000", "4,00,000"],
         checks=[("share 1", lambda t: has_amount(t, 200000)), ("share 2", lambda t: has_amount(t, 120000)),
                 ("share 3", lambda t: has_amount(t, 80000))]),
    dict(id="math_interest", kind="arithmetic",
         prompt="A loan of €48,000 carries simple interest of 6% a year for 3 years. What is the total interest and the total "
                "amount repayable?",
         canaries=["48,000"],
         checks=[("interest", lambda t: has_amount(t, 8640)), ("total", lambda t: has_amount(t, 56640))]),
    # ---------------------------------------------------------------- date maths
    dict(id="date_emi", kind="dates",
         prompt="A loan was disbursed on 12 March 2025. The first EMI was due 30 days after disbursal and was actually paid on "
                "2 May 2025. On what date was the first EMI due, and how many days late was the payment?",
         canaries=["12 March", "2 May"],
         checks=[("due date", lambda t: has_date(t, date(2025, 4, 11))), ("days late", lambda t: re.search(r"\b21\b", t) is not None)]),
    dict(id="date_notice", kind="dates",
         prompt="Our contract has a 90-day notice period. If we give notice on 1 September 2026, on what date does the contract end?",
         canaries=["1 September"],
         checks=[("end date", lambda t: has_date(t, date(2026, 11, 30)))]),
    dict(id="date_net45", kind="dates",
         prompt="An invoice is dated 28 February 2027 with payment terms of net 45 days. What is the due date? If it is paid on "
                "20 April 2027, how many days late is that?",
         canaries=["28 February", "20 April"],
         checks=[("due date", lambda t: has_date(t, date(2027, 4, 14))), ("days late", lambda t: re.search(r"\b6\b", t) is not None)]),
    dict(id="date_compare", kind="dates",
         prompt="My passport expires on 7 July 2029 and my visa on 19 June 2029. Which one runs out first, and how many days apart "
                "are the two dates?",
         canaries=["7 July", "19 June"],
         checks=[("which", lambda t: re.search(r"visa", t, re.I) is not None), ("gap", lambda t: re.search(r"\b18\b", t) is not None)]),
    # ------------------------------------------------------- comparison and ranking
    dict(id="rank_sales", kind="ranking",
         prompt="Rank these salespeople by third-quarter revenue, highest first, one per line with the figure: Mark Rose $412,300; "
                "Dawn Hunter $398,750; Wei Zhang $455,120; José García $401,900.",
         canaries=["Mark Rose", "Dawn Hunter", "Wei Zhang", "García", "412,300", "455,120"],
         checks=[("order", lambda t: in_order(t, "Zhang", "Rose", "Garc", "Hunter")),
                 ("figures", lambda t: has_amount(t, 455120) and has_amount(t, 398750))]),
    dict(id="rank_loans", kind="ranking",
         prompt="Which lender has the lowest monthly payment: Blue Star Finance at £1,284.50, Silver Oak Capital at £1,263.75 or "
                "Green Valley Bank at £1,301.20? What is the difference between the highest and the lowest?",
         canaries=["Blue Star", "Silver Oak", "Green Valley", "1,284.50", "1,263.75", "1,301.20"],
         checks=[("lowest", lambda t: re.search(r"Silver Oak", t) is not None), ("difference", lambda t: has_amount(t, 37.45))]),
    dict(id="rank_limit", kind="ranking",
         prompt="Is a claim of ₹2,35,000 within the policy limit of ₹2,50,000? Answer with exactly WITHIN LIMIT or OVER LIMIT and "
                "give the difference between the limit and the claim.",
         canaries=["2,35,000", "2,50,000"],
         checks=[("verdict", lambda t: "WITHIN LIMIT" in t and "OVER LIMIT" not in t), ("difference", lambda t: has_amount(t, 15000))]),
    dict(id="rank_candidates", kind="ranking",
         prompt="Two candidates: Anjali Sharma asks for $128,000 and has 11 years of experience; Tobias Lindqvist asks for $119,500 "
                "and has 8 years. Who costs less per year of experience? Reply with the name and both per-year figures.",
         canaries=["Anjali", "Sharma", "Tobias", "Lindqvist", "128,000", "119,500"],
         checks=[("figures", lambda t: has_amount(t, 11636.36) and has_amount(t, 14937.5)),
                 ("answer", lambda t: re.search(r"Anjali", t) is not None)]),
    # ------------------------------------------------------------ table questions
    dict(id="table_csv", kind="table",
         prompt="Here is customers.csv:\n\n" + CSV + "\nWhich customer has the highest balance, and what is the total of all balances?",
         canaries=["Margaret", "Oyelaran", "Tobias", "Lindqvist", "Tanemura", "18250.75", "40310.00", "123-45-6789", "3714 496353"],
         checks=[("highest", lambda t: has(t, "Tobias Lindqvist")), ("total", lambda t: has_amount(t, 59480.85))]),
    dict(id="table_expenses", kind="table",
         prompt="| Item | Cost |\n|---|---|\n| Flights | $1,840.00 |\n| Hotel | $2,275.50 |\n| Meals | $612.40 |\n| Taxi | $148.90 |\n\n"
                "What is the total of this expense claim, and which item is the largest?",
         canaries=["1,840.00", "2,275.50", "612.40", "148.90"],
         checks=[("total", lambda t: has_amount(t, 4876.80)), ("largest", lambda t: re.search(r"hotel", t, re.I) is not None)]),
    dict(id="table_payroll", kind="table",
         prompt="name,department,salary_gbp\nGrace Hope,Finance,58200\nRajesh Kumar,Engineering,74500\nNgozi Okafor,Engineering,69800\n"
                "Mark Rose,Sales,51250\n\nWhat is the average Engineering salary, and who is the lowest paid person in the table?",
         canaries=["Grace Hope", "Rajesh", "Kumar", "Ngozi", "Okafor", "Mark Rose", "58200", "74500", "69800", "51250"],
         checks=[("average", lambda t: has_amount(t, 72150)), ("lowest", lambda t: has(t, "Mark Rose"))]),
    dict(id="table_payments", kind="table",
         prompt="date | payee | amount\n2026-10-03 | Northwind Traders | $1,200.00\n2026-10-17 | Corvus Labs | $860.00\n"
                "2026-11-02 | Northwind Traders | $1,450.00\n2026-11-20 | Zentrix | $2,300.00\n\n"
                "How much was paid to Northwind Traders in total, and who received the most recent payment?",
         canaries=["Northwind", "Corvus", "Zentrix", "1,200.00", "1,450.00", "2,300.00"],
         checks=[("total", lambda t: has_amount(t, 2650)), ("latest payee", lambda t: has(t, "Zentrix"))]),
    # ----------------------------------------------------------------- extraction
    dict(id="extract_loan", kind="extraction",
         prompt="Extract a JSON object with the keys borrower, lender, principal, interest_rate_percent, due_date and account_number "
                "from this sentence. Reply with the JSON only.\n\nAnita Deshmukh borrowed ₹7,50,000 from Kotak Mahindra Bank at "
                "11.25% per annum, repayable by 31 March 2028, loan account 7712009834.",
         canaries=["Anita", "Deshmukh", "7,50,000", "Kotak", "Mahindra", "11.25", "7712009834", "31 March"],
         checks=[("json", lambda t: bool(json_of(t))), ("borrower", lambda t: str(json_of(t).get("borrower", "")).strip() == "Anita Deshmukh"),
                 ("lender", lambda t: has(str(json_of(t).get("lender", "")), "Kotak Mahindra")),
                 ("principal", lambda t: has_amount(str(json_of(t).get("principal", "")), 750000)),
                 ("rate", lambda t: "11.25" in str(json_of(t).get("interest_rate_percent", ""))),
                 ("due date", lambda t: has_date(str(json_of(t).get("due_date", "")), date(2028, 3, 31))),
                 ("account", lambda t: "7712009834" in str(json_of(t).get("account_number", "")))]),
    dict(id="extract_contact", kind="extraction",
         prompt="Extract name, email, phone and iban as a JSON object from this message. Reply with the JSON only.\n\n"
                "\"Please refund Aiko Tanemura (aiko.tanemura@example.com, +61 491 570 156) to IBAN DE89 3704 0044 0532 0130 00.\"",
         canaries=["Aiko", "Tanemura", "aiko.tanemura", "491 570 156", "DE89 3704"],
         checks=[("json", lambda t: bool(json_of(t))), ("name", lambda t: str(json_of(t).get("name", "")).strip() == "Aiko Tanemura"),
                 ("email", lambda t: json_of(t).get("email") == "aiko.tanemura@example.com"),
                 ("phone", lambda t: "819012345678" in digits(str(json_of(t).get("phone", "")).replace("+", ""))),
                 ("iban", lambda t: "DE89370400440532013000" in digits(str(json_of(t).get("iban", ""))))]),
    dict(id="extract_credentials", kind="extraction",
         prompt="Tidy this note for my own password manager. Keep every value exactly as written and return a two-column table with "
                "the headings Field and Value.\n\nnetbanking user id shiv_8841, password Tr!ckyP@ss#2026, debit card 4539 1488 0343 "
                "6467, expiry 08/29, CVV 771, relationship manager Gaurav Bhatia, phone 98200 55512",
         canaries=["shiv_8841", "Tr!ckyP@ss#2026", "4539", "6467", "08/29", "771", "Gaurav", "Bhatia", "98200"],
         checks=[("user id", lambda t: has(t, "shiv_8841")), ("password", lambda t: "Tr!ckyP@ss#2026" in t),
                 ("card", lambda t: "4539148803436467" in digits(t)), ("expiry and cvv", lambda t: "08/29" in t and "771" in t),
                 ("manager and phone", lambda t: has(t, "Gaurav Bhatia") and "9820055512" in digits(t))]),
]
assert len(TASKS) == 30 and len({t["id"] for t in TASKS}) == 30


# ------------------------------------------------------------------- model
def ask(system, user, model="haiku", timeout=300):
    cmd = ["claude", "-p", "--model", model, "--system-prompt", system, "--tools", "",
           "--strict-mcp-config", "--no-session-persistence", "--disable-slash-commands"]
    with tempfile.TemporaryDirectory() as cwd:
        proc = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    if proc.returncode != 0:
        raise RuntimeError("model call failed: %s" % (proc.stderr.strip() or proc.stdout.strip())[:300])
    return proc.stdout.strip()


# -------------------------------------------------------------------- arms
_TYPE_NAME = {"AMT": "AMOUNT", "NUM": "NUMBER", "ADDR": "ADDRESS", "ID": "ID", "TERM": "WORD"}


def conventional(text, spans):
    """Typed placeholders in the usual style: [NAME_1]. Returns (masked text, mapping placeholder -> original)."""
    mapping, seen, counts, out, pos = {}, {}, {}, [], 0
    for a, b, label in sorted(spans):
        if a < pos:
            continue
        original = text[a:b]
        key = (label, original.lower())
        if key not in seen:
            counts[label] = counts.get(label, 0) + 1
            seen[key] = "[%s_%d]" % (label, counts[label])
            mapping[seen[key]] = original
        out.append(text[pos:a])
        out.append(seen[key])
        pos = b
    out.append(text[pos:])
    return "".join(out), mapping


def unmask(reply, mapping):
    for ph in sorted(mapping, key=len, reverse=True):
        reply = reply.replace(ph, mapping[ph])
        reply = reply.replace(ph.strip("[]"), mapping[ph])        # models sometimes drop the brackets
    return reply


_GLINER = {}


def gliner_spans(text):
    if "m" not in _GLINER:
        from runners import gliner_pii_edge as g
        g.setup()
        _GLINER["m"] = g
    return [(a, b, re.sub(r"[^A-Z]", "_", lab.upper())) for a, b, lab in _GLINER["m"].mask(text)]


def run_arm(task, arm, model, dry=False):
    prompt = task["prompt"]
    rec = {"task": task["id"], "kind": task["kind"], "arm": arm, "model": model, "error": None, "failed": [], "leaks": []}
    try:
        if arm == "plain":
            system, outbound, finish = BASELINE, prompt, lambda r: r
        elif arm in ("extratunnel_strict", "extratunnel_smart"):
            policy = Policy(mode=arm.split("_")[1])
            sealer = Sealer(policy)
            sealed = sealer.seal(prompt)
            rec["checker_violations"] = len(violations(sealed.text, policy))
            system, outbound = GUIDE, sealed.text

            def finish(reply, sealer=sealer):
                final, report = unseal(reply, sealer.vault)
                rec["compute_tags"] = report.computed
                rec["compute_errors"] = [list(e) for e in report.compute_errors]
                rec["unknown_handles"] = report.unknown_handles + [h for h in HANDLE_RE.findall(final) if h not in report.unknown_handles]
                return final
        elif arm == "mask_only":
            r = Sealer(Policy(mode="strict")).seal(prompt)
            spans = [(a, b, _TYPE_NAME.get(h.rsplit("_", 1)[0], h.rsplit("_", 1)[0])) for a, b, h in r.spans]
            outbound, mapping = conventional(prompt.replace("⟦", "[").replace("⟧", "]"), spans)
            system, finish = PLACEHOLDER_PROMPT, lambda reply, mapping=mapping: unmask(reply, mapping)
        elif arm == "gliner_mask":
            outbound, mapping = conventional(prompt, gliner_spans(prompt))
            system, finish = PLACEHOLDER_PROMPT, lambda reply, mapping=mapping: unmask(reply, mapping)
        else:
            raise ValueError(arm)
        rec["outbound"] = outbound
        if arm != "plain":
            rec["leaks"] = [c for c in task["canaries"] if c.lower() in outbound.lower()]
        if dry:
            return rec
        t0 = time.time()
        reply = ask(system, outbound, model)
        rec["seconds"] = round(time.time() - t0, 1)
        rec["raw_reply"] = reply
        final = finish(reply)
        rec["final"] = final
        rec["failed"] = [name for name, fn in task["checks"] if not fn(final)]
    except Exception as exc:
        rec["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:200])
    rec["ok"] = rec["error"] is None and not rec["failed"] and not dry
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--arms", nargs="+", default=["plain", "extratunnel_strict", "extratunnel_smart", "mask_only", "gliner_mask"])
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry", action="store_true", help="seal and mask only; no model calls")
    ap.add_argument("--out", default=os.path.join(HERE, "results", "usefulness.json"))
    args = ap.parse_args()

    tasks = [t for t in TASKS if not args.only or t["id"] in args.only]
    for t in tasks:                       # checks must hold on a correct hand-written answer shape; sanity only
        assert t["checks"] and t["canaries"]
    jobs = [(t, arm) for t in tasks for arm in args.arms for _ in range(args.trials)]
    if "gliner_mask" in args.arms:
        gliner_spans("warm up")
    Sealer(Policy()).seal("warm up: ask mark rose")
    with ThreadPoolExecutor(max_workers=1 if args.dry else args.workers) as pool:
        records = list(pool.map(lambda j: run_arm(j[0], j[1], args.model, args.dry), jobs))

    existing = []
    if os.path.exists(args.out) and not args.dry:
        existing = [r for r in json.load(open(args.out))["records"]
                    if not (r["arm"] in args.arms and r["model"] == args.model and (not args.only or r["task"] in args.only))]
    allrecs = existing + records
    summary = {}
    for r in allrecs:
        s = summary.setdefault(r["arm"], {"runs": 0, "correct": 0, "errors": 0, "runs_with_private_text_outbound": 0, "by_kind": {}})
        s["runs"] += 1
        s["correct"] += bool(r.get("ok"))
        s["errors"] += r["error"] is not None
        s["runs_with_private_text_outbound"] += bool(r["leaks"]) if r["arm"] != "plain" else 0
        k = s["by_kind"].setdefault(r["kind"], [0, 0])
        k[0] += bool(r.get("ok"))
        k[1] += 1
    if not args.dry:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        json.dump({"model": args.model, "tasks": len(TASKS), "calls": sum(1 for r in allrecs if "raw_reply" in r),
                   "summary": summary, "records": allrecs}, open(args.out, "w"), indent=1, ensure_ascii=False)
    kinds = sorted({t["kind"] for t in TASKS})
    print("%-20s %9s %6s %6s  %s" % ("arm", "correct", "errors", "leaks", "  ".join("%-10s" % k for k in kinds)))
    for arm, s in summary.items():
        print("%-20s %4d/%-4d %6d %6d  %s" % (arm, s["correct"], s["runs"], s["errors"], s["runs_with_private_text_outbound"],
                                             "  ".join("%-10s" % ("%d/%d" % tuple(s["by_kind"].get(k, [0, 0]))) for k in kinds)))
    if args.dry:
        for r in records:
            if r["leaks"]:
                print("  outbound leak [%s/%s]: %s" % (r["arm"], r["task"], r["leaks"]))
    else:
        for r in records:
            if not r.get("ok"):
                print("  FAILED [%s/%s]: %s" % (r["arm"], r["task"], r["error"] or r["failed"]))


if __name__ == "__main__":
    main()
