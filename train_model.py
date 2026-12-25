# ==========================================
# FARMVISTA - RANDOM FOREST MODEL
# ==========================================

# STEP 1: Import required libraries

import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    classification_report
)


# STEP 2: Locate and load the dataset

project_folder = Path(__file__).resolve().parent

dataset_path = (
    project_folder / "data" / "crop_training_data.csv"
)

df = pd.read_csv(dataset_path)

print("Dataset loaded successfully!")
print("Dataset shape:", df.shape)


# STEP 3: Separate features and target

feature_columns = [
    "soil_type",
    "season",
    "rainfall",
    "water_availability"
]

X = df[feature_columns]
y = df["crop"]


# STEP 4: Split the dataset

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.25,
    random_state=42,
    stratify=y
)


# STEP 5: Create the preprocessing component

preprocessor = ColumnTransformer(

    transformers=[

        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            feature_columns
        )

    ]
)


# STEP 6: Create the Random Forest classifier

classifier = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)


# STEP 7: Combine preprocessing and classifier

model = Pipeline(

    steps=[

        ("preprocessor", preprocessor),

        ("classifier", classifier)

    ]

)


# STEP 8: Train the model

print("\nTraining FarmVista model...")

model.fit(X_train, y_train)

print("Model training completed!")


# STEP 9: Evaluate the model

y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

print("\n========== MODEL EVALUATION ==========")

print("Accuracy:", round(accuracy * 100, 2), "%")

print("\nClassification Report:")

print(
    classification_report(
        y_test,
        y_pred,
        zero_division=0
    )
)


# STEP 10: Save the trained model

model_folder = project_folder / "models"

model_folder.mkdir(parents=True, exist_ok=True)

model_path = model_folder / "farmvista_model.joblib"

joblib.dump(model, model_path)

print("\nModel saved successfully!")
print("Saved location:", model_path)


# STEP 11: Test a new farm condition

sample_farm = pd.DataFrame([{

    "soil_type": "Loamy",

    "season": "Kharif",

    "rainfall": "Medium",

    "water_availability": "High"

}])


# STEP 12: Get model scores for each crop

scores = model.predict_proba(sample_farm)[0]

crop_names = model.named_steps[
    "classifier"
].classes_


# STEP 13: Rank the top three crops

top_indices = np.argsort(scores)[::-1][:3]

print("\n========== FARMVISTA RECOMMENDATIONS ==========")

for index in top_indices:

    crop = crop_names[index]

    score = scores[index] * 100

    print(f"{crop}: {score:.2f}% relative model score")


print("\n===============================================")