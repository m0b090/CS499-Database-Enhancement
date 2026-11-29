"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Manages MongoDB indexes to improve query efficiency for
frequently filtered animal shelter records.
"""

# Import MongoDB's ascending index direction constant.
from pymongo import ASCENDING

from animal_shelter import AnimalShelter


# Define a consistent index name for creation, verification,
# and upcoming query performance comparisons.
RESCUE_INDEX_NAME = "rescue_classification_idx"


def create_indexes(collection):
    """Create indexes that support frequently executed queries."""

    # Put breed and sex first because rescue searches filter
    # by these fields before checking the age range.
    collection.create_index(
        [
            ("breed", ASCENDING),
            ("sex_upon_outcome", ASCENDING),
            ("age_upon_outcome_in_weeks", ASCENDING)
        ],
        name=RESCUE_INDEX_NAME
    )

    # Support queries that filter records by animal type.
    collection.create_index(
        [("animal_type", ASCENDING)],
        name="animal_type_idx"
    )


def display_indexes(collection):
    """Display the indexes currently available in the collection."""

    # Retrieve index metadata directly from MongoDB.
    for index in collection.list_indexes():

        fields = ", ".join(
            f"{field}: {direction}"
            for field, direction in index["key"].items()
        )

        print(f"{index['name']} -> {fields}")


def main():
    """Create and verify the database indexes."""

    shelter = None

    try:
        # Establish a connection through the enhanced CRUD module.
        shelter = AnimalShelter()

        print("--- Existing Indexes ---")
        display_indexes(shelter.collection)

        # Create indexes without modifying existing animal records.
        # MongoDB reuses existing indexes with identical definitions.
        create_indexes(shelter.collection)

        print("\n--- Updated Indexes ---")
        display_indexes(shelter.collection)

        # Verify that the required indexes exist.
        indexes = shelter.collection.index_information()

        assert RESCUE_INDEX_NAME in indexes, (
            "Rescue classification index was not created."
        )

        assert "animal_type_idx" in indexes, (
            "Animal type index was not created."
        )

        print("\nDatabase indexes created successfully!")

    except Exception as error:
        # Report index creation or verification failures.
        print(f"Index creation failed: {error}")
        raise SystemExit(1)

    finally:
        # Release database resources when operations are complete.
        if shelter is not None:
            shelter.close()


# Execute index management only when this file is run directly.
if __name__ == "__main__":
    main()