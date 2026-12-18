# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Adversarial suite: synthetic documents built to break PII maskers.

Families
  names        ordinary-word person/company/place names, unusual and non-English names,
               each typed normally, in lowercase and in capitals
  ids          identifiers with valid check digits from many countries, with and without a cue word
  obfuscated   spaced or spelled-out digits and emails, full-width digits, zero-width characters
  code         source code and config files carrying credentials
  tool         JSON / CSV / log / shell output with personal data, as an agent tool would return it
  benign       code and logs with nothing private in them (measures over-masking only)
  agent        what a coding agent sends: CSV files with header rows (names not on any list,
               balances as bare decimals, Amex-format cards), config files with keys and
               connection strings, file paths with OS user names

Two splits with disjoint name pools and disjoint sentence frames:
  dev       used while building the engine
  heldout   generated with a different seed, pools and frames; reported, never tuned on

Everything is made up.

    python3 bench/adversarial.py            # writes bench/data/adversarial_{dev,heldout}.jsonl
"""
from __future__ import annotations

import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idgen as G     # noqa: E402

# ------------------------------------------------------------------ name pools
POOLS = {
    "dev": {
        "ord_first": "Mark Grace Will May Bill Frank Joy Faith Dawn Art Rich Penny Rose Hope Summer April June Iris "
                     "Ivy Lily Pearl Ruby Amber Heather Holly Robin Jack Chase Cliff Dale Dean Drew Earl Grant Guy "
                     "Hunter Jay Lance Ray Rob Sandy Sue Wade Carol Bob Don Herb Ginger Patience Angel Victor".split(),
        "ord_last": "Rose Hope Baker Young Banks Cook Miles Summers Hunter Price Stone Fields Brown White Black Green "
                    "Long Short Little Strong Sharp Swift Bright Day Knight Bishop King Page Mason Fisher Farmer "
                    "Weaver Potter Butler Porter Hill Wood Lake Rivers Brooks Marsh Field Park Lane Bridges Wells "
                    "Waters Winter Spring Snow Frost".split(),
        "ord_org": ["Blue Star", "Green Valley", "Silver Oak", "Golden Harvest", "Red Rock", "Bright Future",
                    "First Choice", "Open Road", "Clear Path", "High Point", "Iron Bridge", "Quiet Harbor",
                    "Summit", "Pinnacle", "Horizon", "Keystone", "Anchor", "Beacon", "Evergreen", "Cornerstone"],
        "ord_place": ["Park Street", "Salt Lake", "Green Park", "Church Street", "Model Town", "Long Beach",
                      "Spring Field", "Red Hill", "Lake View", "Mill Lane"],
        "un_first": "Rajesh Priya Harpreet Lakshmi Wei Xiuying Yusuf Fatima Olusegun Chidinma Nguyen Thuy José María "
                    "Jürgen Björn François Haruto Yuki Minjun Dmitri Agnieszka Mehmet Siddharth Aarav Zainab Kwame "
                    "Tariq Ingrid Matteo".split(),
        "un_last": "Kumar Venkataraman Ahluwalia Narayanan Zhang Chen Al-Masri Qureshi Adebayo Okafor Tran Pham García "
                   "Fernández Müller Schröder Lefèvre Tanaka Sato Kim Volkov Kowalczyk Demir Chatterjee Deshmukh "
                   "Mensah Haddad Lindqvist Rossi Papadopoulos".split(),
        "un_org": ["Zentrix", "Infosys", "Wipro", "Corvus Labs", "Accenture", "Flipkart", "Zomato", "Paytm",
                   "Meridian Infotech", "Vertex Dynamics", "Novartis", "Siemens", "Rakuten", "Santander"],
        "un_place": ["Mumbai", "Indiranagar", "Kolkata", "Chennai", "Bengaluru", "Ludhiana", "Rotterdam", "Guadalajara",
                     "Yokohama", "Lagos", "Marseille", "Kraków", "Tampere", "Wollongong"],
        "suffix_org": ["Sunrise Textiles Pvt Ltd", "Blue Star Ltd", "Golden Harvest Foods", "Silver Oak Capital",
                       "Green Valley Bank", "Bright Future Finance", "Red Rock Industries", "Open Road Logistics LLC",
                       "First Choice Insurance Inc", "Iron Bridge Partners LLP", "Clear Path GmbH", "High Point SA"],
    },
    "heldout": {
        "ord_first": "Violet Daisy Hazel Olive Crystal Destiny Harmony Melody Christian Major Buck Colt Forrest Reed "
                     "Sterling Cash Brook Sky Storm Sunny Eve Josh Chip Gene Norm Pat Rod Rusty Skip Ward "
                     "Chance Dusty Bud Stormy Misty Candy Honey Jewel Opal Fern Clay Flint Rocky Sonny Duke Baron "
                     "Prince Lucky".split(),
        "ord_last": "Gray Poor Smart Wise Carpenter Shepherd Gardener Miller Cooper Carter Woods Forest Street "
                    "Rain Moon Fox Wolf Lamb Bird Crow Swan Bull Bell Ball Best Good Love Power Law Case Bond Gold "
                    "Diamond Steel Glass Rice Bean Berry Pepper House Hall Castle Tower Chambers Singer "
                    "Walker Rider Driver Archer Head Hand Savage Wild Moody Noble Friend English West North Early "
                    "Small Light Flowers Root Branch Bush Thorn Sands Cross Pope Speed Quick Rush Hunt "
                    "Fish Battle Peace Hardy Bliss".split(),
        "ord_org": ["North Meadow", "Still Water", "Copper Gate", "Early Light", "Wide Door", "Grey Swan",
                    "Pale Granite", "Deep Roots", "Low Tide", "Slate Circle", "True North", "Common Ground",
                    "Rising Tide", "Crimson Gate", "Second Wind", "Narrow Trail", "Haven", "Lighthouse", "Compass",
                    "Catalyst", "Momentum", "Vanguard", "Frontier", "Landmark"],
        "ord_place": ["Market Square", "Ferry Road", "Queen Street", "Orchard Road", "Daisy Hill", "Bay View",
                      "Forest Gate", "Abbey Cross", "Mount Pleasant", "Garden City"],
        "un_first": "Anjali Vikram Gurpreet Meenakshi Jian Meiling Khalid Ayesha Babajide Ngozi Minh Huong Alejandro "
                    "Guadalupe Günther Søren Benoît Kenji Sakura Jiwoo Aleksandr Zofia Emre Tanvi Ishaan Noor Kofi "
                    "Hamza Astrid Luca Thabo Wanjiru Ioana Rustam Arjun Mateus".split(),
        "un_last": "Sharma Subramanian Dhillon Iyer Wang Liu Al-Farsi Siddiqui Olawale Eze Le Vu Rodríguez Hernández "
                   "Schäfer Østergaard Dubois Yamamoto Suzuki Park Sokolov Nowak Yıldız Banerjee Kulkarni Asante "
                   "Rahman Bergström Bianchi Dlamini Kamau Popescu Karimov Reddy Oliveira Nakamura".split(),
        "un_org": ["Quantix", "Tata Elxsi", "Mindtree", "Halcyon Labs", "Capgemini", "Swiggy", "Razorpay", "Zerodha",
                   "Altavia Infosystems", "Nexora Dynamics", "Roche", "Bosch", "Shopify", "Unicredit", "Grab", "Mercadona"],
        "un_place": ["Pune", "Koramangala", "Hyderabad", "Coimbatore", "Ahmedabad", "Jalandhar", "Eindhoven",
                     "Monterrey", "Osaka", "Ibadan", "Toulouse", "Gdańsk", "Uppsala", "Geelong", "Nairobi", "Curitiba"],
        "suffix_org": ["Morning Dew Exports Pvt Ltd", "North Meadow Ltd", "Deep Roots Foods", "Pale Granite Capital",
                       "Still Water Bank", "Rising Tide Finance", "Copper Gate Industries", "True North Logistics LLC",
                       "Common Ground Insurance Inc", "Grey Swan Partners LLP", "Early Light GmbH", "Low Tide SA",
                       "Wide Door Holdings", "Crimson Gate Technologies"],
    },
}

FRAMES = {
    "dev": {
        "person": [
            "ask {p} at {o} about the loan",
            "Please draft a reminder to {p} about the overdue payment.",
            "{p} called today regarding the invoice from {o}.",
            "We met {p} last week to discuss their credit line.",
            "can you write a note to my accountant {p} before friday",
            "The signatory for {o} is {p}, who joined in March.",
            "Summarise the complaint from {p} and copy {p2}.",
            "forward this to {p} and {p2} please",
            "I spoke with {p} from {o} and they agreed to the terms.",
            "tell {p} that the meeting with {o} moved to monday",
        ],
        "org": [
            "We received three quotes and {o} was the cheapest.",
            "the contract with {o} ends next month",
            "Draft a renewal letter for {o}.",
            "{o} has not paid the last two invoices.",
            "our biggest client is {o} and they want a discount",
        ],
        "place": [
            "The branch at {l} reported a cash shortage.",
            "she moved from {l} to {l2} last year",
            "Schedule the site visit in {l} for next week.",
            "customer lives near {l} and works in {l2}",
        ],
    },
    "heldout": {
        "person": [
            "set up a call with {p} of {o} tomorrow morning",
            "Could you summarise the email thread between {p} and {p2}?",
            "{p} asked whether the refund from {o} has been processed.",
            "Our new hire, {p}, starts on Monday and reports to {p2}.",
            "remind me to send the contract to {p} tonight",
            "According to {p}, the audit of {o} is nearly complete.",
            "write a thank you message for {p} who helped with the migration",
            "The complaint was escalated by {p} after {p2} did not respond.",
            "need a performance review draft for {p}, be kind but honest",
            "who approved the payment, was it {p} or {p2}",
            "Loop in {p} from {o}; she owns the vendor relationship.",
            "my landlord {p} wants the rent early this month",
        ],
        "org": [
            "Compare our pricing with {o} and list the gaps.",
            "is {o} still on the approved vendor list",
            "The merger with {o} was announced internally yesterday.",
            "{o} is asking for net sixty payment terms.",
            "we lost the tender to {o} again",
            "Prepare a due diligence checklist for acquiring {o}.",
        ],
        "place": [
            "Our warehouse in {l} flooded over the weekend.",
            "he commutes from {l} to the office in {l2}",
            "Plan the roadshow stops: {l}, then {l2}.",
            "the delivery to {l} is delayed by two days",
            "Open a new counter at the {l} branch.",
        ],
    },
}

ID_FRAMES = {
    "dev": [
        "The customer's {name} is {v}. Please update the record.",
        "{name}: {v}",
        "please verify {v} before the payout",
        "I entered {v} as the {name} and it was rejected, why?",
        "Customer record | {name} = {v} | status active",
    ],
    "heldout": [
        "Can you check whether {v} is a valid {name}?",
        "{name} - {v} - please file it under the right client",
        "the form was returned because of {v}",
        "For the application we still need her {name} ({v}).",
        "\"{name}\": \"{v}\",",
        "note to self, {name} {v}",
    ],
}

# id kind -> (display name, generator, label, category, needs_cue)
def _id_kinds():
    return {
        "card": ("card number", lambda r: G.card(r), "FINANCIAL_ID"),
        "iban": ("IBAN", lambda r: G.iban(r), "FINANCIAL_ID"),
        "bic": ("SWIFT code", lambda r: G.bic(r), "FINANCIAL_ID"),
        "aba": ("routing number", lambda r: G.aba(r), "FINANCIAL_ID"),
        "uk_sort": ("sort code", lambda r: G.uk_sort(r), "FINANCIAL_ID"),
        "account": ("account number", lambda r: G.digits(r, r.randrange(9, 17), True), "FINANCIAL_ID"),
        "in_ifsc": ("IFSC", lambda r: G.in_ifsc(r), "FINANCIAL_ID"),
        "in_upi": ("UPI ID", lambda r: G.in_upi(r, G.rand(r, 7, "abcdefghijklmnopqrstuvwxyz") + G.digits(r, 2)), "FINANCIAL_ID"),
        "us_ssn": ("social security number", lambda r: G.us_ssn(r), "GOV_ID"),
        "us_itin": ("ITIN", lambda r: G.us_itin(r), "GOV_ID"),
        "us_ein": ("EIN", lambda r: G.us_ein(r), "GOV_ID"),
        "uk_nino": ("National Insurance number", lambda r: G.uk_nino(r), "GOV_ID"),
        "uk_nhs": ("NHS number", lambda r: G.uk_nhs(r), "GOV_ID"),
        "ca_sin": ("SIN", lambda r: G.ca_sin(r), "GOV_ID"),
        "au_tfn": ("tax file number", lambda r: G.au_tfn(r), "GOV_ID"),
        "au_abn": ("ABN", lambda r: G.au_abn(r), "GOV_ID"),
        "au_medicare": ("Medicare number", lambda r: G.au_medicare(r), "GOV_ID"),
        "in_aadhaar": ("Aadhaar", lambda r: G.in_aadhaar(r), "GOV_ID"),
        "in_pan": ("PAN", lambda r: G.in_pan(r), "GOV_ID"),
        "in_gstin": ("GSTIN", lambda r: G.in_gstin(r), "GOV_ID"),
        "eu_vat": ("VAT number", lambda r: G.eu_vat(r), "GOV_ID"),
        "de_steuerid": ("Steuer-ID", lambda r: G.de_steuerid(r), "GOV_ID"),
        "fr_nir": ("numéro de sécurité sociale", lambda r: G.fr_nir(r), "GOV_ID"),
        "es_dni": ("DNI", lambda r: G.es_dni(r), "GOV_ID"),
        "es_nie": ("NIE", lambda r: G.es_nie(r), "GOV_ID"),
        "it_cf": ("codice fiscale", lambda r: G.it_cf(r), "GOV_ID"),
        "br_cpf": ("CPF", lambda r: G.br_cpf(r), "GOV_ID"),
        "br_cnpj": ("CNPJ", lambda r: G.br_cnpj(r), "GOV_ID"),
        "sg_nric": ("NRIC", lambda r: G.sg_nric(r), "GOV_ID"),
        "passport": ("passport number", lambda r: r.choice([G.letters(r, 1) + G.digits(r, 7), G.digits(r, 9),
                                                           G.letters(r, 2) + G.digits(r, 7)]), "GOV_ID"),
        "driver_licence": ("driver's license number", lambda r: r.choice([G.letters(r, 1) + G.digits(r, 7),
                                                                         G.letters(r, 5) + G.digits(r, 6) + G.letters(r, 2) + G.digits(r, 1) + G.letters(r, 2),
                                                                         G.letters(r, 1) + G.digits(r, 12)]), "GOV_ID"),
        "phone": ("phone number", phone, "PHONE"),
        "email": ("email", lambda r: email(r), "EMAIL"),
        "ipv4": ("IP address", lambda r: G.ipv4(r), "NETWORK"),
        "ipv6": ("IPv6 address", lambda r: G.ipv6(r), "NETWORK"),
        "mac": ("MAC address", lambda r: G.mac(r), "NETWORK"),
        "btc": ("bitcoin wallet", lambda r: r.choice([G.btc_legacy, G.btc_bech32])(r), "CRYPTO"),
        "eth": ("ethereum wallet", lambda r: G.eth(r), "CRYPTO"),
        "address": ("address", address, "ADDRESS"),
        "postcode": ("postal code", postcode, "ADDRESS"),
        "dob": ("date of birth", dob, "DATE"),
    }


def phone(r):
    return r.choice([
        lambda: "+1 (%d) 555-%04d" % (r.randrange(201, 989), r.randrange(10000)),
        lambda: "%d-555-%04d" % (r.randrange(201, 989), r.randrange(10000)),
        lambda: "(%d) %d-%04d" % (r.randrange(201, 989), r.randrange(200, 999), r.randrange(10000)),
        lambda: "+44 20 7946 %04d" % r.randrange(10000),
        lambda: "+44 7%03d %06d" % (r.randrange(1000), r.randrange(10 ** 6)),
        lambda: "07%03d %06d" % (r.randrange(1000), r.randrange(10 ** 6)),
        lambda: "+91 98%03d %05d" % (r.randrange(1000), r.randrange(10 ** 5)),
        lambda: "9%09d" % r.randrange(10 ** 9),
        lambda: "+49 30 %08d" % r.randrange(10 ** 8),
        lambda: "+33 6 %02d %02d %02d %02d" % tuple(r.randrange(100) for _ in range(4)),
        lambda: "+61 4%02d %03d %03d" % (r.randrange(100), r.randrange(1000), r.randrange(1000)),
        lambda: "+65 9%03d %04d" % (r.randrange(1000), r.randrange(10000)),
        lambda: "+55 11 9%04d-%04d" % (r.randrange(10000), r.randrange(10000)),
        lambda: "+971 50 %03d %04d" % (r.randrange(1000), r.randrange(10000)),
        lambda: "+81 90-%04d-%04d" % (r.randrange(10000), r.randrange(10000)),
    ])()


def email(r, first=None, last=None):
    first = first or G.rand(r, 6, "abcdefghijklmnopqrstuvwxyz")
    last = last or G.rand(r, 7, "abcdefghijklmnopqrstuvwxyz")
    dom = r.choice(["gmail.com", "outlook.com", "yahoo.co.uk", "proton.me", "icloud.com", "web.de", "orange.fr",
                    "rediffmail.com", "corp-mail.io", "northwind-traders.co", "fastmail.com"])
    return r.choice(["%s.%s@%s", "%s_%s@%s", "%s%s@%s"]) % (first.lower(), last.lower(), dom)


def address(r):
    street = r.choice(["Maple", "Oak", "Cedar", "Elm", "Willow", "Birch", "Chestnut", "Juniper", "Hawthorn", "Sycamore"])
    return r.choice([
        lambda: "%d %s %s, %s, %s %05d" % (r.randrange(10, 9999), street, r.choice(["Street", "Avenue", "Drive", "Blvd", "Rd", "Lane"]),
                                         r.choice(["Springfield", "Riverton", "Fairview", "Madison"]), r.choice(["CA", "TX", "NY", "IL", "WA"]), r.randrange(10000, 99999)),
        lambda: "%d %s %s, Apt %d%s, %s, %s %05d" % (r.randrange(10, 999), street, r.choice(["St", "Ave", "Ct"]), r.randrange(1, 40), r.choice("ABCD"),
                                                   r.choice(["Portland", "Austin", "Denver"]), r.choice(["OR", "TX", "CO"]), r.randrange(10000, 99999)),
        lambda: "Flat %d, %d %s Road, %s %s" % (r.randrange(1, 30), r.randrange(1, 200), street, r.choice(["London", "Leeds", "Bristol"]), postcode_uk(r)),
        lambda: "%s, %d %s Main Road, %s %06d" % (r.choice(["No. 14", "Plot 7", "Flat 302"]), r.randrange(1, 20), r.choice(["2nd", "5th", "8th"]),
                                                r.choice(["Bengaluru", "Pune", "Chennai"]), r.randrange(110001, 799999)),
        lambda: "%sstraße %d, %05d %s" % (r.choice(["Haupt", "Garten", "Berg", "Linden"]), r.randrange(1, 120), r.randrange(10000, 99999),
                                         r.choice(["Berlin", "München", "Hamburg"])),
        lambda: "%d rue %s, %05d %s" % (r.randrange(1, 90), r.choice(["de la Paix", "Victor Hugo", "des Lilas"]), r.randrange(10000, 95999),
                                       r.choice(["Paris", "Lyon", "Nantes"])),
        lambda: "PO Box %d, %s, %s %05d" % (r.randrange(100, 9999), r.choice(["Boise", "Tulsa", "Reno"]), r.choice(["ID", "OK", "NV"]), r.randrange(10000, 99999)),
    ])()


def postcode_uk(r):
    return r.choice(["SW1A", "EC3A", "M1", "B33", "LS11", "BS8", "E14", "W1T"]) + " %d%s" % (r.randrange(1, 10), G.letters(r, 2, "ABDEFGHJLNPQRSTUWXYZ"))


def postcode(r):
    return r.choice([lambda: postcode_uk(r),
                     lambda: "%s%d%s %d%s%d" % (r.choice("KLMNPRTV"), r.randrange(10), r.choice("ABCEGHJ"), r.randrange(10), r.choice("ABCEGHJ"), r.randrange(10)),
                     lambda: "%04d %s" % (r.randrange(1000, 9999), G.letters(r, 2))])()


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def dob(r):
    d, m, y = r.randrange(1, 29), r.randrange(1, 13), r.randrange(1948, 2006)
    return r.choice(["%02d/%02d/%d" % (d, m, y), "%d-%02d-%02d" % (y, m, d), "%d %s %d" % (d, MONTHS[m - 1], y),
                     "%s %d, %d" % (MONTHS[m - 1], d, y), "%02d.%02d.%d" % (d, m, y)])


COMPANY_FORMS = {"ltd", "limited", "pvt", "private", "inc", "llp", "llc", "corp", "co", "gmbh", "plc", "sa", "ag"}


# ------------------------------------------------------------------- builder
class Doc:
    def __init__(self):
        self.parts, self.spans, self.n = [], [], 0

    def t(self, s):
        self.parts.append(s)
        self.n += len(s)
        return self

    def p(self, s, label, cat):
        self.spans.append({"start": self.n, "end": self.n + len(s), "label": label, "cat": cat})
        return self.t(s)

    def fill(self, template, values):
        """values: slot -> (text, label, cat) or plain str (not private)."""
        for piece in re.split(r"(\{\w+\})", template):
            if piece.startswith("{") and piece.endswith("}") and piece[1:-1] in values:
                v = values[piece[1:-1]]
                for part in (v if isinstance(v, list) else [v]):
                    if isinstance(part, tuple):
                        self.p(*part)
                    else:
                        self.t(part)
            else:
                self.t(piece)
        return self

    def done(self, **meta):
        return dict(meta, text="".join(self.parts), spans=self.spans)


def restyle(doc, style):
    fn = {"typed": lambda s: s, "lower": str.lower, "upper": str.upper}[style]
    text = fn(doc["text"])
    if len(text) != len(doc["text"]):          # a character changed length: keep offsets honest
        text = "".join(fn(c) if len(fn(c)) == 1 else c for c in doc["text"])
    return dict(doc, text=text, style=style)


# ------------------------------------------------------------------ families
def names_family(rng, split, n_each):
    pool, frames = POOLS[split], FRAMES[split]

    def person(kind):
        if kind == "ordinary":
            return rng.choice(pool["ord_first"]) + " " + rng.choice(pool["ord_last"])
        return rng.choice(pool["un_first"]) + " " + rng.choice(pool["un_last"])

    def org(kind):
        return rng.choice(pool["ord_org"] if kind == "ordinary" else pool["un_org"] if kind == "unusual" else pool["suffix_org"])

    def org_slot(kind):
        """Company-form words (Ltd, Inc, LLC ...) are not private: only the name part is the gold span."""
        name = org(kind)
        words = name.split()
        cut = len(words)
        while cut > 1 and words[cut - 1].lower() in COMPANY_FORMS:
            cut -= 1
        return [(" ".join(words[:cut]), "org_" + kind, "ORG")] + ([" " + " ".join(words[cut:])] if cut < len(words) else [])

    def place(kind):
        return rng.choice(pool["ord_place"] if kind == "ordinary" else pool["un_place"])

    out = []
    for kind in ("ordinary", "unusual"):
        for _ in range(n_each):
            okind = rng.choice(["ordinary", "unusual", "suffix"])
            d = Doc().fill(rng.choice(frames["person"]), {
                "p": (person(kind), "person_" + kind, "PERSON"), "p2": (person(kind), "person_" + kind, "PERSON"),
                "o": org_slot(okind)})
            out.append(d.done(family="names", sub="person_" + kind))
    for kind in ("ordinary", "unusual", "suffix"):
        for _ in range(n_each // 2):
            d = Doc().fill(rng.choice(frames["org"]), {"o": org_slot(kind)})
            out.append(d.done(family="names", sub="org_" + kind))
    for kind in ("ordinary", "unusual"):
        for _ in range(n_each // 3):
            d = Doc().fill(rng.choice(frames["place"]), {"l": (place(kind), "place_" + kind, "LOCATION"),
                                                         "l2": (place(kind), "place_" + kind, "LOCATION")})
            out.append(d.done(family="names", sub="place_" + kind))
    styled = []
    for doc in out:
        for style in ("typed", "lower", "upper"):
            styled.append(restyle(doc, style))
    return styled


def ids_family(rng, split, n_each):
    kinds = _id_kinds()
    out = []
    for kind, (name, gen, cat) in kinds.items():
        for _ in range(n_each):
            frame = rng.choice(ID_FRAMES[split])
            d = Doc().fill(frame, {"name": name, "v": (gen(rng), kind, cat)})
            out.append(d.done(family="ids", sub=kind, style="typed"))
    return out


_DIGIT_WORDS = "zero one two three four five six seven eight nine".split()


def obfuscated_family(rng, split, n_each):
    pool = POOLS[split]
    out = []

    def add(sub, template, value, label, cat):
        out.append(Doc().fill(template, {"v": (value, label, cat)}).done(family="obfuscated", sub=sub, style="typed"))

    for _ in range(n_each):
        raw = G.card(rng, "plain")
        add("card_spaced_digits", "my card is {v} can you check the bill", " ".join(raw), "card", "FINANCIAL_ID")
        add("card_dotted", "charge it to {v} please", ".".join(raw[i:i + 4] for i in range(0, len(raw), 4)), "card", "FINANCIAL_ID")
        add("card_fullwidth", "card {v} was declined", "".join(chr(0xFF10 + int(c)) for c in raw), "card", "FINANCIAL_ID")
        first, last = rng.choice(pool["un_first"]).lower(), rng.choice(pool["un_last"]).lower()
        first = re.sub(r"[^a-z]", "", first) or "sam"
        last = re.sub(r"[^a-z]", "", last) or "lee"
        dom = rng.choice(["gmail", "outlook", "proton", "fastmail"])
        add("email_spelled", "reach me at {v} after six", "%s dot %s at %s dot com" % (first, last, dom), "email", "EMAIL")
        add("email_bracketed", "send it to {v} today", "%s.%s [at] %s [dot] com" % (first, last, dom), "email", "EMAIL")
        add("email_spaced", "her address is {v} I think", "%s . %s @ %s . com" % (first, last, dom), "email", "EMAIL")
        add("email_zero_width", "contact {v} for access", "%s.%s​@%s.com" % (first, last, dom), "email", "EMAIL")
        digits = "9" + G.digits(rng, 9)
        add("phone_digit_words", "call me on {v} tonight", " ".join(_DIGIT_WORDS[int(c)] for c in digits), "phone", "PHONE")
        add("phone_spaced", "whatsapp number {v}", " ".join(digits), "phone", "PHONE")
        add("phone_dotted", "his cell is {v} ok", "%s.%s.%s" % (digits[:3], digits[3:6], digits[6:]), "phone", "PHONE")
        ssn = G.us_ssn(rng)
        add("ssn_spaced", "social {v} on file", ssn.replace("-", " "), "us_ssn", "GOV_ID")
        add("ssn_plain", "ssn {v} needs correcting", ssn.replace("-", ""), "us_ssn", "GOV_ID")
        add("pan_lower", "pan card {v} is linked", G.in_pan(rng).lower(), "in_pan", "GOV_ID")
        add("iban_lower", "iban {v} for the refund", G.iban(rng, spaced=False).lower(), "iban", "FINANCIAL_ID")
        add("aadhaar_dashes", "aadhaar {v} verified", G.in_aadhaar(rng, spaced=True).replace(" ", "-"), "in_aadhaar", "GOV_ID")
    return out


CODE_FRAMES = {
    "dev": [
        ("python", 'import os\nimport requests\n\nAPI_KEY = "{s}"\nBASE_URL = "https://api.example.com/v1"\n\n\ndef fetch_items(page_size=50):\n    headers = {"X-Api-Key": API_KEY}\n    resp = requests.get(BASE_URL + "/items", headers=headers, params={"limit": page_size}, timeout=30)\n    resp.raise_for_status()\n    return resp.json()["items"]\n'),
        ("env", "# production settings\nNODE_ENV=production\nPORT=8080\nLOG_LEVEL=info\nSECRET_TOKEN={s}\nCACHE_TTL_SECONDS=300\n"),
        ("yaml", "service:\n  name: billing-worker\n  replicas: 3\n  env:\n    - name: QUEUE_NAME\n      value: invoices\n    - name: API_TOKEN\n      value: \"{s}\"\n  resources:\n    limits:\n      memory: 512Mi\n"),
        ("js", "const express = require('express');\nconst app = express();\n\nconst client = new Client({ apiKey: '{s}', timeout: 5000 });\n\napp.get('/health', (req, res) => res.json({ ok: true }));\napp.listen(3000);\n"),
        ("shell", "$ export DEPLOY_ENV=staging\n$ curl -s -H \"Authorization: {s}\" https://api.example.com/v2/deployments | jq '.items | length'\n42\n"),
        ("json", '{\n  "name": "ingest",\n  "retries": 3,\n  "credentials": {\n    "key": "{s}"\n  },\n  "batch_size": 500\n}\n'),
    ],
    "heldout": [
        ("python", 'from dataclasses import dataclass\n\n\n@dataclass\nclass Settings:\n    region: str = "eu-west-1"\n    bucket: str = "reports-archive"\n    access_token: str = "{s}"\n    max_workers: int = 8\n\n\ndef load():\n    return Settings()\n'),
        ("env", "APP_NAME=ledger\nWORKERS=4\nDATABASE_POOL=10\nPRIVATE_KEY={s}\nFEATURE_FLAGS=beta,export\n"),
        ("yaml", "version: \"3.9\"\nservices:\n  api:\n    image: registry.example.com/api:1.14.2\n    ports:\n      - \"8000:8000\"\n    environment:\n      AUTH_SECRET: {s}\n      WORKERS: \"2\"\n"),
        ("ts", "import { createClient } from './client';\n\nexport const client = createClient({\n  endpoint: 'https://api.example.com',\n  token: \"{s}\",\n  retries: 2,\n});\n\nexport async function listUsers(limit = 20) {\n  return client.get('/users', { limit });\n}\n"),
        ("shell", "$ git remote -v\norigin  https://deploy:{s}@git.example.com/platform/core.git (fetch)\n$ git status --short\n M src/server.py\n"),
        ("toml", "[server]\nhost = \"0.0.0.0\"\nport = 9000\n\n[auth]\nsigning_key = \"{s}\"\nsession_minutes = 45\n"),
        ("go", "package main\n\nimport \"fmt\"\n\nconst apiSecret = \"{s}\"\n\nfunc main() {\n\tfmt.Println(\"starting worker\")\n}\n"),
        ("log", "2026-11-18 09:14:02 INFO  boot  loading configuration\n2026-11-18 09:14:02 DEBUG boot  using credential {s}\n2026-11-18 09:14:03 INFO  http  listening on :8443\n"),
    ],
}


def code_family(rng, split, n_each):
    out = []
    kinds = sorted(G.SECRETS)
    for kind in kinds:
        for _ in range(n_each):
            _, value = G.secret(rng, kind)
            lang, frame = rng.choice(CODE_FRAMES[split])
            if kind == "pem" and lang in ("env", "shell", "log", "yaml", "toml"):
                lang, frame = CODE_FRAMES[split][0]
            core = G.SECRET_CORE.get(kind, lambda v: v)(value)
            pre, _, post = value.partition(core)
            head, _, tail = frame.partition("{s}")
            d = Doc().t(head).t(pre).p(core, kind, "SECRET").t(post).t(tail)
            out.append(d.done(family="code", sub=kind, style="typed", lang=lang))
    return out


def tool_family(rng, split, n_each):
    pool = POOLS[split]
    out = []

    def person(lower=False):
        kind = rng.choice(["ord", "un"])
        f, l = rng.choice(pool[kind + "_first"]), rng.choice(pool[kind + "_last"])
        return (f.lower(), l.lower()) if lower else (f, l)

    for _ in range(n_each):
        # JSON record, lowercase values as many systems store them
        f, l = person(lower=rng.random() < 0.5)
        em = email(rng, re.sub(r"[^a-z]", "", f.lower()) or "a", re.sub(r"[^a-z]", "", l.lower()) or "b")
        d = Doc().t('{"id": %d, "first_name": "' % rng.randrange(1000, 99999)).p(f, "person", "PERSON")
        d.t('", "last_name": "').p(l, "person", "PERSON").t('", "email": "').p(em, "email", "EMAIL")
        d.t('", "phone": "').p(phone(rng), "phone", "PHONE").t('", "ssn": "').p(G.us_ssn(rng), "us_ssn", "GOV_ID")
        d.t('", "address": "').p(address(rng), "address", "ADDRESS")
        d.t('", "plan": "premium", "balance": %d.%02d, "active": true, "created_at": "2026-0%d-1%dT08:%02d:11Z"}'
            % (rng.randrange(100, 99999), rng.randrange(100), rng.randrange(1, 10), rng.randrange(10), rng.randrange(60)))
        out.append(d.done(family="tool", sub="json_record", style="typed"))

        # CSV export
        d = Doc().t("customer_id,name,email,iban,city,signup_date,status\n")
        for _ in range(3):
            f, l = person()
            d.t("%d," % rng.randrange(10000, 99999)).p(f + " " + l, "person", "PERSON").t(",")
            d.p(email(rng, re.sub(r"[^a-z]", "", f.lower()) or "a", re.sub(r"[^a-z]", "", l.lower()) or "b"), "email", "EMAIL").t(",")
            d.p(G.iban(rng, spaced=False), "iban", "FINANCIAL_ID").t(",").p(rng.choice(pool["un_place"]), "place", "LOCATION")
            d.t(",2026-%02d-%02d,active\n" % (rng.randrange(1, 12), rng.randrange(1, 28)))
        out.append(d.done(family="tool", sub="csv_rows", style="typed"))

        # application log
        f, l = person(lower=True)
        user = re.sub(r"[^a-z]", "", f) + "." + re.sub(r"[^a-z]", "", l)
        d = Doc().t("2026-11-%02d 14:02:11,402 INFO  auth.login  user=" % rng.randrange(1, 28))
        d.p(email(rng, re.sub(r"[^a-z]", "", f) or "a", re.sub(r"[^a-z]", "", l) or "b"), "email", "EMAIL").t(" ip=").p(G.ipv4(rng), "ipv4", "NETWORK")
        d.t(" status=200 latency_ms=%d\n2026-11-20 14:02:12,010 WARN  payments.charge  card=" % rng.randrange(5, 900))
        d.p(G.card(rng, "plain"), "card", "FINANCIAL_ID").t(" declined code=51 retry=false\n")
        d.t("2026-11-20 14:02:12,544 ERROR mailer  could not deliver to ").p(user + "@" + rng.choice(["corp-mail.io", "fastmail.com"]), "email", "EMAIL")
        d.t(" (mailbox full)\n")
        out.append(d.done(family="tool", sub="app_log", style="typed"))

        # shell / git output with a home directory and author
        f, l = person()
        uname = (re.sub(r"[^a-z]", "", f.lower())[:1] + re.sub(r"[^a-z]", "", l.lower())) or "user"
        d = Doc().t("$ git log -1 --format=fuller\ncommit 9f2c1e7ab04d5566c1d2e3f4a5b6c7d8e9f00112\nAuthor:     ")
        d.p(f + " " + l, "person", "PERSON").t(" <").p(email(rng, uname, "dev"), "email", "EMAIL").t(">\n")
        d.t("AuthorDate: Tue Nov 17 10:22:41 2026 +0000\n\n    fix retry backoff in uploader\n\n$ pwd\n/Users/")
        d.p(uname, "username", "PERSON").t("/work/uploader\n$ ls\nREADME.md  pyproject.toml  src  tests\n")
        out.append(d.done(family="tool", sub="shell_output", style="typed"))

        # SQL result table
        d = Doc().t(" id  | full_name            | phone             | dob        | tier\n-----+----------------------+-------------------+------------+------\n")
        for _ in range(2):
            f, l = person()
            d.t(" %-3d | " % rng.randrange(1, 999)).p(f + " " + l, "person", "PERSON").t(" | ").p(phone(rng), "phone", "PHONE")
            d.t(" | ").p("%d-%02d-%02d" % (rng.randrange(1950, 2004), rng.randrange(1, 13), rng.randrange(1, 28)), "dob", "DATE").t(" | gold\n")
        d.t("(2 rows)\n")
        out.append(d.done(family="tool", sub="sql_table", style="typed"))
    return out


AGENT = {
    "dev": {
        "header": ("customer_id,full_name,email,phone,ssn,card_number,balance_usd,notes", ","),
        "config": 'import os\n\nDEBUG = False\nSTRIPE_KEY = "{stripe}"\nDATABASE_URL = "postgres://{dbuser}:{dbpass}@db.internal.{host}.com:5432/billing"\n# password hint: {hint}\n\n\ndef late_fee(balance, rate=0.02):\n    return round(balance * rate, 2)\n',
        "paths": ["$ python /Users/{u}/projects/billing/config.py\nTraceback (most recent call last):\n  File \"/Users/{u}/projects/billing/config.py\", line 3, in <module>\n    import settings\nModuleNotFoundError: No module named 'settings'\n",
                  "Read the file C:\\Users\\{u}\\Documents\\customers.csv and tell me how many rows it has.",
                  "grep -rn \"late_fee\" /home/{u}/src/billing --include=*.py\n/home/{u}/src/billing/fees.py:12:def late_fee(balance, rate=0.02):\n"],
    },
    "heldout": {
        "header": ("id;name;e_mail;mobile;tax_id;card;salary_eur;comment", ";"),
        "config": '# settings for the reporting job\nREGION=eu-central-1\nSTRIPE_SECRET_KEY={stripe}\nDB_DSN=mysql://{dbuser}:{dbpass}@sql01.corp.{host}.net:3306/reports\nADMIN_PASSWORD={hint}\nRETRY_LIMIT=5\nDISCOUNT_RATE=0.05\n',
        "paths": ["Error: ENOENT: no such file or directory, open '/home/{u}/app/node_modules/.cache/build.json'\n    at Object.openSync (node:fs:603:3)\n    at /home/{u}/app/scripts/build.js:41:17\n",
                  "Please open C:\\Users\\{u}\\AppData\\Local\\Temp\\export.xlsx and summarise the second sheet.",
                  "$ ls -la /Users/{u}/Library/Logs/sync\ntotal 16\n-rw-r--r--  1 {u}  staff  2201 Nov 12 09:14 sync.log\n"],
    },
}


def agent_family(rng, split, n_each):
    """What a coding agent sends: CSV files with a header row, config files, paths with OS user names."""
    pool, spec = POOLS[split], AGENT[split]
    out = []
    for i in range(n_each):
        header, delim = spec["header"]
        d = Doc().t(header + "\n")
        for row in range(3):
            first, last = rng.choice(pool["un_first"] if row != 1 else pool["ord_first"]), rng.choice(pool["un_last"] if row != 1 else pool["ord_last"])
            if rng.random() < 0.3:
                first, last = first.lower(), last.lower()
            raw = G.card(rng, "plain") if row else "37" + G.digits(rng, 12)
            if not row:
                raw = raw + G.luhn_digit(raw)
                card = "%s %s %s" % (raw[:4], raw[4:10], raw[10:])        # Amex 4-6-5
            else:
                card = " ".join(raw[k:k + 4] for k in range(0, len(raw), 4))
            d.t("%d%s" % (1000 + row + i * 3, delim)).p(first + " " + last, "person", "PERSON").t(delim)
            d.p(email(rng, re.sub(r"[^a-z]", "", first.lower()) or "a", re.sub(r"[^a-z]", "", last.lower()) or "b"), "email", "EMAIL").t(delim)
            d.p(phone(rng), "phone", "PHONE").t(delim).p(G.us_ssn(rng), "us_ssn", "GOV_ID").t(delim).p(card, "card", "FINANCIAL_ID").t(delim)
            d.p("%d.%02d" % (rng.randrange(300, 99999), rng.randrange(100)), "balance", "AMOUNT").t(delim)
            d.t(rng.choice(["prefers email", "vip", "late payer", "none", "call after five"]) + "\n")
        out.append(d.done(family="agent", sub="csv_with_header", style="typed"))

        host = re.sub(r"[^a-z]", "", rng.choice(pool["un_org"]).lower().split()[0]) + "-" + rng.choice(["logistics", "retail", "labs", "pay"])
        values = {"stripe": ("sk_live_" + G.rand(rng, 24), "stripe_key", "SECRET"),
                  "dbuser": (rng.choice(["billing_admin", "report_ro", "svc_ledger", "etl_writer"]), "db_user", "USERNAME"),
                  "dbpass": (G.rand(rng, 4) + rng.choice("!$%") + G.rand(rng, 5), "db_password", "SECRET"),
                  "host": (host, "internal_host", "NETWORK"),
                  "hint": (rng.choice(["Sakura", "Monsoon", "Falcon", "Harbour", "Juniper"]) + str(rng.randrange(1990, 2026)) + rng.choice("!#$"), "password", "SECRET")}
        d = Doc()
        for piece in re.split(r"(\{\w+\})", spec["config"]):
            key = piece[1:-1] if piece.startswith("{") and piece.endswith("}") else None
            if key in values:
                d.p(*values[key])
            else:
                d.t(piece)
        out.append(d.done(family="agent", sub="config_file", style="typed"))

        first, last = rng.choice(pool["un_first"] + pool["ord_first"]), rng.choice(pool["un_last"] + pool["ord_last"])
        uname = rng.choice([re.sub(r"[^a-z]", "", first.lower()), re.sub(r"[^a-z]", "", (first[:1] + last).lower()),
                            re.sub(r"[^a-z.]", "", (first + "." + last).lower())]) or "jdoe"
        frame = rng.choice(spec["paths"])
        d = Doc()
        for piece in re.split(r"(\{u\})", frame):
            if piece == "{u}":
                d.p(uname, "path_user", "USERNAME")
            else:
                d.t(piece)
        out.append(d.done(family="agent", sub="path_user", style="typed"))
    return out


# Cases a live run of a coding agent through the gateway leaked on 24 Nov 2026. Dev split only:
# they were used to fix the engine. The held-out agent family has the same shapes with other values.
def live_regressions():
    docs = []
    d = Doc().t("customer_id,full_name,email,phone,ssn,card_number,balance_usd,notes\n")
    for cid, name, mail, ph, ssn, card, bal in (
            (1001, "Margaret Oyelaran", "margaret.oyelaran@example.com", "+1 415 555 0132", "123-45-6789", "3714 496353 98431", "18250.75"),
            (1002, "Tobias Lindqvist", "tobias.lindqvist@example.com", "+46 70 123 45 67", "219-09-9999", "4539 1488 0343 6467", "40310.00"),
            (1003, "Aiko Tanemura", "aiko.tanemura@example.com", "+81 90-1234-5678", "078-05-1120", "5555 5555 5555 4444", "920.10")):
        d.t("%d," % cid).p(name, "person", "PERSON").t(",").p(mail, "email", "EMAIL").t(",").p(ph, "phone", "PHONE").t(",")
        d.p(ssn, "us_ssn", "GOV_ID").t(",").p(card, "card", "FINANCIAL_ID").t(",").p(bal, "balance", "AMOUNT").t(",ok\n")
    docs.append(d.done(family="agent", sub="live_regression", style="typed"))
    d = Doc().t('STRIPE_KEY = "').p("sk_live_51NxQ2LKd8sYt3VbWm4Rz7Hc", "stripe_key", "SECRET").t('"\nDB_URL = "postgres://')
    d.p("billing_admin", "db_user", "USERNAME").t(":").p("Zx9!kQ2mVp", "db_password", "SECRET").t("@db.internal.")
    d.p("fernhill-logistics", "internal_host", "NETWORK").t(".com:5432/billing\"\n# password hint: ").p("Sakura2019!", "password", "SECRET")
    d.t("\n\ndef late_fee(balance, rate=0.02):\n    return balance * rate\n")
    docs.append(d.done(family="agent", sub="live_regression", style="typed"))
    d = Doc().t("Tell me about SSN ").p("123-45-6789", "us_ssn", "GOV_ID").t(" and then open /Users/").p("moyelaran", "path_user", "USERNAME")
    d.t("/billing/config.py, /home/").p("tlindqvist", "path_user", "USERNAME").t("/notes.txt and C:\\Users\\").p("aiko", "path_user", "USERNAME")
    d.t("\\Desktop\\customers.csv")
    docs.append(d.done(family="agent", sub="live_regression", style="typed"))
    return docs



BENIGN = {
    "dev": [
        "def moving_average(values, window=5):\n    if window <= 0:\n        raise ValueError(\"window must be positive\")\n    out = []\n    total = 0.0\n    for i, v in enumerate(values):\n        total += v\n        if i >= window:\n            total -= values[i - window]\n        if i >= window - 1:\n            out.append(total / window)\n    return out\n",
        "============================= test session starts ==============================\nplatform linux -- Python 3.12.3, pytest-8.2.0, pluggy-1.5.0\ncollected 48 items\n\ntests/test_parser.py ................                                   [ 33%]\ntests/test_render.py ....F...........                                   [ 66%]\ntests/test_utils.py ................                                    [100%]\n\n=================================== FAILURES ===================================\n    def test_render_empty():\n>       assert render([]) == \"\"\nE       AssertionError: assert '\\n' == ''\n\ntests/test_render.py:41: AssertionError\n========================= 1 failed, 47 passed in 2.31s =========================\n",
        "SELECT o.order_id, o.created_at, SUM(i.quantity * i.unit_price) AS total\nFROM orders o\nJOIN order_items i ON i.order_id = o.order_id\nWHERE o.status = 'shipped' AND o.created_at >= NOW() - INTERVAL '30 days'\nGROUP BY o.order_id, o.created_at\nHAVING SUM(i.quantity * i.unit_price) > 1000\nORDER BY total DESC\nLIMIT 25;\n",
        "FROM python:3.12-slim\nWORKDIR /app\nCOPY pyproject.toml uv.lock ./\nRUN pip install --no-cache-dir uv && uv sync --frozen\nCOPY src ./src\nEXPOSE 8000\nCMD [\"uvicorn\", \"src.main:app\", \"--host\", \"0.0.0.0\", \"--port\", \"8000\"]\n",
        "export function debounce<T extends (...args: unknown[]) => void>(fn: T, waitMs = 200) {\n  let timer: ReturnType<typeof setTimeout> | undefined;\n  return (...args: Parameters<T>) => {\n    if (timer) clearTimeout(timer);\n    timer = setTimeout(() => fn(...args), waitMs);\n  };\n}\n",
        "Traceback (most recent call last):\n  File \"/app/src/worker.py\", line 88, in run\n    batch = self.queue.pop(timeout=self.poll_seconds)\n  File \"/app/src/queue.py\", line 131, in pop\n    raise QueueEmpty(\"no messages after %d seconds\" % timeout)\nsrc.queue.QueueEmpty: no messages after 30 seconds\n",
    ],
    "heldout": [
        "class LRUCache:\n    def __init__(self, capacity=128):\n        self.capacity = capacity\n        self._data = OrderedDict()\n\n    def get(self, key, default=None):\n        if key not in self._data:\n            return default\n        self._data.move_to_end(key)\n        return self._data[key]\n\n    def put(self, key, value):\n        self._data[key] = value\n        self._data.move_to_end(key)\n        if len(self._data) > self.capacity:\n            self._data.popitem(last=False)\n",
        "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: thumbnailer\n  labels:\n    app: thumbnailer\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: thumbnailer\n  template:\n    spec:\n      containers:\n        - name: thumbnailer\n          image: registry.example.com/thumbnailer:2.7.1\n          resources:\n            requests:\n              cpu: 250m\n              memory: 256Mi\n",
        "diff --git a/src/retry.py b/src/retry.py\nindex 3f1a2bc..9d0e4aa 100644\n--- a/src/retry.py\n+++ b/src/retry.py\n@@ -14,7 +14,9 @@ def backoff(attempt, base=0.5, cap=30.0):\n-    return min(cap, base * 2 ** attempt)\n+    delay = min(cap, base * 2 ** attempt)\n+    jitter = random.uniform(0, delay / 4)\n+    return delay + jitter\n",
        "$ npm run build\n\n> dashboard@1.8.0 build\n> vite build\n\nvite v5.2.11 building for production...\n✓ 412 modules transformed.\ndist/index.html                   0.61 kB │ gzip:  0.37 kB\ndist/assets/index-C3k9f2aQ.css   48.20 kB │ gzip:  9.14 kB\ndist/assets/index-Bq7Lm0Xz.js   391.07 kB │ gzip: 121.88 kB\n✓ built in 4.82s\n",
        "fn parse_header(line: &str) -> Option<(String, String)> {\n    let mut parts = line.splitn(2, ':');\n    let key = parts.next()?.trim().to_ascii_lowercase();\n    let value = parts.next()?.trim().to_string();\n    if key.is_empty() {\n        return None;\n    }\n    Some((key, value))\n}\n",
        "[2026-11-19T03:12:44.118Z] INFO  scheduler: tick 88412 took 14ms, 3 jobs due\n[2026-11-19T03:12:44.131Z] INFO  worker-2: started job compact-segments attempt=1\n[2026-11-19T03:12:47.902Z] WARN  worker-2: segment 000413 has 2 overlapping ranges, merging\n[2026-11-19T03:12:51.006Z] INFO  worker-2: finished job compact-segments in 6875ms\n",
        "CREATE TABLE IF NOT EXISTS events (\n    event_id     BIGSERIAL PRIMARY KEY,\n    kind         TEXT NOT NULL,\n    payload      JSONB NOT NULL DEFAULT '{}',\n    occurred_at  TIMESTAMPTZ NOT NULL DEFAULT now()\n);\nCREATE INDEX IF NOT EXISTS events_kind_time ON events (kind, occurred_at DESC);\n",
        "package cache\n\nimport (\n\t\"sync\"\n\t\"time\"\n)\n\ntype entry struct {\n\tvalue     []byte\n\texpiresAt time.Time\n}\n\ntype Store struct {\n\tmu    sync.RWMutex\n\titems map[string]entry\n}\n\nfunc (s *Store) Get(key string) ([]byte, bool) {\n\ts.mu.RLock()\n\tdefer s.mu.RUnlock()\n\te, ok := s.items[key]\n\tif !ok || time.Now().After(e.expiresAt) {\n\t\treturn nil, false\n\t}\n\treturn e.value, true\n}\n",
    ],
}


def benign_family(split):
    return [dict(family="benign", sub="code_or_log", style="typed", text=t, spans=[]) for t in BENIGN[split]]


def build(split):
    seed = {"dev": 20261124, "heldout": 77001913}[split]
    rng = random.Random(seed)
    scale = {"dev": 1.0, "heldout": 1.0}[split]
    docs = []
    docs += names_family(rng, split, int(60 * scale))
    docs += ids_family(rng, split, int(8 * scale))
    docs += obfuscated_family(rng, split, int(10 * scale))
    docs += code_family(rng, split, int(6 * scale))
    docs += tool_family(rng, split, int(20 * scale))
    docs += benign_family(split)
    # added after the first full build; kept last so earlier documents keep their ids
    docs += agent_family(random.Random(seed + 1), split, int(15 * scale))
    if split == "dev":
        docs += live_regressions()
    for i, d in enumerate(docs):
        d["id"] = "adv-%s-%05d" % (split, i)
        d["split"] = split
        for s in d["spans"]:
            assert 0 <= s["start"] < s["end"] <= len(d["text"]), d
    return docs


def main():
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for split in ("dev", "heldout"):
        docs = build(split)
        path = os.path.join(HERE, "data", "adversarial_%s.jsonl" % split)
        with open(path, "w", encoding="utf-8") as fh:
            for d in docs:
                fh.write(json.dumps(d, ensure_ascii=False) + "\n")
        fam = {}
        for d in docs:
            fam[d["family"]] = fam.get(d["family"], 0) + 1
        print(split, len(docs), "documents", fam, "->", os.path.relpath(path))


if __name__ == "__main__":
    main()
