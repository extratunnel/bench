# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Generators for synthetic identifiers with valid check digits.

Written independently of the engine's validators (app/extratunnel/engine/detect/
validators.py) so the benchmark also cross-checks them. Everything here is
random and made up; a value that collides with a real one is a coincidence.
"""
from __future__ import annotations

import hashlib
import string

U = string.ascii_uppercase
D = string.digits


def digits(rng, n, first_nonzero=False):
    s = "".join(rng.choice(D) for _ in range(n))
    if first_nonzero and s[0] == "0":
        s = rng.choice("123456789") + s[1:]
    return s


def letters(rng, n, alphabet=U):
    return "".join(rng.choice(alphabet) for _ in range(n))


# ---------------------------------------------------------------- Luhn family
def luhn_digit(body):
    total = 0
    for i, ch in enumerate(reversed(body)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - total % 10) % 10)


def card(rng, grouped=None):
    prefix, n = rng.choice([("4", 16), ("51", 16), ("55", 16), ("2221", 16), ("34", 15), ("37", 15),
                            ("6011", 16), ("3528", 16), ("62", 16), ("36", 14)])
    body = prefix + digits(rng, n - len(prefix) - 1)
    num = body + luhn_digit(body)
    style = grouped if grouped is not None else rng.choice(["space", "dash", "plain"])
    if style == "plain":
        return num
    sep = " " if style == "space" else "-"
    if n == 15:
        return sep.join([num[:4], num[4:10], num[10:]])
    return sep.join(num[i:i + 4] for i in range(0, len(num), 4))


def ca_sin(rng):
    body = rng.choice("1234567") + digits(rng, 7)
    num = body + luhn_digit(body)
    return rng.choice(["%s-%s-%s", "%s %s %s"]) % (num[:3], num[3:6], num[6:])


# ---------------------------------------------------------------------- IBAN
_IBAN_BBAN = {
    "GB": lambda r: letters(r, 4) + digits(r, 14),
    "DE": lambda r: digits(r, 18),
    "FR": lambda r: digits(r, 23),
    "ES": lambda r: digits(r, 20),
    "IT": lambda r: letters(r, 1) + digits(r, 22),
    "NL": lambda r: letters(r, 4) + digits(r, 10),
    "CH": lambda r: digits(r, 17),
    "IE": lambda r: letters(r, 4) + digits(r, 14),
    "AE": lambda r: digits(r, 19),
    "SA": lambda r: digits(r, 20),
    "PL": lambda r: digits(r, 24),
    "BE": lambda r: digits(r, 12),
    "SE": lambda r: digits(r, 20),
}


def _mod97(s):
    n = "".join(str(int(c, 36)) for c in s)
    return int(n) % 97


def iban(rng, country=None, spaced=None):
    cc = country or rng.choice(sorted(_IBAN_BBAN))
    bban = _IBAN_BBAN[cc](rng)
    check = "%02d" % (98 - _mod97(bban + cc + "00"))
    raw = cc + check + bban
    if spaced if spaced is not None else rng.random() < 0.5:
        return " ".join(raw[i:i + 4] for i in range(0, len(raw), 4))
    return raw


def bic(rng):
    return letters(rng, 4) + rng.choice(["GB", "DE", "FR", "US", "IN", "SG", "CH", "NL", "ES", "IT", "AE"]) \
        + rng.choice(["2L", "22", "FF", "MM", "33", "BB", "PP", "SG"]) + rng.choice(["", "XXX", digits(rng, 3)])


# ------------------------------------------------------------------------ US
def us_ssn(rng):
    while True:
        a, g, s = rng.randrange(1, 900), rng.randrange(1, 100), rng.randrange(1, 10000)
        if a != 666:
            return "%03d-%02d-%04d" % (a, g, s)


def us_itin(rng):
    g = rng.choice(list(range(50, 66)) + list(range(70, 89)) + [90, 91, 92] + list(range(94, 100)))
    return "9%02d-%02d-%04d" % (rng.randrange(0, 100), g, rng.randrange(0, 10000))


def us_ein(rng):
    return "%02d-%07d" % (rng.choice([12, 20, 27, 36, 45, 47, 54, 61, 77, 81, 83, 84, 88, 94, 95]), rng.randrange(10 ** 7))


def aba(rng):
    while True:
        body = "%02d" % rng.choice(list(range(1, 13)) + list(range(21, 33))) + digits(rng, 6)
        d = [int(c) for c in body]
        total = 3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + (d[2] + d[5])
        return body + str((10 - total % 10) % 10)


# ------------------------------------------------------------------------ UK
def uk_nino(rng):
    first = "ABCEGHJKLMNOPRSTWXYZ"
    second = "ABCEGHJKLMNPRSTWXYZ"
    while True:
        p = rng.choice(first) + rng.choice(second)
        if p not in ("BG", "GB", "NK", "KN", "TN", "NT", "ZZ"):
            break
    num, suf = digits(rng, 6), rng.choice("ABCD")
    if rng.random() < 0.5:
        return "%s %s %s %s %s" % (p, num[:2], num[2:4], num[4:], suf)
    return p + num + suf


def uk_nhs(rng):
    while True:
        body = digits(rng, 9, first_nonzero=True)
        check = 11 - sum(int(c) * w for c, w in zip(body, range(10, 1, -1))) % 11
        if check == 11:
            check = 0
        if check != 10:
            num = body + str(check)
            return rng.choice(["%s %s %s" % (num[:3], num[3:6], num[6:]), num])


def uk_sort(rng):
    s = digits(rng, 6)
    return "%s-%s-%s" % (s[:2], s[2:4], s[4:])


# ----------------------------------------------------------------- Australia
def au_tfn(rng):
    w = [1, 4, 3, 7, 5, 8, 6, 9, 10]
    while True:
        s = digits(rng, 9, first_nonzero=True)
        if sum(int(c) * k for c, k in zip(s, w)) % 11 == 0:
            return rng.choice(["%s %s %s" % (s[:3], s[3:6], s[6:]), s])


def au_abn(rng):
    w = [10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
    while True:
        s = digits(rng, 11, first_nonzero=True)
        d = [int(c) for c in s]
        d[0] -= 1
        if sum(a * b for a, b in zip(d, w)) % 89 == 0:
            return "%s %s %s %s" % (s[:2], s[2:5], s[5:8], s[8:])


def au_medicare(rng):
    w = [1, 3, 7, 9, 1, 3, 7, 9]
    body = rng.choice("23456") + digits(rng, 7)
    check = sum(int(c) * k for c, k in zip(body, w)) % 10
    s = body + str(check) + rng.choice("123456789")
    return "%s %s %s" % (s[:4], s[4:9], s[9])


# --------------------------------------------------------------------- India
_VD = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
       [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
       [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
       [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_VP = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
       [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
       [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]
_VINV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_digit(body):
    c = 0
    for i, ch in enumerate(reversed(body)):
        c = _VD[c][_VP[(i + 1) % 8][int(ch)]]
    return str(_VINV[c])


def in_aadhaar(rng, spaced=None):
    body = rng.choice("23456789") + digits(rng, 10)
    s = body + verhoeff_digit(body)
    if spaced if spaced is not None else rng.random() < 0.7:
        return "%s %s %s" % (s[:4], s[4:8], s[8:])
    return s


def in_pan(rng):
    return letters(rng, 3) + rng.choice("PCHFATBLJG") + letters(rng, 1) + digits(rng, 4) + letters(rng, 1)


def in_gstin(rng):
    alphabet = D + U
    body = "%02d" % rng.randrange(1, 38) + in_pan(rng) + rng.choice("123456789") + "Z"
    total = 0
    for i, ch in enumerate(body):
        prod = alphabet.index(ch) * (2 if i % 2 else 1)
        total += prod // 36 + prod % 36
    return body + alphabet[(36 - total % 36) % 36]


def in_ifsc(rng):
    return rng.choice(["HDFC", "ICIC", "SBIN", "UTIB", "KKBK", "PUNB", "YESB", "IDFB"]) + "0" + digits(rng, 6)


def in_upi(rng, user):
    return "%s@%s" % (user, rng.choice(["okaxis", "okhdfcbank", "oksbi", "okicici", "ybl", "paytm", "upi", "ibl", "axl"]))


# ---------------------------------------------------------------- EU national
def de_steuerid(rng):
    while True:
        body = rng.choice("123456789") + digits(rng, 9)
        counts = sorted(body.count(c) for c in set(body))
        if counts.count(2) == 1 and max(counts) == 2 and len(set(body)) == 9:
            break
    product = 10
    for ch in body:
        s = (int(ch) + product) % 10 or 10
        product = (s * 2) % 11
    check = 11 - product
    return body + str(0 if check == 10 else check)


def fr_nir(rng):
    body = rng.choice("12") + "%02d" % rng.randrange(40, 100) + "%02d" % rng.randrange(1, 13) \
        + "%02d" % rng.randrange(1, 96) + "%03d" % rng.randrange(1, 990) + "%03d" % rng.randrange(1, 999)
    key = "%02d" % (97 - int(body) % 97)
    if rng.random() < 0.5:
        return "%s %s %s %s %s %s %s" % (body[0], body[1:3], body[3:5], body[5:7], body[7:10], body[10:13], key)
    return body + key


_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def es_dni(rng):
    n = rng.randrange(10 ** 7, 10 ** 8)
    return "%08d%s" % (n, _DNI[n % 23])


def es_nie(rng):
    lead = rng.choice("XYZ")
    n = rng.randrange(10 ** 6, 10 ** 7)
    return "%s%07d%s" % (lead, n, _DNI[int(str("XYZ".index(lead)) + "%07d" % n) % 23])


_CF_ODD = {**{str(i): v for i, v in enumerate([1, 0, 5, 7, 9, 13, 15, 17, 19, 21])},
           **{c: v for c, v in zip(U, [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12, 14, 16,
                                       10, 22, 25, 24, 23])}}


def it_cf(rng):
    cons = "BCDFGHJKLMNPQRSTVWXYZ"
    body = letters(rng, 6, cons) + "%02d" % rng.randrange(40, 100) + rng.choice("ABCDEHLMPRST") \
        + "%02d" % rng.choice(list(range(1, 29)) + list(range(41, 69))) + rng.choice(U) + digits(rng, 3)
    total = 0
    for i, ch in enumerate(body):
        if i % 2 == 0:
            total += _CF_ODD[ch]
        else:
            total += int(ch) if ch.isdigit() else ord(ch) - 65
    return body + chr(65 + total % 26)


def eu_vat(rng):
    kind = rng.choice(["DE", "FR", "IT", "ES", "NL", "GB", "IE", "BE", "PL", "SE", "AT"])
    if kind == "IT":
        body = digits(rng, 10)
        total = 0
        for i, ch in enumerate(body):
            d = int(ch)
            if i % 2 == 1:
                d = d * 2
                if d > 9:
                    d -= 9
            total += d
        return "IT" + body + str((10 - total % 10) % 10)
    if kind == "FR":
        siren = digits(rng, 9)
        return "FR%02d%s" % ((12 + 3 * (int(siren) % 97)) % 97, siren)
    if kind == "ES":
        return "ES" + rng.choice("ABCDEFGH") + digits(rng, 7) + rng.choice(D)
    if kind == "NL":
        return "NL" + digits(rng, 9) + "B" + "%02d" % rng.randrange(1, 99)
    if kind == "BE":
        base = rng.randrange(2 * 10 ** 6, 10 ** 7)       # 7 digits, then leading 0
        return "BE0%07d%02d" % (base, 97 - base % 97)
    n = {"DE": 9, "GB": 9, "IE": 7, "PL": 10, "SE": 12, "AT": 8}[kind]
    if kind == "IE":
        return "IE" + digits(rng, 7) + rng.choice(U)
    if kind == "AT":
        return "ATU" + digits(rng, 8)
    return kind + digits(rng, n, first_nonzero=True)


# -------------------------------------------------------------------- Brazil
def br_cpf(rng, formatted=None):
    d = [rng.randrange(10) for _ in range(9)]
    for _ in range(2):
        s = sum(v * w for v, w in zip(d, range(len(d) + 1, 1, -1)))
        d.append((s * 10 % 11) % 10)
    s = "".join(map(str, d))
    if formatted if formatted is not None else rng.random() < 0.7:
        return "%s.%s.%s-%s" % (s[:3], s[3:6], s[6:9], s[9:])
    return s


def br_cnpj(rng):
    d = [rng.randrange(10) for _ in range(8)] + [0, 0, 0, 1]
    for weights in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        r = sum(v * w for v, w in zip(d, weights)) % 11
        d.append(0 if r < 2 else 11 - r)
    s = "".join(map(str, d))
    return "%s.%s.%s/%s-%s" % (s[:2], s[2:5], s[5:8], s[8:12], s[12:])


# ----------------------------------------------------------------- Singapore
def sg_nric(rng):
    lead = rng.choice("STFG")
    num = digits(rng, 7)
    total = sum(int(c) * w for c, w in zip(num, [2, 7, 6, 5, 4, 3, 2])) + (4 if lead in "TG" else 0)
    table = "JZIHGFEDCBA" if lead in "ST" else "XWUTRQPNMLK"
    return lead + num + table[total % 11]


# ----------------------------------------------------------- network / crypto
def ipv4(rng):
    return rng.choice(["10.%d.%d.%d", "192.168.%d.%d", "172.16.%d.%d", "203.0.%d.%d", "54.%d.%d.%d", "81.%d.%d.%d"]
                      ).replace("%d", "{}").format(*[rng.randrange(1, 255) for _ in range(3)])


def ipv6(rng):
    groups = ["%x" % rng.randrange(1, 65536) for _ in range(8)]
    if rng.random() < 0.5:
        return "2001:db8:" + ":".join(groups[:2]) + "::" + groups[7]
    return ":".join(groups)


def mac(rng):
    sep = rng.choice([":", "-"])
    s = sep.join("%02x" % rng.randrange(256) for _ in range(6))
    return s.upper() if rng.random() < 0.5 else s


_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def btc_legacy(rng):
    payload = bytes([rng.choice([0, 5])]) + bytes(rng.randrange(256) for _ in range(20))
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = _B58[r] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + out


def eth(rng):
    return "0x" + "".join(rng.choice("0123456789abcdef") for _ in range(40))


def btc_bech32(rng):
    # format only (checksum not computed): detectors treat bc1 addresses by shape
    return "bc1q" + "".join(rng.choice("qpzry9x8gf2tvdw0s3jn54khce6mua7l") for _ in range(38))


# ------------------------------------------------------------------- secrets
_AL = string.ascii_letters + D


def rand(rng, n, alphabet=_AL):
    return "".join(rng.choice(alphabet) for _ in range(n))


def _b64url(rng, n):
    return rand(rng, n, _AL + "-_")


def secret(rng, kind=None):
    """(kind, value). Shapes follow public documentation of each key format; values are random."""
    kind = kind or rng.choice(sorted(SECRETS))
    return kind, SECRETS[kind](rng)


SECRETS = {
    "aws_access_key": lambda r: "AKIA" + rand(r, 16, U + "234567"),
    "aws_secret_key": lambda r: rand(r, 40, _AL + "+/"),
    "github_pat": lambda r: "ghp_" + rand(r, 36),
    "github_fine_pat": lambda r: "github_pat_" + rand(r, 22) + "_" + rand(r, 59),
    "gitlab_pat": lambda r: "glpat-" + rand(r, 20, _AL + "-_"),
    "slack_bot": lambda r: "xoxb-%s-%s-%s" % (digits(r, 12), digits(r, 13), rand(r, 24)),
    "slack_webhook": lambda r: "https://hooks.slack.com/services/T%s/B%s/%s" % (rand(r, 10, U + D), rand(r, 10, U + D), rand(r, 24)),
    "stripe_live": lambda r: "sk_live_" + rand(r, 48),
    "stripe_restricted": lambda r: "rk_live_" + rand(r, 32),
    "openai": lambda r: "sk-proj-" + _b64url(r, 64),
    "anthropic": lambda r: "sk-ant-api03-" + _b64url(r, 86) + "AA",
    "google_api": lambda r: "AIza" + _b64url(r, 35),
    "azure_storage": lambda r: "DefaultEndpointsProtocol=https;AccountName=%s;AccountKey=%s==;EndpointSuffix=core.windows.net" % (
        rand(r, 12, string.ascii_lowercase + D), rand(r, 86, _AL + "+/")),
    "sendgrid": lambda r: "SG.%s.%s" % (_b64url(r, 22), _b64url(r, 43)),
    "twilio": lambda r: "SK" + rand(r, 32, "0123456789abcdef"),
    "npm": lambda r: "npm_" + rand(r, 36),
    "hf": lambda r: "hf_" + rand(r, 34),
    "jwt": lambda r: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ" + _b64url(r, 60) + "." + _b64url(r, 43),
    "pem": lambda r: "-----BEGIN RSA PRIVATE KEY-----\n" + "\n".join(rand(r, 64, _AL + "+/") for _ in range(4))
           + "\n-----END RSA PRIVATE KEY-----",
    "postgres_url": lambda r: "postgres://%s:%s@db-%s.internal:5432/%s" % (
        rand(r, 6, string.ascii_lowercase), rand(r, 14, _AL + "!$%"), rand(r, 4, string.ascii_lowercase), rand(r, 6, string.ascii_lowercase)),
    "mongodb_url": lambda r: "mongodb+srv://%s:%s@cluster0.%s.mongodb.net/prod" % (
        rand(r, 6, string.ascii_lowercase), rand(r, 16), rand(r, 5, string.ascii_lowercase + D)),
    "bearer": lambda r: "Bearer " + _b64url(r, 40),
    "hex_token": lambda r: rand(r, 40, "0123456789abcdef"),
    "password": lambda r: rand(r, 5) + r.choice("!@#$%&*") + rand(r, 5) + r.choice(D) + r.choice("!@#$%&*"),
}
# the secret part of a value when only part of it is the credential
SECRET_CORE = {
    "postgres_url": lambda v: v.split("://", 1)[1].split("@", 1)[0].split(":", 1)[1],
    "mongodb_url": lambda v: v.split("://", 1)[1].split("@", 1)[0].split(":", 1)[1],
    "azure_storage": lambda v: v.split("AccountKey=", 1)[1].split(";", 1)[0],
    "bearer": lambda v: v.split(" ", 1)[1],
    "slack_webhook": lambda v: v.rsplit("/", 1)[1],
    "pem": lambda v: "\n".join(v.split("\n")[1:-1]),
}
