"""
=============================================================
  train_model.py
  Student Performance Prediction System
  ---------------------------------------------------------
  Complete ML pipeline:
    1. Load dataset
    2. Handle missing values
    3. Encode categorical features (LabelEncoder)
    4. Scale numerical features (StandardScaler)
    5. Train Random Forest  (primary)
    6. Train Logistic Regression (comparison)
    7. Evaluate both (Accuracy, F1, Classification Report)
    8. Save models + preprocessing artifacts (pickle)
    9. Save feature importance (JSON)
=============================================================
"""

import os
import json
import pickle
import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
)

# ── paths ────────────────────────────────────────────────────
DATA_PATH = os.path.join("data", "students.csv")
MODEL_DIR = "model"

# ── feature definitions ─────────────────────────────────────
NUMERIC_FEATURES = [
    "age",
    "attendance",
    "study_hours",
    "previous_marks",
    "assignment_score",
    "internal_test_score",
    "absence_count",
]
CATEGORICAL_FEATURES = [
    "gender",
    "participation_level",
    "parent_education",
]
TARGET = "performance"

# Columns that are not features
DROP_COLUMNS = ["student_id", "name"]


def load_and_clean(path: str) -> pd.DataFrame:
    """Load CSV and handle missing values."""
    print("\n[LOAD] Loading dataset ...")
    df = pd.read_csv(path)
    print(f"   Rows: {len(df)}, Columns: {len(df.columns)}")

    # Report missing values
    missing = df.isnull().sum()
    missing_cols = missing[missing > 0]
    if len(missing_cols):
        print(f"\n[WARN] Missing values detected:")
        for col, count in missing_cols.items():
            print(f"     {col}: {count}")
        # Fill numeric missing with median
        for col in NUMERIC_FEATURES:
            if df[col].isnull().any():
                median_val = df[col].median()
                df[col] = df[col].fillna(median_val)
                print(f"     -> filled '{col}' with median = {median_val:.2f}")
        # Fill categorical missing with mode
        for col in CATEGORICAL_FEATURES:
            if df[col].isnull().any():
                mode_val = df[col].mode()[0]
                df[col] = df[col].fillna(mode_val)
                print(f"     -> filled '{col}' with mode = {mode_val}")
    else:
        print("   [OK] No missing values")

    return df


def encode_and_scale(df: pd.DataFrame):
    """
    Encode categorical features with LabelEncoder,
    scale numerical features with StandardScaler.
    Returns X, y, encoders dict, scaler, feature_names.
    """
    print("\n[ENC] Encoding categorical features ...")

    # Drop non‑feature columns
    df = df.drop(columns=[c for c in DROP_COLUMNS if c in df.columns])

    # ── encode categoricals ──────────────────────────────────
    label_encoders = {}
    for col in CATEGORICAL_FEATURES:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col].astype(str))
        label_encoders[col] = le
        print(f"   {col}: {list(le.classes_)}")

    # ── separate X and y ─────────────────────────────────────
    X = df.drop(columns=[TARGET])
    y_raw = df[TARGET]

    # Encode target
    target_le = LabelEncoder()
    y = target_le.fit_transform(y_raw)
    label_encoders["__target__"] = target_le
    print(f"   {TARGET}: {list(target_le.classes_)}")

    # ── scale numerical features ─────────────────────────────
    print("\n[SCALE] Scaling numerical features ...")
    scaler = StandardScaler()
    X[NUMERIC_FEATURES] = scaler.fit_transform(X[NUMERIC_FEATURES])

    feature_names = list(X.columns)
    print(f"   Features ({len(feature_names)}): {feature_names}")

    return X, y, label_encoders, scaler, feature_names


def train_and_evaluate(X_train, X_test, y_train, y_test, target_le):
    """
    Train Random Forest and Logistic Regression.
    Return both models and their metrics.
    """
    results = {}

    # ── Random Forest ────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  [RF] RANDOM FOREST")
    print("=" * 60)
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    rf_acc = accuracy_score(y_test, rf_pred)
    rf_f1 = f1_score(y_test, rf_pred, average="weighted")

    print(f"\n   Accuracy : {rf_acc:.4f}  ({rf_acc * 100:.2f}%)")
    print(f"   F1 Score : {rf_f1:.4f}")
    print(f"\n   Classification Report:")
    print(
        classification_report(
            y_test, rf_pred,
            target_names=target_le.classes_,
            digits=4,
        )
    )
    results["random_forest"] = {
        "model": rf,
        "accuracy": rf_acc,
        "f1_score": rf_f1,
    }

    # ── Logistic Regression ──────────────────────────────────
    print("=" * 60)
    print("  [LR] LOGISTIC REGRESSION")
    print("=" * 60)
    lr = LogisticRegression(
        max_iter=1000,
        multi_class="multinomial",
        solver="lbfgs",
        random_state=42,
    )
    lr.fit(X_train, y_train)
    lr_pred = lr.predict(X_test)
    lr_acc = accuracy_score(y_test, lr_pred)
    lr_f1 = f1_score(y_test, lr_pred, average="weighted")

    print(f"\n   Accuracy : {lr_acc:.4f}  ({lr_acc * 100:.2f}%)")
    print(f"   F1 Score : {lr_f1:.4f}")
    print(f"\n   Classification Report:")
    print(
        classification_report(
            y_test, lr_pred,
            target_names=target_le.classes_,
            digits=4,
        )
    )
    results["logistic_regression"] = {
        "model": lr,
        "accuracy": lr_acc,
        "f1_score": lr_f1,
    }

    return results


