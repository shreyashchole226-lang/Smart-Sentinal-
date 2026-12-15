"""
Multi-model AI ensemble for electricity theft risk scoring.

Models combined:
  1. Random Forest        -> supervised classifier (known theft-pattern labels)
  2. Gradient Boosting     -> supervised classifier (stands in for XGBoost;
                              swap in `xgboost.XGBClassifier` if the package
                              is installed - see _build_xgb_or_gb())
  3. Autoencoder (MLP)    -> unsupervised reconstruction-error anomaly score,
                              catches NOVEL theft patterns the labeled data
                              never saw

Each model outputs a 0-100 score. The ensemble score is a weighted average.
A lightweight, dependency-free "explainability" layer reports which
engineered features pushed the score up (stand-in for a full SHAP report -
swap in the `shap` library for production-grade explanations).

This module is intentionally self-contained: it can generate synthetic
training data so the whole platform is runnable/demoable without a real
utility company's dataset. Replace `generate_synthetic_dataset()` with a
loader for real smart-meter data when you have it.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
import joblib
import os

MODEL_DIR = "./data/models"
MODEL_VERSION = "smartgrid-sentinel-ensemble-v1.0"

FEATURE_COLUMNS = [
    "avg_kwh_7d",
    "avg_kwh_prior_30d",
    "pct_drop_recent_vs_baseline",
    "night_current_ratio",
    "voltage_current_mismatch",
    "power_factor_avg",
    "power_factor_std",
    "load_vs_contracted_ratio",
    "transformer_loss_share",
]


# --------------------------------------------------------------------------
# Synthetic data generation (swap for real ingestion pipeline later)
# --------------------------------------------------------------------------
def generate_synthetic_dataset(n_samples: int = 4000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    is_theft = rng.integers(0, 2, size=n_samples)  # roughly balanced for training

    df = pd.DataFrame({"is_theft": is_theft})

    # Normal consumers: stable usage, small drop, healthy PF, low night ratio
    # Theft consumers: sharp drop, distorted PF, high night current ratio,
    # voltage/current mismatch, higher share of unexplained transformer loss
    df["avg_kwh_prior_30d"] = rng.normal(80, 12, n_samples).clip(20, 200)

    drop_pct_normal = rng.normal(0.05, 0.05, n_samples)
    drop_pct_theft = rng.normal(0.45, 0.15, n_samples)
    df["pct_drop_recent_vs_baseline"] = np.where(
        is_theft == 1, drop_pct_theft, drop_pct_normal
    ).clip(-0.2, 0.95)

    df["avg_kwh_7d"] = (
        df["avg_kwh_prior_30d"] * (1 - df["pct_drop_recent_vs_baseline"])
    ).clip(1, 250)

    df["night_current_ratio"] = np.where(
        is_theft == 1,
        rng.normal(0.55, 0.15, n_samples),
        rng.normal(0.20, 0.08, n_samples),
    ).clip(0.01, 1.2)

    df["voltage_current_mismatch"] = np.where(
        is_theft == 1,
        rng.normal(0.35, 0.15, n_samples),
        rng.normal(0.05, 0.03, n_samples),
    ).clip(0, 1)

    df["power_factor_avg"] = np.where(
        is_theft == 1,
        rng.normal(0.72, 0.1, n_samples),
        rng.normal(0.93, 0.04, n_samples),
    ).clip(0.3, 1.0)

    df["power_factor_std"] = np.where(
        is_theft == 1,
        rng.normal(0.12, 0.05, n_samples),
        rng.normal(0.03, 0.015, n_samples),
    ).clip(0.001, 0.4)

    df["load_vs_contracted_ratio"] = rng.normal(0.6, 0.2, n_samples).clip(0.05, 1.5)

    df["transformer_loss_share"] = np.where(
        is_theft == 1,
        rng.normal(0.18, 0.08, n_samples),
        rng.normal(0.06, 0.03, n_samples),
    ).clip(0, 0.6)

    return df


# --------------------------------------------------------------------------
# Model wrapper
# --------------------------------------------------------------------------
@dataclass
class EnsembleWeights:
    rf: float = 0.35
    xgb: float = 0.35
    autoencoder: float = 0.30


class TheftDetectionEnsemble:
    def __init__(self, weights: EnsembleWeights = EnsembleWeights()):
        self.weights = weights
        self.scaler = StandardScaler()
        self.rf: RandomForestClassifier | None = None
        self.xgb = None
        self.autoencoder: MLPRegressor | None = None
        self._normal_reconstruction_errors: np.ndarray | None = None

    # ---- training -------------------------------------------------------
    def train(self, df: pd.DataFrame | None = None):
        if df is None:
            df = generate_synthetic_dataset()

        X = df[FEATURE_COLUMNS].values
        y = df["is_theft"].values
        X_scaled = self.scaler.fit_transform(X)

        self.rf = RandomForestClassifier(
            n_estimators=200, max_depth=8, random_state=42, class_weight="balanced"
        )
        self.rf.fit(X_scaled, y)

        self.xgb = self._build_xgb_or_gb()
        self.xgb.fit(X_scaled, y)

        # Autoencoder trained ONLY on normal (non-theft) profiles, so it
        # reconstructs "normal" well and produces high error on anything
        # unusual - including novel theft patterns not present in labels.
        X_normal = X_scaled[y == 0]
        self.autoencoder = MLPRegressor(
            hidden_layer_sizes=(6, 3, 6),
            activation="relu",
            max_iter=800,
            random_state=42,
        )
        self.autoencoder.fit(X_normal, X_normal)
        recon = self.autoencoder.predict(X_normal)
        self._normal_reconstruction_errors = np.mean((X_normal - recon) ** 2, axis=1)

        os.makedirs(MODEL_DIR, exist_ok=True)
        joblib.dump(self, os.path.join(MODEL_DIR, "ensemble.joblib"))

    def _build_xgb_or_gb(self):
        try:
            from xgboost import XGBClassifier  # optional dependency
            return XGBClassifier(
                n_estimators=200, max_depth=4, learning_rate=0.1,
                eval_metric="logloss", random_state=42,
            )
        except ImportError:
            # Fallback keeps the project runnable without the extra binary
            # dependency; behaviourally very similar (boosted trees).
            return GradientBoostingClassifier(
                n_estimators=200, max_depth=3, learning_rate=0.1, random_state=42
            )

    # ---- inference --------------------------------------------------------
    def score(self, features: dict) -> dict:
        """
        features: dict with keys == FEATURE_COLUMNS
        returns per-model scores (0-100), ensemble score, risk band, and
        a short explanation of the top contributing factors.
        """
        x = np.array([[features[c] for c in FEATURE_COLUMNS]])
        x_scaled = self.scaler.transform(x)

        rf_score = float(self.rf.predict_proba(x_scaled)[0][1]) * 100
        xgb_score = float(self.xgb.predict_proba(x_scaled)[0][1]) * 100

        recon = self.autoencoder.predict(x_scaled)
        err = float(np.mean((x_scaled - recon) ** 2))
        # Normalize reconstruction error against the normal-data error
        # distribution so it lands roughly on a comparable 0-100 scale.
        baseline = self._normal_reconstruction_errors
        pct_rank = float((baseline < err).mean()) * 100  # percentile vs normal
        ae_score = min(100.0, pct_rank)

        ensemble = (
            self.weights.rf * rf_score
            + self.weights.xgb * xgb_score
            + self.weights.autoencoder * ae_score
        )

        band = self._risk_band(ensemble)
        explanation = self._explain(features, rf_score, xgb_score, ae_score)

        return {
            "rf_score": round(rf_score, 1),
            "xgb_score": round(xgb_score, 1),
            "autoencoder_score": round(ae_score, 1),
            "ensemble_score": round(ensemble, 1),
            "risk_band": band,
            "explanation": explanation,
            "model_version": MODEL_VERSION,
        }

    @staticmethod
    def _risk_band(score: float) -> str:
        if score < 30:
            return "Normal"
        if score < 60:
            return "Suspicious"
        if score < 80:
            return "High Risk"
        return "Critical"

    @staticmethod
    def _explain(features: dict, rf_score, xgb_score, ae_score) -> list[str]:
        """
        Rule-based, human-readable explanation of the strongest signals.
        A drop-in upgrade path: replace with `shap.TreeExplainer(self.rf)`
        for per-feature SHAP contribution values.
        """
        reasons = []
        if features["pct_drop_recent_vs_baseline"] > 0.3:
            reasons.append(
                f"{features['pct_drop_recent_vs_baseline']*100:.0f}% sudden consumption drop vs baseline"
            )
        if features["night_current_ratio"] > 0.4:
            reasons.append("abnormally high night-time current draw")
        if features["voltage_current_mismatch"] > 0.2:
            reasons.append("irregular voltage/current relationship")
        if features["power_factor_avg"] < 0.8:
            reasons.append("degraded average power factor")
        if features["power_factor_std"] > 0.08:
            reasons.append("unstable/fluctuating power factor")
        if features["transformer_loss_share"] > 0.12:
            reasons.append("consumer's share of transformer-level unexplained loss is high")
        if ae_score > 70:
            reasons.append("consumption pattern deviates sharply from consumer's own history (autoencoder anomaly)")
        if not reasons:
            reasons.append("no strong individual risk factors - score driven by combined weak signals")
        return reasons


def load_or_train_ensemble() -> TheftDetectionEnsemble:
    path = os.path.join(MODEL_DIR, "ensemble.joblib")
    if os.path.exists(path):
        return joblib.load(path)
    ensemble = TheftDetectionEnsemble()
    ensemble.train()
    return ensemble
