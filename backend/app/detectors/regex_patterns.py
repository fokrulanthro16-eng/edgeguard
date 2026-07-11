"""Compiled regular expressions and structural validators for every supported
sensitive data category.

Patterns are intentionally conservative (favor precision) since EdgeGuard
runs continuously in the background -- a noisy false-positive-prone detector
would train the user to ignore alerts. Where a checksum or structural
algorithm exists (Luhn for cards, mod-97 for IBAN, base64url decoding for
JWTs, octet-range checks for IPv4) it is applied as a secondary filter after
the regex matches.
"""

from __future__ import annotations

import base64
import json
import re

from app.domain.enums import SensitiveDataType

# ---------------------------------------------------------------------------
# Compiled patterns
# ---------------------------------------------------------------------------

PATTERNS: dict[SensitiveDataType, re.Pattern[str]] = {
    SensitiveDataType.EMAIL: re.compile(
        r"\b[A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?){1,}\b"
    ),
    SensitiveDataType.PASSWORD: re.compile(
        r"(?i)\b(?:password|passwd|pwd|pass)\s*[:=]\s*['\"]?(?P<value>[^\s'\"]{4,64})['\"]?"
    ),
    SensitiveDataType.CREDIT_CARD: re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    SensitiveDataType.PHONE_NUMBER: re.compile(
        r"(?<!\w)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?)?\d{3,4}[ .-]?\d{3,4}(?:[ .-]?\d{2,4})?(?!\w)"
    ),
    SensitiveDataType.API_KEY: re.compile(
        r"(?i)\b(?:api[_-]?key|apikey|api[_-]?secret|client[_-]?secret)\s*[:=]\s*['\"]?"
        r"(?P<value>[A-Za-z0-9_\-\.]{16,64})['\"]?"
    ),
    SensitiveDataType.AWS_KEY: re.compile(r"\b(?:AKIA|ABIA|ACCA|ASIA)[A-Z0-9]{16}\b"),
    SensitiveDataType.AZURE_KEY: re.compile(
        r"(?i)(?:\b(?:AccountKey|SharedAccessKey|client_secret)\s*=\s*(?P<value>[A-Za-z0-9+/]{40,88}={0,2})"
        r"|\bDefaultEndpointsProtocol=https;AccountName=[A-Za-z0-9]+;AccountKey=[A-Za-z0-9+/=]{20,})"
    ),
    SensitiveDataType.GOOGLE_API_KEY: re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    SensitiveDataType.GITHUB_TOKEN: re.compile(
        r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,255}\b"
    ),
    SensitiveDataType.JWT: re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{10,}\b"),
    SensitiveDataType.OAUTH_TOKEN: re.compile(
        r"\b(?:xox[baprs]|sk-[a-zA-Z0-9]|pk_(?:live|test))[A-Za-z0-9_\-]{10,255}\b"
    ),
    SensitiveDataType.BEARER_TOKEN: re.compile(
        r"(?i)\bbearer\s+(?P<value>[A-Za-z0-9\-_\.=]{16,512})(?=\s|$)"
    ),
    SensitiveDataType.PRIVATE_KEY: re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"
    ),
    SensitiveDataType.SSH_KEY: re.compile(
        r"\bssh-(?:rsa|ed25519|dss|ecdsa[a-z0-9\-]*)\s+[A-Za-z0-9+/]{20,}={0,2}(?:\s+\S+@\S+)?"
    ),
    SensitiveDataType.IP_ADDRESS: re.compile(
        r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"
        r"|\b(?:[A-Fa-f0-9]{1,4}:){7}[A-Fa-f0-9]{1,4}\b"
    ),
    SensitiveDataType.MAC_ADDRESS: re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"),
    SensitiveDataType.PASSPORT_NUMBER: re.compile(
        r"(?i)\bpassport\s*(?:no\.?|number|#)?\s*[:=]?\s*(?P<value>[A-Z][0-9]{7,8}|[A-Z0-9]{6,9})\b"
    ),
    SensitiveDataType.NATIONAL_ID: re.compile(
        r"\b\d{3}-\d{2}-\d{4}\b"  # US SSN format
        r"|\b\d{6}[-\s]?\d{7}\b"  # generic national-ID-like 13 digit format (e.g. Aadhaar-style)
    ),
    SensitiveDataType.DRIVING_LICENSE: re.compile(
        r"(?i)\bdriv(?:er|ing)\s*(?:license|licence)\s*(?:no\.?|number|#)?\s*[:=]?\s*(?P<value>[A-Z0-9-]{6,15})\b"
    ),
    SensitiveDataType.BANK_ACCOUNT: re.compile(
        r"(?i)\b(?:account|acct)\s*(?:no\.?|number|#)?\s*[:=]?\s*(?P<value>\d{8,17})\b"
    ),
    SensitiveDataType.IBAN: re.compile(
        r"\b[A-Z]{2}\d{2}[ ]?[A-Z0-9]{4}[ ]?\d{4}[ ]?\d{4}[ ]?(?:\d{4}[ ]?){0,3}\d{0,4}\b"
    ),
    SensitiveDataType.CRYPTO_WALLET: re.compile(
        r"\b(?:bc1[a-z0-9]{25,59}|[13][a-km-zA-HJ-NP-Z1-9]{25,34}|0x[a-fA-F0-9]{40})\b"
    ),
    SensitiveDataType.PERSONAL_NAME: re.compile(
        r"\b(?i:my name is|i am|i'm|this is)\s+(?P<value>[A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})\b"
    ),
    SensitiveDataType.MEDICAL_INFO: re.compile(
        r"(?i)\b(?:diagnos(?:is|ed)|prescri(?:bed|ption)|patient\s+id|medical\s+record\s*(?:no\.?|#)?"
        r"|blood\s+type|hiv|diabetes|icd-10)\b[^\n]{0,80}"
    ),
    SensitiveDataType.SOURCE_CODE_SECRET: re.compile(
        r"(?i)\b(?:secret[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*['\"]?"
        r"(?P<value>[A-Za-z0-9_\-\.\/+]{12,128})['\"]?"
    ),
    SensitiveDataType.DB_CONNECTION_STRING: re.compile(
        r"(?i)\b(?P<value>(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|mssql|amqp)://"
        r"[A-Za-z0-9_.\-]+(?::[^\s@/]+)?@[A-Za-z0-9_.\-]+(?::\d+)?(?:/[A-Za-z0-9_.\-]*)?)"
    ),
    SensitiveDataType.ENV_SECRET: re.compile(
        r"(?m)^[A-Z_][A-Z0-9_]*(?:SECRET|TOKEN|API_KEY|PASSWORD|PRIVATE_KEY)\s*=\s*(?P<value>\S+)$"
    ),
    SensitiveDataType.URL_WITH_SECRET: re.compile(r"\bhttps?://(?P<value>[^\s:@/]+:[^\s:@/]+)@[^\s'\"]+"),
    SensitiveDataType.AUTHORIZATION_HEADER: re.compile(
        r"(?i)\bauthorization\s*:\s*(?P<value>(?:Basic|Digest|ApiKey|Bearer|Token|Negotiate)\s+"
        r"[A-Za-z0-9_\-\.=:+/]{8,512})"
    ),
    SensitiveDataType.SENSITIVE_FILENAME: re.compile(
        r"(?i)\b[\w./\\-]*(?:id_rsa|id_ed25519|id_ecdsa|id_dsa|\.env(?:\.\w+)?|\.pem|\.pfx|\.p12|"
        r"\.pgpass|credentials\.json|secrets?\.ya?ml|\.npmrc|\.netrc|\.git-credentials|known_hosts|"
        r"service[-_]account[\w.-]*\.json|wallet\.dat|\.keystore)\b"
    ),
}


