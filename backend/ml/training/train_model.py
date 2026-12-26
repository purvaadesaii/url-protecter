import csv
import sys
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
from app.services.detector import extract_features, normalize_url  # noqa: E402


def main():
    data_file = BACKEND_DIR / "ml" / "data" / "training_urls.csv"
    model_file = BACKEND_DIR / "ml" / "models" / "url_model.joblib"
    urls, labels = [], []
    with data_file.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            url = normalize_url(row["url"])
            urls.append(extract_features(url))
            labels.append(int(row["label"]))

    x_train, x_test, y_train, y_test = train_test_split(
        urls, labels, test_size=0.25, random_state=42, stratify=labels
    )
    model = RandomForestClassifier(
        n_estimators=160, max_depth=7, class_weight="balanced", random_state=42
    )
    model.fit(x_train, y_train)
    print("Holdout accuracy: {:.1%}".format(accuracy_score(y_test, model.predict(x_test))))
    model.fit(urls, labels)
    model_file.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_file)
    print("Saved model to {}".format(model_file))


if __name__ == "__main__":
    main()
