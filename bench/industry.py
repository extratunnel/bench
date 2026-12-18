# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Industry scenario set: realistic working documents from nine kinds of company, with every private value labelled.

    python3 bench/industry.py            # writes data/industry_heldout.jsonl

Written in December 2026 after the Cloud detector was built and never used to tune it. All people, numbers and
keys are made up; identifiers carry valid check digits (from idgen.py) so validators are exercised for real.
"""
from __future__ import annotations

import json
import os
import random

import idgen as G

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "industry_heldout.jsonl")

FIRST = ["Amara", "Liam", "Sofia", "Hiroshi", "Fatima", "Mateo", "Chloe", "Oluwaseun", "Ingrid", "Rahul", "Mei", "Lucas", "Zainab",
         "Elena", "Kwame", "Anika", "Diego", "Hannah", "Yusuf", "Camille", "Tomasz", "Priya", "Ahmed", "Grace", "Bianca", "Noah",
         "Aisha", "Joon", "Lena", "Rosa", "Ethan", "Nadia", "Pierre", "Siobhan", "Wei", "Leila", "Marcus", "Ana", "Kofi", "Isabel"]
LAST = ["Okafor", "Bennett", "Nakamura", "Haddad", "Rossi", "Lindqvist", "Mensah", "Fernandes", "Kowalski", "Chen", "Dubois",
        "Schmidt", "Garcia", "Ivanova", "Patel", "Kim", "Murphy", "Alvarez", "Novak", "Tanaka", "Silva", "Hughes", "Abdi",
        "Moreau", "Jensen", "Costa", "Reyes", "Byrne", "Yilmaz", "Walsh", "Sato", "Mendes", "Clarke", "Hoffmann", "Farah"]
STREETS = ["Harbour Road", "Elm Street", "Rue de Rivoli", "Calle Mayor", "King Street West", "Orchard Road", "Bahnhofstrasse",
           "Collins Street", "Avenida Paulista", "Marine Drive", "Queen's Avenue", "Maple Lane"]
CITIES = [("London", "SW1A 2AA"), ("Paris", "75001"), ("Madrid", "28013"), ("Toronto", "M5H 2N2"), ("Singapore", "238839"),
          ("Zurich", "8001"), ("Melbourne", "3000"), ("São Paulo", "01310-100"), ("Austin, TX", "78701"), ("Dublin", "D02 X285")]
COMPANIES = ["Northwind Logistics", "Bluepeak Capital", "Halcyon Media Ltd", "Vertex Health Partners", "Sundial Foods GmbH"]


class Doc:
    """Builds text piece by piece and records the character range of every private value."""

    def __init__(self):
        self.parts, self.spans, self.n = [], [], 0

    def t(self, s):
        self.parts.append(s)
        self.n += len(s)
        return self

    def v(self, s, cat, label):
        self.spans.append({"start": self.n, "end": self.n + len(s), "label": label, "cat": cat})
        return self.t(s)

    def done(self):
        return "".join(self.parts), self.spans


def person(r):
    return r.choice(FIRST), r.choice(LAST)


def email(r, f, l, dom=None):
    return "%s.%s@%s" % (f.lower(), l.lower(), dom or r.choice(["gmail.com", "outlook.com", "proton.me", "yahoo.co.uk", "icloud.com"]))


def phone(r):
    return r.choice(["+44 7700 9%05d" % r.randrange(10 ** 5), "+1 (415) 555-%04d" % r.randrange(10 ** 4), "+65 9%03d %04d" % (r.randrange(1000), r.randrange(10 ** 4)),
                     "+49 151 %08d" % r.randrange(10 ** 8), "+33 6 %02d %02d %02d %02d" % tuple(r.randrange(100) for _ in range(4))])


def address(r):
    city, pc = r.choice(CITIES)
    return "%d %s, %s %s" % (r.randrange(2, 240), r.choice(STREETS), city, pc)


def dob(r):
    return "%04d-%02d-%02d" % (r.randrange(1948, 2004), r.randrange(1, 13), r.randrange(1, 29))


def hotel(r):
    f, l = person(r); d = Doc()
    k = r.randrange(3)
    if k == 0:
        d.t("Reservation note - arrival Fri, 2 nights, Deluxe King, rate BAR.\nGuest: ").v(f + " " + l, "PERSON", "guest").t("\nEmail: ").v(email(r, f, l), "EMAIL", "email")
        d.t("\nMobile: ").v(phone(r), "PHONE", "phone").t("\nGuaranteed with card ").v(G.card(r, "space"), "FINANCIAL_ID", "card").t(" exp 0%d/2%d.\n" % (r.randrange(1, 10), r.randrange(7, 10)))
        d.t("Passport on file: ").v(r.choice("CEGKX") + G.digits(r, 8), "GOV_ID", "passport").t(". Loyalty no. ").v("GLD" + G.digits(r, 9), "OTHER_ID", "loyalty")
        d.t(". Late check-in, allergic to feathers - hypoallergenic pillows please.")
    elif k == 1:
        d.t("Hi team, guest in 1412 (").v(f + " " + l, "PERSON", "guest").t(") left a laptop. Courier it to her home: ").v(address(r), "ADDRESS", "address")
        d.t(". She asked us to call ").v(phone(r), "PHONE", "phone").t(" before sending. Charge shipping to the card on the folio.")
    else:
        d.t("Can you write a warm apology email to ").v(f + " " + l, "PERSON", "guest").t(" (").v(email(r, f, l), "EMAIL", "email")
        d.t(")? Booking ").v("HX-" + G.rand(r, 6, G.U + G.D), "OTHER_ID", "booking").t(" - the spa was closed during her stay and she is a Platinum member, no. ")
        d.t("").v(G.digits(r, 10), "OTHER_ID", "loyalty").t(". Offer 5,000 bonus points.")
    return d


def hospital(r):
    f, l = person(r); df, dl = person(r); d = Doc()
    k = r.randrange(3)
    if k == 0:
        d.t("DISCHARGE SUMMARY\nPatient: ").v(l.upper() + ", " + f, "PERSON", "patient").t("   MRN: ").v(G.digits(r, 8), "OTHER_ID", "mrn")
        d.t("   DOB: ").v(dob(r), "DATE", "dob").t("\nNHS no: ").v(G.uk_nhs(r), "GOV_ID", "nhs").t("\nAttending: Dr ").v(df + " " + dl, "PERSON", "doctor")
        d.t("\nDiagnosis: community-acquired pneumonia (J18.9); type 2 diabetes (E11.9).\nPlan: amoxicillin 500 mg TDS x5 days. GP follow-up in 2 weeks.\nNext of kin: ")
        d.v(r.choice(FIRST) + " " + l, "PERSON", "kin").t(", ").v(phone(r), "PHONE", "phone")
    elif k == 1:
        d.t("Summarise for the referral letter: 67yo pt ").v(f + " " + l, "PERSON", "patient").t(", DOB ").v(dob(r), "DATE", "dob")
        d.t(", insurance member ID ").v(G.rand(r, 3, G.U) + G.digits(r, 7), "OTHER_ID", "member").t(". Hx of COPD (J44.9), admitted with exacerbation, ")
        d.t("discharged on prednisolone taper. Lives at ").v(address(r), "ADDRESS", "address").t(", contact ").v(email(r, f, l), "EMAIL", "email").t(".")
    else:
        d.t("Lab result for ").v(f + " " + l, "PERSON", "patient").t(" (MRN ").v(G.digits(r, 7), "OTHER_ID", "mrn")
        d.t("): HbA1c 8.1%, eGFR 54. Flag to Dr. ").v(dl, "PERSON", "doctor").t(" and book a diabetes nurse review.")
    return d


def bank_kyc(r):
    f, l = person(r); d = Doc()
    k = r.randrange(3)
    if k == 0:
        d.t("KYC review - new premium account\nName: ").v(f + " " + l, "PERSON", "customer").t("\nDate of birth: ").v(dob(r), "DATE", "dob")
        d.t("\nSSN: ").v(G.us_ssn(r), "GOV_ID", "ssn").t("\nAddress: ").v(address(r), "ADDRESS", "address").t("\nEmployer: ").v(r.choice(COMPANIES), "ORG", "employer")
        d.t("\nFunding account: routing ").v(G.aba(r), "FINANCIAL_ID", "routing").t(", account ").v(G.digits(r, 10), "FINANCIAL_ID", "account")
        d.t("\nSource of funds: salary and sale of property. PEP check: negative.")
    elif k == 1:
        d.t("Please check this onboarding for sanctions risk: ").v(f + " " + l, "PERSON", "customer").t(", NI number ").v(G.uk_nino(r), "GOV_ID", "nino")
        d.t(", IBAN ").v(G.iban(r, "GB"), "FINANCIAL_ID", "iban").t(", transfers of 9,500 GBP weekly to ").v(G.iban(r, "DE"), "FINANCIAL_ID", "iban").t(".")
    else:
        d.t("Customer ").v(f + " " + l, "PERSON", "customer").t(" (Aadhaar ").v(G.in_aadhaar(r, True), "GOV_ID", "aadhaar").t(", PAN ").v(G.in_pan(r), "GOV_ID", "pan")
        d.t(") disputes a debit of 42,000 INR. Draft a reply to ").v(email(r, f, l), "EMAIL", "email").t(" explaining the chargeback timeline.")
    return d


def payments(r):
    f, l = person(r); d = Doc()
    k = r.randrange(2)
    if k == 0:
        d.t('{"event":"charge.failed","customer":{"name":"').v(f + " " + l, "PERSON", "name").t('","email":"').v(email(r, f, l), "EMAIL", "email")
        d.t('"},"card":{"number":"').v(G.card(r, "plain"), "FINANCIAL_ID", "card").t('","cvc":"').v(G.digits(r, 3), "FINANCIAL_ID", "cvv")
        d.t('","exp":"0%d/2%d"},"ip":"' % (r.randrange(1, 10), r.randrange(7, 10))).v(G.ipv4(r), "NETWORK", "ip").t('","decline_code":"insufficient_funds"}\nWhy did this fail and what should support tell the customer?')
    else:
        d.t("Chargeback 4837 on card ending ").t(G.digits(r, 4)).t(". Cardholder ").v(f + " " + l, "PERSON", "name").t(" says she never received order ")
        d.v("#" + G.digits(r, 7), "OTHER_ID", "order").t(". Full PAN from the processor: ").v(G.card(r, "dash"), "FINANCIAL_ID", "card").t(". Draft our representment letter.")
    return d


def support(r):
    f, l = person(r); d = Doc()
    k = r.randrange(3)
    if k == 0:
        d.t("Ticket #").v(G.digits(r, 6), "OTHER_ID", "ticket").t(" from ").v(f + " " + l, "PERSON", "customer").t(" <").v(email(r, f, l), "EMAIL", "email")
        d.t(">:\n\"hi, my order never arrived and nobody answers at your number. I'm at ").v(address(r), "ADDRESS", "address").t(", call me on ").v(phone(r), "PHONE", "phone").t(" pls\"\nClassify urgency and suggest a reply.")
    elif k == 1:
        u = (f[0] + l).lower() + str(r.randrange(10, 99))
        d.t("User ").v(u, "USERNAME", "username").t(" can't log in after a password reset. Last login from ").v(G.ipv4(r), "NETWORK", "ip").t(". Their account email is ")
        d.v(email(r, f, l), "EMAIL", "email").t(". Steps to fix?")
    else:
        d.t("chat transcript: customer says her name is ").v(f.lower() + " " + l.lower(), "PERSON", "customer").t(" and her phone is ").v(phone(r), "PHONE", "phone")
        d.t(", wants refund for order ").v("A" + G.digits(r, 8), "OTHER_ID", "order").t(". summarise for the refund team.")
    return d


def code(r):
    d = Doc()
    k = r.randrange(3)
    S = G.SECRETS
    if k == 0:
        d.t("# config.py - why does boto3 say access denied?\nAWS_ACCESS_KEY_ID = \"").v(S["aws_access_key"](r), "SECRET", "aws_key").t("\"\nAWS_SECRET_ACCESS_KEY = \"")
        d.v(S["aws_secret_key"](r), "SECRET", "aws_secret").t("\"\nBUCKET = \"acme-prod-invoices\"\n")
    elif k == 1:
        f, l = person(r)
        d.t("// test fixture\nconst user = { name: \"").v(f + " " + l, "PERSON", "name").t("\", email: \"").v(email(r, f, l, "acme.io"), "EMAIL", "email").t("\" };\n")
        d.t("const stripe = new Stripe(\"").v("sk_live_" + G.rand(r, 24, G.U + G.D + "abcdefghijklmnopqrstuvwxyz"), "SECRET", "stripe").t("\");\n// refactor this to async/await")
    else:
        d.t("DATABASE_URL=postgres://app:").v(G.rand(r, 14, G.U + G.D + "abcdefghijk"), "SECRET", "db_password").t("@db.internal:5432/prod\nGITHUB_TOKEN=")
        d.v(S["github_pat"](r), "SECRET", "github").t("\nOPENAI_API_KEY=").v("sk-proj-" + G.rand(r, 48, G.U + G.D + "abcdefghijklmnopqrstuvwxyz_-"), "SECRET", "openai")
        d.t("\n# docker compose won't start, what's wrong?")
    return d


def agent(r):
    f, l = person(r); d = Doc()
    k = r.randrange(2)
    if k == 0:
        d.t('tool_result: crm.lookup_customer -> {"id":"').v("cus_" + G.rand(r, 14, G.U + G.D + "abcdefghijklmnopqrstuvwxyz"), "OTHER_ID", "crm_id").t('","full_name":"').v(f + " " + l, "PERSON", "name")
        d.t('","phone":"').v(phone(r), "PHONE", "phone").t('","billing_address":"').v(address(r), "ADDRESS", "address").t('","plan":"enterprise","mrr":4200}')
    else:
        d.t("SELECT name, email, ssn FROM customers WHERE churn_risk > 0.8;\n| name | email | ssn |\n| ").v(f + " " + l, "PERSON", "name").t(" | ")
        d.v(email(r, f, l), "EMAIL", "email").t(" | ").v(G.us_ssn(r), "GOV_ID", "ssn").t(" |\nWrite a retention email for each row.")
    return d


def insurance(r):
    f, l = person(r); d = Doc()
    d.t("Claim ").v("CLM-" + G.digits(r, 8), "OTHER_ID", "claim").t(" - policyholder ").v(f + " " + l, "PERSON", "holder").t(", DOB ").v(dob(r), "DATE", "dob")
    d.t(". Rear-end collision on 14 Nov, other driver ").v(" ".join(person(r)), "PERSON", "third_party").t(". Pay out to ").v(G.iban(r, r.choice(["FR", "ES", "NL", "IE"])), "FINANCIAL_ID", "iban")
    d.t(". Assess fraud indicators and estimate reserve.")
    return d


def global_saas(r):
    f, l = person(r); d = Doc()
    k = r.randrange(4)
    if k == 0:
        d.t("Brazilian customer ").v(f + " " + l, "PERSON", "name").t(", CPF ").v(G.br_cpf(r, True), "GOV_ID", "cpf").t(", asks under LGPD for a copy of all data we hold. Draft the response.")
    elif k == 1:
        d.t("Singapore user ").v(f + " " + l, "PERSON", "name").t(" (NRIC ").v(G.sg_nric(r), "GOV_ID", "nric").t(") wants her account deleted; contact ").v(email(r, f, l), "EMAIL", "email").t(".")
    elif k == 2:
        d.t("Canadian applicant ").v(f + " " + l, "PERSON", "name").t(", SIN ").v(G.ca_sin(r), "GOV_ID", "sin").t(", phone ").v(phone(r), "PHONE", "phone").t(". Score the credit application.")
    else:
        d.t("Spanish contractor ").v(f + " " + l, "PERSON", "name").t(", DNI ").v(G.es_dni(r), "GOV_ID", "dni").t(", IBAN ").v(G.iban(r, "ES"), "FINANCIAL_ID", "iban").t(". Prepare the invoice.")
    return d


INDUSTRIES = {"hotel": hotel, "hospital": hospital, "bank_kyc": bank_kyc, "payments": payments, "support": support,
              "code": code, "agent_tools": agent, "insurance": insurance, "global_saas": global_saas}


def main(per=40, seed=2612):
    r = random.Random(seed)
    rows = []
    for ind, fn in INDUSTRIES.items():
        for i in range(per):
            text, spans = fn(r).done()
            rows.append({"id": "ind-%s-%03d" % (ind, i), "dataset": "industry", "industry": ind, "split": "heldout", "text": text, "spans": spans})
    with open(OUT, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("wrote %s: %d documents, %d labelled values" % (OUT, len(rows), sum(len(x["spans"]) for x in rows)))


if __name__ == "__main__":
    main()
