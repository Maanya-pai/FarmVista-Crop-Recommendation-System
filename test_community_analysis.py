from community_analysis import (
    add_crop_allocation,
    analyze_community
)


# DEMONSTRATION DATA ONLY
# These are not real farmer observations.

demo_records = [

    ("F001", "Demo Village", "Kharif", 2.0, "Paddy", 1.0),

    ("F001", "Demo Village", "Kharif", 2.0, "Ragi", 1.0),

    ("F002", "Demo Village", "Kharif", 1.5, "Paddy", 1.5),

    ("F003", "Demo Village", "Kharif", 2.0, "Ragi", 2.0),

    ("F004", "Demo Village", "Kharif", 1.0, "Maize", 1.0),

]


for record in demo_records:

    try:

        message = add_crop_allocation(*record)

        print(message)

    except ValueError as error:

        print("Error:", error)


# Analyse the demonstration data
results = analyze_community("Kharif")

print("\nCOMMUNITY SUMMARY")

print(results["summary"])

print("\nCROP DISTRIBUTION")

print(results["crop_distribution"])