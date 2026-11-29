"""
Grazioso Salvare Animal Rescue
Database Connection and Filter Test

Verifies MongoDB connectivity, record counting, and rescue
classification queries without modifying the dataset.
"""

from animal_shelter import AnimalShelter
from rescue_filters import RESCUE_LABELS, get_rescue_filter


def main():
    """Test database connectivity and rescue classification filters."""

    shelter = None

    try:
        # Connect using the enhanced database module.
        shelter = AnimalShelter()

        print("Successfully connected to MongoDB!")

        # Verify the imported dataset and basic filtered queries.
        total = shelter.count_records()
        dogs = shelter.count_records({"animal_type": "Dog"})
        cats = shelter.count_records({"animal_type": "Cat"})

        print(f"Total animal records: {total:,}")
        print(f"Total dogs: {dogs:,}")
        print(f"Total cats: {cats:,}")

        print("\n--- Rescue Classification Results ---")

        # Execute each reusable rescue filter and count matching
        # records directly within MongoDB.
        for rescue_type, label in RESCUE_LABELS.items():

            if rescue_type == "RESET":
                continue

            query = get_rescue_filter(rescue_type)
            count = shelter.count_records(query)

            print(f"{label}: {count:,}")

    except Exception as error:
        # Report database or query failures during testing.
        print(f"Database test failed: {error}")
        raise SystemExit(1)

    finally:
        # Release database resources after testing.
        if shelter is not None:
            shelter.close()


# Execute the test only when this script is run directly.
if __name__ == "__main__":
    main()