# ---------------------------------------------------------------------------
# Structural validators (checksum-level verification beyond regex shape)
# ---------------------------------------------------------------------------


def luhn_check(number: str) -> bool:
    """Validate a credit-card-like digit string using the Luhn (mod 10) algorithm."""
    digits = [int(d) for d in re.sub(r"\D", "", number)]
    if len(digits) < 13 or len(digits) > 19:
        return False
    checksum = 0
    parity = len(digits) % 2
    for i, digit in enumerate(digits):
        if i % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


_DUMMY_CARD_NUMBERS = {
    "4111111111111111",
    "4242424242424242",
    "4012888888881881",
    "5555555555554444",
    "5105105105105100",
    "378282246310005",
    "371449635398431",
    "6011111111111117",
    "3530111333300000",
    "30569309025904",
}


def is_dummy_card_number(number: str) -> bool:
    """Return True for well-known test/sample card numbers used in documentation."""
    digits_only = re.sub(r"\D", "", number)
    return digits_only in _DUMMY_CARD_NUMBERS


_IBAN_COUNTRY_LENGTHS = {
    "AL": 28,
    "AD": 24,
    "AT": 20,
    "AZ": 28,
    "BH": 22,
    "BE": 16,
    "BA": 20,
    "BR": 29,
    "BG": 22,
    "CR": 22,
    "HR": 21,
    "CY": 28,
    "CZ": 24,
    "DK": 18,
    "DO": 28,
    "EE": 20,
    "FO": 18,
    "FI": 18,
    "FR": 27,
    "GE": 22,
    "DE": 22,
    "GI": 23,
    "GR": 27,
    "GL": 18,
    "GT": 28,
    "HU": 28,
    "IS": 26,
    "IE": 22,
    "IL": 23,
    "IT": 27,
    "JO": 30,
    "KZ": 20,
    "KW": 30,
    "LV": 21,
    "LB": 28,
    "LI": 21,
    "LT": 20,
    "LU": 20,
    "MK": 19,
    "MT": 31,
    "MR": 27,
    "MU": 30,
    "MC": 27,
    "MD": 24,
    "ME": 22,
    "NL": 18,
    "NO": 15,
    "PK": 24,
    "PS": 29,
    "PL": 28,
    "PT": 25,
    "QA": 29,
    "RO": 24,
    "SM": 27,
    "SA": 24,
    "RS": 22,
    "SK": 24,
    "SI": 19,
    "ES": 24,
    "SE": 24,
    "CH": 21,
    "TN": 24,
    "TR": 26,
    "AE": 23,
    "GB": 22,
    "VG": 24,
}


