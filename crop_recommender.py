# ==========================================
# FARMVISTA - CROP RECOMMENDATION ENGINE
# ==========================================

# STEP 1: Import libraries

import joblib
import numpy as np
import pandas as pd

from pathlib import Path


# STEP 2: Locate the saved model

PROJECT_FOLDER = Path(__file__).resolve().parent

MODEL_PATH = (
    PROJECT_FOLDER
    / "models"
    / "farmvista_model.joblib"
)

# Location of crop information
CROP_INFO_PATH = (
    PROJECT_FOLDER
    / "data"
    / "crop_information.csv"
)


# Load crop information
def load_crop_information():

    if not CROP_INFO_PATH.exists():
        raise FileNotFoundError(
            "Crop information dataset not found."
        )

    info_df = pd.read_csv(CROP_INFO_PATH)

    return info_df.set_index("crop").to_dict(
        orient="index"
    )


crop_information = load_crop_information()

# STEP 3: Define permitted input categories

VALID_OPTIONS = {

    "soil_type": [
        "Clay", "Sandy", "Loamy", "Black", "Red"
    ],

    "season": [
        "Kharif", "Rabi", "Zaid"
    ],

    "rainfall": [
        "Low", "Medium", "High"
    ],

    "water_availability": [
        "Low", "Medium", "High"
    ]

}


# STEP 4: Load the saved model

def load_model():

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "FarmVista model not found. "
            "Run train_model.py first."
        )

    loaded_model = joblib.load(MODEL_PATH)

    return loaded_model


# Load the model once when this module is imported
model = load_model()


# STEP 5: Create the recommendation function

def recommend_crops(
    soil_type,
    season,
    rainfall,
    water_availability,
    top_n=3
):

    # Prepare the farmer's input
    farm_conditions = {

        "soil_type": soil_type,

        "season": season,

        "rainfall": rainfall,

        "water_availability": water_availability

    }


    # Validate the input values
    for column, value in farm_conditions.items():

        if value not in VALID_OPTIONS[column]:

            raise ValueError(
                f"Invalid {column}: {value}"
            )


    # Check the number of requested recommendations
    if not isinstance(top_n, int) or top_n < 1:

        raise ValueError(
            "top_n must be a positive integer."
        )


    # Convert input into a Pandas DataFrame
    input_data = pd.DataFrame([farm_conditions])


    # Generate model scores for every crop
    scores = model.predict_proba(input_data)[0]


    # Retrieve crop names from the trained classifier
    crop_names = model.named_steps[
        "classifier"
    ].classes_


    # Identify the indices of the highest scores
    sorted_indices = np.argsort(scores)[::-1]

    top_indices = sorted_indices[:top_n]


    # Prepare the recommendation results
    recommendations = []

    for index in top_indices:

        crop_name = crop_names[index]

        model_score = scores[index] * 100

                # Retrieve additional information about the crop
        info = crop_information.get(crop_name, {})

        recommendations.append({

            "crop": crop_name,

            "score": round(float(model_score), 2),

            "category": info.get("category", "Not available"),

            "description": info.get("description", ""),

            "cultivation_notes": info.get(
                "cultivation_notes", ""
            ),

            "source_url": info.get("source_url", ""),

            "regional_note": info.get("regional_note", "")

        })


    return recommendations


# STEP 6: Test the recommendation engine

if __name__ == "__main__":

    results = recommend_crops(

        soil_type="Loamy",

        season="Kharif",

        rainfall="Medium",

        water_availability="High"

    )

    print("\n========== FARMVISTA RECOMMENDATIONS ==========")

    for position, result in enumerate(results, start=1):

       print(f"\n{position}. {result['crop']}")

       print("Category:", result["category"])
 
       print("Model score:", result["score"], "%")

       print("Description:", result["description"])

       print("Cultivation notes:", result["cultivation_notes"])

       print("Regional note:", result["regional_note"])
    
    print("\nRecommendation process completed!")