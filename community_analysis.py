# ==========================================
# FARMVISTA - COMMUNITY CROP ANALYSIS
# ==========================================

# STEP 1: Import libraries

import pandas as pd
import numpy as np

from pathlib import Path


# STEP 2: Define file locations

PROJECT_FOLDER = Path(__file__).resolve().parent

DATA_FOLDER = PROJECT_FOLDER / "data"

COMMUNITY_FILE = DATA_FOLDER / "community_crop_data.csv"


# STEP 3: Define our dataset structure

COLUMNS = [
    "farmer_code",
    "village",
    "season",
    "total_land_acres",
    "crop",
    "area_acres"
]


# STEP 4: Define accepted values

VALID_SEASONS = ["Kharif", "Rabi", "Zaid"]

VALID_CROPS = [
    "Paddy",
    "Ragi",
    "Maize",
    "Groundnut",
    "Jowar",
    "Chickpea",
    "Cotton"
]


# STEP 5: Create the CSV if it does not exist

def initialize_community_data():

    DATA_FOLDER.mkdir(parents=True, exist_ok=True)

    if not COMMUNITY_FILE.exists():

        empty_data = pd.DataFrame(columns=COLUMNS)

        empty_data.to_csv(
            COMMUNITY_FILE,
            index=False
        )


# STEP 6: Load community records

def load_community_data():

    initialize_community_data()

    return pd.read_csv(COMMUNITY_FILE)


# STEP 7: Add a farmer's crop allocation

def add_crop_allocation(
    farmer_code,
    village,
    season,
    total_land_acres,
    crop,
    area_acres
):

    # Validate text fields
    farmer_code = str(farmer_code).strip().upper()
    village = str(village).strip()

    if not farmer_code or not village:

        raise ValueError(
            "Farmer code and village are required."
        )

    if season not in VALID_SEASONS:

        raise ValueError("Invalid growing season.")

    if crop not in VALID_CROPS:

        raise ValueError("Invalid crop selection.")

    # Validate numerical fields
    try:

        total_land = float(total_land_acres)

        allocated_area = float(area_acres)

    except (ValueError, TypeError):

        raise ValueError(
            "Land area must be a valid number."
        )

    if (
        not np.isfinite(total_land)
        or not np.isfinite(allocated_area)
    ):

        raise ValueError(
            "Land area must be a finite number."
        )

    if total_land <= 0 or allocated_area <= 0:

        raise ValueError(
            "Land areas must be greater than zero."
        )

    if allocated_area > total_land:

        raise ValueError(
            "Allocated area cannot exceed total land."
        )


    # Load existing records
    df = load_community_data()


    # Find records for this farmer and season
    existing = df[
        (df["farmer_code"] == farmer_code)
        & (df["season"] == season)
    ]


    # Check consistency of repeated farmer information
    if not existing.empty:

        existing_land = pd.to_numeric(
            existing["total_land_acres"]
        ).iloc[0]

        if not np.isclose(existing_land, total_land):

            raise ValueError(
                "Total land must remain consistent "
                "for this farmer and season."
            )

        if (
            existing["village"].astype(str).str.lower()
            != village.lower()
        ).any():

            raise ValueError(
                "Village must remain consistent "
                "for this farmer and season."
            )


    # Prevent exceeding the farmer's total land
    already_allocated = pd.to_numeric(
        existing["area_acres"]
    ).sum()

    if already_allocated + allocated_area > total_land + 1e-9:

        raise ValueError(
            "Total crop allocation exceeds "
            "the farmer's available land."
        )


    # Avoid entering the same crop twice for one farmer
    if crop in existing["crop"].tolist():

        raise ValueError(
            "This crop is already recorded for this farmer "
            "and season. Enter its combined allocated area."
        )


    # Create a new record
    new_record = pd.DataFrame([{

        "farmer_code": farmer_code,

        "village": village,

        "season": season,

        "total_land_acres": total_land,

        "crop": crop,

        "area_acres": allocated_area

    }])


    # Add and save the record
    updated_data = pd.concat(
        [df, new_record],
        ignore_index=True
    )

    updated_data.to_csv(
        COMMUNITY_FILE,
        index=False
    )

    return f"Record successfully saved for {farmer_code}."


