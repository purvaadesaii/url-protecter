import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
from sklearn.ensemble import RandomForestClassifier

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.detector import classify_url, extract_features, normalize_url  # noqa: E402
from app import create_app  # noqa: E402


class DetectorTests(unittest.TestCase):
    def test_normalizes_bare_domain(self):
        self.assertEqual(normalize_url("example.com"), "https://example.com")

    def test_rejects_non_http_scheme(self):
        with self.assertRaises(ValueError):
            normalize_url("javascript:alert(1)")

    def test_rejects_malformed_authority(self):
        with self.assertRaises(ValueError):
            normalize_url("http://[")

    def test_ip_and_suspicious_indicators_are_extracted(self):
        features = extract_features("http://192.0.2.10/login/verify?account=1")
        self.assertEqual(features[6], 1)
        self.assertGreaterEqual(features[7], 2)

    def test_analyze_returns_expected_result_shape(self):
        safe = extract_features("https://www.example.com")
        risky = extract_features("http://secure-account-verify.example.test/login")
        model = RandomForestClassifier(n_estimators=20, random_state=1)
        model.fit([safe, risky], [0, 1])
        with tempfile.TemporaryDirectory() as directory:
            model_path = Path(directory) / "model.joblib"
            joblib.dump(model, model_path)
            result = classify_url("example.com", model_path)
        self.assertEqual(
            set(result), {"url", "label", "risk_score", "message", "signals"}
        )
        self.assertEqual(len(result["signals"]), 4)
        self.assertGreaterEqual(result["risk_score"], 0)
        self.assertLessEqual(result["risk_score"], 100)

    def test_api_persists_and_returns_detection(self):
        app = create_app()
        client = app.test_client()
        classification = {
            "url": "https://example.com",
            "label": "Safe",
            "risk_score": 4,
            "message": "No strong phishing indicators were found in this URL.",
        }
        with patch("app.routes.api.classify_url", return_value=classification), \
                patch("app.routes.api.save_detection", return_value=12):
            response = client.post("/api/analyze", json={"url": "example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["id"], 12)

    def test_api_rejects_unsupported_scheme(self):
        response = create_app().test_client().post(
            "/api/analyze", json={"url": "javascript:alert(1)"}
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
