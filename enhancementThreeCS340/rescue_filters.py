"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Defines reusable MongoDB queries for rescue classifications
based on the requirements of the original CS 340 project.
"""

from copy import deepcopy


# Display names used by the dashboard and analytical charts.
RESCUE_LABELS = {
    "RESET": "All Animals",
    "WATER": "Water Rescue",
    "MOUNTAIN": "Mountain or Wilderness Rescue",
    "DISASTER": "Disaster or Individual Tracking"
}


# Rescue eligibility is determined by breed, sex, and age in weeks.
# These criteria are preserved from the original CS 340 dashboard.
RESCUE_FILTERS = {

    # An empty query retrieves all animal shelter records.
    "RESET": {},

    # Water rescue eligibility requirements.
    "WATER": {
        "breed": {
            "$in": [
                "Labrador Retriever Mix",
                "Chesapeake Bay Retriever",
                "Newfoundland"
            ]
        },
        "sex_upon_outcome": "Intact Female",
        "age_upon_outcome_in_weeks": {
            "$gte": 26,
            "$lte": 156
        }
    },

    # Mountain and wilderness rescue eligibility requirements.
    "MOUNTAIN": {
        "breed": {
            "$in": [
                "German Shepherd",
                "Alaskan Malamute",
                "Old English Sheepdog",
                "Siberian Husky",
                "Rottweiler"
            ]
        },
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": {
            "$gte": 26,
            "$lte": 156
        }
    },

    # Disaster rescue and individual tracking requirements.
    "DISASTER": {
        "breed": {
            "$in": [
                "Doberman Pinscher",
                "German Shepherd",
                "Golden Retriever",
                "Bloodhound",
                "Rottweiler"
            ]
        },
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": {
            "$gte": 20,
            "$lte": 300
        }
    }
}


def get_rescue_filter(rescue_type="RESET"):
    """Return the MongoDB query for a selected rescue classification."""

    # Reject unsupported classifications rather than silently
    # returning every record in the collection.
    if rescue_type not in RESCUE_FILTERS:
        raise ValueError("Invalid rescue classification.")

    # Return an independent copy to prevent other application
    # components from modifying the original filter definitions.
    return deepcopy(RESCUE_FILTERS[rescue_type])