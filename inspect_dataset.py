# -----------------------------------------
# FARMVISTA - DATASET INSPECTION
# -----------------------------------------

# Step 1: Import libraries
import pandas as pd
from pathlib import Path


# Step 2: Locate the dataset
project_folder = Path(__file__).resolve().parent

dataset_path = (
    project_folder / "data" / "crop_training_data.csv"
)


# Step 3: Check whether the file exists
if not dataset_path.exists():
    raise FileNotFoundError(
        f"Dataset not found at: {dataset_path}"
    )


# Step 4: Load the CSV file
df = pd.read_csv(dataset_path)


# Step 5: Display basic information
print("\n========== FARMVISTA DATASET ==========")

print("\nFirst five records:")
print(df.head())

print("\nDataset dimensions:")
print(df.shape)

print("\nColumn information:")
df.info()


# Step 6: Check missing values
print("\nMissing values in each column:")
print(df.isnull().sum())


# Step 7: Check duplicate records
print("\nExact duplicate records:")
print(df.duplicated().sum())


# Step 8: Count records for each crop
print("\nCrop distribution:")
print(df["crop"].value_counts())


# Step 9: Check possible duplicate input combinations
feature_columns = [
    "soil_type",
    "season",
    "rainfall",
    "water_availability"
]

print("\nUnique input combinations:")
print(df[feature_columns].drop_duplicates().shape[0])

print("\nInput combinations associated with multiple crops:")

ambiguous = (
    df.groupby(feature_columns)["crop"]
    .agg(lambda crops: sorted(set(crops)))
)

ambiguous = ambiguous[ambiguous.apply(len) > 1]

if ambiguous.empty:
    print("None found.")
else:
    print(ambiguous)


# Step 10: Validate allowed categories
allowed_values = {
    "soil_type": ["Clay", "Sandy", "Loamy", "Black", "Red"],
    "season": ["Kharif", "Rabi", "Zaid"],
    "rainfall": ["Low", "Medium", "High"],
    "water_availability": ["Low", "Medium", "High"]
}

print("\nCategory validation:")

for column, allowed in allowed_values.items():

    invalid = set(df[column].dropna().unique()) - set(allowed)

    if invalid:
        print(f"{column}: Invalid values found: {invalid}")
    else:
        print(f"{column}: All values are valid.")

print("\n========== INSPECTION COMPLETE ==========")