def iban_check(value: str) -> bool:
    """Validate an IBAN using the ISO 7064 mod-97-10 checksum."""
    candidate = value.replace(" ", "").upper()
    if len(candidate) < 15 or len(candidate) > 34:
        return False
    country = candidate[:2]
    expected_len = _IBAN_COUNTRY_LENGTHS.get(country)
    if expected_len is not None and len(candidate) != expected_len:
        return False
    rearranged = candidate[4:] + candidate[:4]
    numeric = "".join(str(int(ch, 36)) for ch in rearranged)
    try:
        return int(numeric) % 97 == 1
    except ValueError:
        return False


_PRIVATE_IP_PREFIXES = (
    "10.",
    "172.16.",
    "172.17.",
    "172.18.",
    "172.19.",
    "172.2",
    "172.3",
    "192.168.",
    "127.",
)


def is_routable_ip(ip: str) -> bool:
    """Return True for globally-routable (i.e. more sensitive) IPv4 addresses.

    Private/loopback ranges are still flagged by the detector but scored with
    lower confidence since they are far less likely to constitute a leak.
    """
    return not ip.startswith(_PRIVATE_IP_PREFIXES)


def is_valid_ipv4(ip: str) -> bool:
    """Return True if every dotted-decimal octet of `ip` is in the valid 0-255 range."""
    parts = ip.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit() or not 0 <= int(part) <= 255:
            return False
        if len(part) > 1 and part[0] == "0":
            return False
    return True


def jwt_structure_valid(token: str) -> bool:
    """Return True if `token` has a structurally valid JWT header/payload (base64url JSON)."""
    parts = token.split(".")
    if len(parts) != 3:
        return False
    header, payload, signature = parts
    if not signature:
        return False
    for segment in (header, payload):
        padded = segment + "=" * (-len(segment) % 4)
        try:
            decoded = base64.urlsafe_b64decode(padded)
            json.loads(decoded)
        except (ValueError, UnicodeDecodeError):
            return False
    return True
