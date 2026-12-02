import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from ..database import ModelVersion, SessionLocal

MODEL_VERSION = "v1.0.0-rf"
FEATURE_NAMES = [
    "metadata_risk",
    "follower_risk",
    "engagement_risk",
    "behavioral_risk",
    "content_risk",
    "image_risk",
    "network_risk",
    "completeness",
]


def _generate_training_dataframe(seed: int = 42, n_samples: int = 600) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    half = n_samples // 2

    genuine = pd.DataFrame({
        "metadata_risk": rng.uniform(0.0, 0.28, half),
        "follower_risk": rng.uniform(0.0, 0.25, half),
        "engagement_risk": rng.uniform(0.0, 0.25, half),
        "behavioral_risk": rng.uniform(0.0, 0.25, half),
        "content_risk": rng.uniform(0.0, 0.25, half),
        "image_risk": rng.uniform(0.0, 0.20, half),
        "network_risk": rng.uniform(0.0, 0.15, half),
        "completeness": rng.uniform(0.65, 1.0, half),
        "label": 0,
    })

    suspicious = pd.DataFrame({
        "metadata_risk": rng.uniform(0.30, 0.95, half),
        "follower_risk": rng.uniform(0.25, 0.95, half),
        "engagement_risk": rng.uniform(0.20, 0.90, half),
        "behavioral_risk": rng.uniform(0.25, 0.95, half),
        "content_risk": rng.uniform(0.25, 0.95, half),
        "image_risk": rng.uniform(0.15, 0.90, half),
        "network_risk": rng.uniform(0.10, 0.90, half),
        "completeness": rng.uniform(0.0, 0.55, half),
        "label": 1,
    })
    return pd.concat([genuine, suspicious], ignore_index=True)


class ProfileMLClassifier:
    def __init__(self) -> None:
        df = _generate_training_dataframe()
        X = df[FEATURE_NAMES].values
        y = df["label"].values
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

        self.scaler = StandardScaler()
        X_train_s = self.scaler.fit_transform(X_train)
        X_test_s = self.scaler.transform(X_test)

        self.model = RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)
        self.model.fit(X_train_s, y_train)

        preds = self.model.predict(X_test_s)
        self.metrics = {
            "version": MODEL_VERSION,
            "algorithm": "RandomForestClassifier + StandardScaler",
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds)), 4),
            "recall": round(float(recall_score(y_test, preds)), 4),
            "f1": round(float(f1_score(y_test, preds)), 4),
            "training_samples": len(df),
            "feature_importance": {
                name: round(float(imp), 4)
                for name, imp in zip(FEATURE_NAMES, self.model.feature_importances_)
            },
        }

    def ensure_persisted(self) -> None:
        with SessionLocal() as db:
            if not db.get(ModelVersion, MODEL_VERSION):
                db.add(
                    ModelVersion(
                        version=MODEL_VERSION,
                        algorithm=self.metrics["algorithm"],
                        accuracy=self.metrics["accuracy"],
                        precision_score=self.metrics["precision"],
                        recall_score=self.metrics["recall"],
                        f1_score=self.metrics["f1"],
                        training_samples=self.metrics["training_samples"],
                        feature_names_json=json.dumps(self.metrics["feature_importance"]),
                    )
                )
                db.commit()

    def predict(self, module_outputs: dict, unavailable_count: int) -> dict:
        vec = np.array([[
            float(module_outputs["metadata"]["risk_score"]),
            float(module_outputs["follower"]["risk_score"]),
            float(module_outputs["engagement"]["risk_score"]),
            float(module_outputs["behavioral"]["risk_score"]),
            float(module_outputs["content"]["risk_score"]),
            float(module_outputs["image"]["risk_score"]),
            float(module_outputs["network"]["risk_score"]),
            float(module_outputs["metadata"]["completeness"]),
        ]])
        vec_s = self.scaler.transform(vec)
        probs = self.model.predict_proba(vec_s)[0]
        fraud_prob = round(float(probs[1]), 4)

        # Distinct confidence estimation penalized by missing/unavailable data
        data_penalty = min(0.45, unavailable_count * 0.08)
        raw_margin = abs(fraud_prob - 0.5) * 2.0
        model_confidence = round(max(0.15, min(0.99, (0.55 + 0.45 * raw_margin) - data_penalty)), 4)

        # Never classify as SUSPICIOUS on a single isolated indicator alone
        triggered_modules = sum(
            1
            for k in ("metadata", "follower", "engagement", "behavioral", "content", "image", "network")
            if module_outputs[k]["risk_score"] >= 0.25
        )

        if unavailable_count >= 4 or model_confidence < 0.45:
            classification = "INCONCLUSIVE"
        elif fraud_prob >= 0.62 and triggered_modules >= 2:
            classification = "SUSPICIOUS"
        elif fraud_prob <= 0.38 and triggered_modules <= 1:
            classification = "GENUINE INDICATORS"
        else:
            classification = "INCONCLUSIVE"

        return {
            "classification": classification,
            "fraud_probability": fraud_prob,
            "model_confidence": model_confidence,
            "triggered_modules": triggered_modules,
            "model_version": MODEL_VERSION,
            "feature_importance": self.metrics["feature_importance"],
        }


ml_classifier = ProfileMLClassifier()