# STEP 8: Analyse crop distribution

def analyze_community(selected_season=None, discussion_threshold=40):

    df = load_community_data()

    if df.empty:

        return {
            "message": "No community records available.",
            "summary": {},
            "crop_distribution": pd.DataFrame()
        }


    # Filter by season if requested
    if selected_season and selected_season != "All seasons":

        df = df[df["season"] == selected_season]


    if df.empty:

        return {
            "message": "No records found for this season.",
            "summary": {},
            "crop_distribution": pd.DataFrame()
        }


    # Convert area fields into numeric values
    df["area_acres"] = pd.to_numeric(
        df["area_acres"]
    )

    df["total_land_acres"] = pd.to_numeric(
        df["total_land_acres"]
    )


    # Count unique participating farmers
    total_farmers = df["farmer_code"].nunique()


    # Calculate total allocated area
    total_allocated_area = df["area_acres"].sum()


    # Calculate reported total land without double-counting
    farmer_land = df.drop_duplicates(
        subset=["farmer_code", "season"]
    )

    total_reported_land = farmer_land[
        "total_land_acres"
    ].sum()


    # Group records by crop
    distribution = (
        df.groupby("crop")
        .agg(
            farmers=("farmer_code", "nunique"),
            allocated_area_acres=("area_acres", "sum")
        )
        .reset_index()
    )


    # Calculate percentage of allocated area per crop
    distribution["land_share_percent"] = (
        distribution["allocated_area_acres"]
        / total_allocated_area
        * 100
    )


    # Calculate percentage of participating farmers growing each crop
    distribution["farmer_share_percent"] = (
        distribution["farmers"]
        / total_farmers
        * 100
    )


    # Sort crops by allocated land
    distribution = distribution.sort_values(
        by="allocated_area_acres",
        ascending=False
    )
    
    # Find the crop with the largest land allocation

    top_crop_row = distribution.iloc[0]

    top_crop = str(top_crop_row["crop"])

    top_crop_share = float(
    top_crop_row["land_share_percent"]
)


    # Validate the discussion threshold

    discussion_threshold = float(discussion_threshold)

    if not 0 < discussion_threshold <= 100:

        raise ValueError(
        "Discussion threshold must be between 0 and 100."
    )


    # Generate a concentration observation

    if top_crop_share >= discussion_threshold:

        concentration_note = (
        f"Discussion flag: {top_crop} accounts for "
        f"{top_crop_share:.2f}% of reported crop allocation. "
        f"This exceeds the team-selected discussion threshold "
        f"of {discussion_threshold:.2f}%. "
        "Consider discussing crop diversification with "
        "participating farmers."
    )

    else:

        concentration_note = (
        f"No crop exceeds the selected discussion threshold "
        f"of {discussion_threshold:.2f}% in this dataset."
    )


    # Important interpretation disclaimer

    concentration_note += (
    " This is a crop concentration observation, "
    "not evidence of market oversupply, falling prices "
    "or reduced farmer income."
)


    # Prepare summary
    summary = {
    "top_crop": top_crop,

    "top_crop_land_share": top_crop_share,

    "discussion_threshold": discussion_threshold,

    "total_farmers": int(total_farmers),

    "total_reported_land": float(
        round(float(total_reported_land), 2)
    ),

    "total_allocated_area": float(
        round(float(total_allocated_area), 2)
    )

}


    return {

        "message": "Community analysis completed.",

        "summary": summary,

        "crop_distribution": distribution.round(2),
        
        "concentration_note": concentration_note

    }


# STEP 9: Run a basic test when executed directly

if __name__ == "__main__":

    print("\nFARMVISTA COMMUNITY DATA")

    records = load_community_data()

    print(records)

    print("\nCOMMUNITY ANALYSIS")

    results = analyze_community()

    print(results["message"])

    print("\nSummary:")

    print(results["summary"])

    print("\nCrop distribution:")

    print(results["crop_distribution"])