def save_artifacts(results, label_encoders, scaler, feature_names):
    """Save trained models, preprocessors, and feature importance."""
    os.makedirs(MODEL_DIR, exist_ok=True)

    print("\n" + "=" * 60)
    print("  [SAVE] SAVING ARTIFACTS")
    print("=" * 60)

    # ── save Random Forest model ─────────────────────────────
    rf_path = os.path.join(MODEL_DIR, "rf_model.pkl")
    with open(rf_path, "wb") as f:
        pickle.dump(results["random_forest"]["model"], f)
    print(f"   [OK] Random Forest  -> {rf_path}")

    # ── save Logistic Regression model ───────────────────────
    lr_path = os.path.join(MODEL_DIR, "lr_model.pkl")
    with open(lr_path, "wb") as f:
        pickle.dump(results["logistic_regression"]["model"], f)
    print(f"   [OK] Logistic Reg.  -> {lr_path}")

    # ── save scaler ──────────────────────────────────────────
    scaler_path = os.path.join(MODEL_DIR, "scaler.pkl")
    with open(scaler_path, "wb") as f:
        pickle.dump(scaler, f)
    print(f"   [OK] Scaler         -> {scaler_path}")

    # ── save label encoders ──────────────────────────────────
    le_path = os.path.join(MODEL_DIR, "label_encoders.pkl")
    with open(le_path, "wb") as f:
        pickle.dump(label_encoders, f)
    print(f"   [OK] Label Encoders -> {le_path}")

    # ── save feature importance (from Random Forest) ─────────
    rf_model = results["random_forest"]["model"]
    importances = rf_model.feature_importances_
    fi = dict(zip(feature_names, [round(float(v), 4) for v in importances]))
    # Sort by importance descending
    fi_sorted = dict(sorted(fi.items(), key=lambda x: x[1], reverse=True))

    fi_path = os.path.join(MODEL_DIR, "feature_importance.json")
    with open(fi_path, "w") as f:
        json.dump(fi_sorted, f, indent=2)
    print(f"   [OK] Feature Imp.   -> {fi_path}")

    # ── save model metrics for the dashboard ─────────────────
    metrics = {
        "random_forest": {
            "accuracy": round(results["random_forest"]["accuracy"], 4),
            "f1_score": round(results["random_forest"]["f1_score"], 4),
        },
        "logistic_regression": {
            "accuracy": round(results["logistic_regression"]["accuracy"], 4),
            "f1_score": round(results["logistic_regression"]["f1_score"], 4),
        },
        "feature_names": feature_names,
    }
    metrics_path = os.path.join(MODEL_DIR, "metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"   [OK] Metrics        -> {metrics_path}")

    # ── print feature importance ranking ─────────────────────
    print(f"\n[RANK] Feature Importance (Random Forest):")
    for rank, (feat, imp) in enumerate(fi_sorted.items(), 1):
        bar = "#" * int(imp * 50)
        print(f"   {rank:2d}. {feat:<25s} {imp:.4f}  {bar}")


def main():
    print("=" * 60)
    print("  Student Performance - Model Training Pipeline")
    print("=" * 60)

    # ── step 1: load & clean ─────────────────────────────────
    df = load_and_clean(DATA_PATH)

    # ── step 2: encode & scale ───────────────────────────────
    X, y, label_encoders, scaler, feature_names = encode_and_scale(df)

    # ── step 3: train/test split ─────────────────────────────
    print("\n[SPLIT] Train / Test split (80/20) ...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y,
    )
    print(f"   Train: {len(X_train)}  |  Test: {len(X_test)}")

    # ── step 4: train & evaluate ─────────────────────────────
    target_le = label_encoders["__target__"]
    results = train_and_evaluate(X_train, X_test, y_train, y_test, target_le)

    # ── step 5: save everything ──────────────────────────────
    save_artifacts(results, label_encoders, scaler, feature_names)

    # ── done ─────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  [DONE] Training complete! All artifacts saved to model/")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
