import ipaddress
import re
from urllib.parse import urlsplit

import joblib

SUSPICIOUS_WORDS = (
    "account", "confirm", "login", "secure", "signin", "update", "verify", "wallet",
)
SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly")
FEATURE_NAMES = (
    "url_length", "hostname_length", "dot_count", "hyphen_count", "at_count",
    "https", "ip_host", "suspicious_word_count", "shortener", "subdomain_count",
    "path_depth", "query_present", "nonstandard_port",
)


class DetectorError(Exception):
    pass


def normalize_url(value):
    value = value.strip()
    if not value:
        raise ValueError("Enter a URL to analyze.")
    if len(value) > 2048:
        raise ValueError("URL must be 2048 characters or fewer.")
    if not re.match(r"^https?://", value, re.IGNORECASE):
        host_with_port = re.match(
            r"^(?:localhost|(?:[A-Za-z0-9-]+\.)+[A-Za-z0-9-]+):\d+(?:/|$)",
            value,
            re.IGNORECASE,
        )
        if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value) and not host_with_port:
            raise ValueError("Enter a valid HTTP or HTTPS URL.")
        value = "https://" + value
    try:
        parts = urlsplit(value)
    except ValueError as error:
        raise ValueError("Enter a valid HTTP or HTTPS URL.") from error
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise ValueError("Enter a valid HTTP or HTTPS URL.")
    return value


def extract_features(url):
    parts = urlsplit(url)
    hostname = (parts.hostname or "").lower()
    try:
        ipaddress.ip_address(hostname)
        ip_host = 1
    except ValueError:
        ip_host = 0

    try:
        port = parts.port
    except ValueError:
        raise ValueError("URL contains an invalid port.")

    lowered = url.lower()
    values = [
        len(url),
        len(hostname),
        url.count("."),
        url.count("-"),
        url.count("@"),
        int(parts.scheme.lower() == "https"),
        ip_host,
        sum(word in lowered for word in SUSPICIOUS_WORDS),
        int(any(hostname.endswith(item.strip()) for item in SHORTENERS)),
        max(0, len(hostname.split(".")) - 2),
        len([segment for segment in parts.path.split("/") if segment]),
        int(bool(parts.query)),
        int(port is not None and port not in (80, 443)),
    ]
    return values


def classify_url(value, model_path):
    url = normalize_url(value)
    try:
        model = joblib.load(model_path)
    except (OSError, ValueError, EOFError) as error:
        raise DetectorError("Model file is missing or invalid.") from error

    features = extract_features(url)
    probabilities = model.predict_proba([features])[0]
    class_index = list(model.classes_).index(1)
    phishing_probability = float(probabilities[class_index])
    score = round(phishing_probability * 100)

    if score >= 70:
        label = "Phishing"
    elif score >= 35:
        label = "Suspicious"
    else:
        label = "Safe"
    parts = urlsplit(url)
    hostname = (parts.hostname or "").lower()
    has_ip_host = False
    try:
        ipaddress.ip_address(hostname)
        has_ip_host = True
    except ValueError:
        pass
    suspicious_word_count = sum(word in url.lower() for word in SUSPICIOUS_WORDS)
    is_shortened = any(hostname.endswith(domain) for domain in SHORTENERS)
    return {
        "url": url,
        "label": label,
        "risk_score": score,
        "message": {
            "Phishing": "High-risk URL patterns detected. Avoid entering sensitive information.",
            "Suspicious": "Some unusual URL patterns were found. Check the address carefully.",
            "Safe": "No strong phishing indicators were found in this URL.",
        }[label],
        "signals": [
            {
                "name": "HTTPS in URL",
                "value": "Present" if parts.scheme.lower() == "https" else "Not present",
                "status": "neutral" if parts.scheme.lower() == "https" else "warning",
            },
            {
                "name": "IP address in host",
                "value": "Detected" if has_ip_host else "Not detected",
                "status": "warning" if has_ip_host else "neutral",
            },
            {
                "name": "URL shortener",
                "value": "Detected" if is_shortened else "Not detected",
                "status": "warning" if is_shortened else "neutral",
            },
            {
                "name": "Suspicious terms",
                "value": "{} found".format(suspicious_word_count)
                if suspicious_word_count else "None found",
                "status": "warning" if suspicious_word_count else "neutral",
            },
        ],
    }
