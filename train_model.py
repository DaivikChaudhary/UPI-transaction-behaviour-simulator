import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)
import joblib


# ======================================================
# Load Dataset
# ======================================================

print("🚀 Loading dataset...")

df = pd.read_csv("synthetic_upi_transactions.csv")

print("✅ Dataset Loaded")


# ======================================================
# Create Better Fraud Logic
# ======================================================

print("\n🚀 Creating fraud patterns...")

df["fraud_flag"] = (
    (
        (df["amount"] > 50000)
        &
        (df["hour"].between(0, 4))
    )
    |
    (
        (df["amount"] > 70000)
    )
).astype(int)

print("✅ Fraud logic created")


# ======================================================
# Fraud Distribution
# ======================================================

print("\n📊 Fraud Distribution:\n")

print(df["fraud_flag"].value_counts())


# ======================================================
# Feature Selection
# ======================================================

X = df[[
    "amount",
    "hour",
    "is_weekend",
    "success_flag"
]]

y = df["fraud_flag"]


# ======================================================
# Train Test Split
# ======================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# ======================================================
# Model
# ======================================================

print("\n🚀 Training model...")

model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    class_weight="balanced"
)

model.fit(X_train, y_train)

print("✅ Model trained")


# ======================================================
# Prediction
# ======================================================

predictions = model.predict(X_test)


# ======================================================
# Evaluation
# ======================================================

accuracy = accuracy_score(
    y_test,
    predictions
)

print(f"\n✅ Model Accuracy: {accuracy:.4f}")


print("\n📊 Classification Report:\n")

print(
    classification_report(
        y_test,
        predictions
    )
)


print("\n📊 Confusion Matrix:\n")

print(
    confusion_matrix(
        y_test,
        predictions
    )
)


# ======================================================
# Save Model
# ======================================================

joblib.dump(
    model,
    "fraud_model.pkl"
)

print("Model Saved")
