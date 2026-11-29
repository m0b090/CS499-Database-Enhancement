"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Tests the MongoDB aggregation pipelines for breed analysis,
age distribution, and rescue classification eligibility.

All operations performed by this script are read-only.
"""

from animal_shelter import AnimalShelter

# Import the shared rescue filters to verify aggregation results
# against standard MongoDB queries.
from rescue_filters import get_rescue_filter


def main():
    """Execute and validate the MongoDB aggregation pipelines."""

    shelter = None

    try:
        # Establish a database connection and retrieve the total
        # population for comparison with aggregation results.
        shelter = AnimalShelter()
        total = shelter.count_records()

        print(f"Total animal records: {total:,}")

        # -----------------------------------------------------
        # Test 1: Breed Analysis
        # -----------------------------------------------------

        print("\n--- Top 10 Breeds ---")

        breeds = shelter.aggregate_breeds()

        # Display the breed counts and percentages calculated
        # directly within MongoDB.
        for breed in breeds:
            print(
                f"{breed['breed']}: "
                f"{breed['count']:,} "
                f"({breed['percentage']:.2f}%)"
            )

        # Verify that percentages are based on the entire
        # population rather than only the top ten breeds.
        assert len(breeds) == 10, "Incorrect number of breeds."

        for breed in breeds:
            expected = round(
                (breed["count"] / total) * 100, 2
            )

            assert abs(
                breed["percentage"] - expected
            ) < 0.011, "Incorrect breed percentage."

        print("Breed analysis test passed.")

        # -----------------------------------------------------
        # Test 2: Age Distribution
        # -----------------------------------------------------

        print("\n--- Age Distribution ---")

        ages = shelter.aggregate_ages()

        # Display the number of records in each age group.
        for age in ages:
            print(
                f"{age['age_group']}: "
                f"{age['count']:,}"
            )

        # Calculate how many records were included or excluded
        # based on the validity of their recorded ages.
        age_total = sum(age["count"] for age in ages)

        print(f"Records with valid ages: {age_total:,}")
        print(f"Excluded age records: {total - age_total:,}")

        # Compare the total wich a regular MongoDB query using the same age requirements.
        valid_age_count = shelter.count_records({
            "age_upon_outcome_in_weeks": {
                "$type": "number",
                "$gte": 0
            }
        })

        assert age_total == valid_age_count, (
            "Age aggregation count does not match database count."
        )

        print("Age distribution test passed.")

        # -----------------------------------------------------
        # Test 3: Rescue Classification Analysis
        # -----------------------------------------------------

        print("\n--- Rescue Classification Analysis ---")

        classifications = (
            shelter.aggregate_rescue_classifications()
        )

        # Display the eligibility count and percentage for
        # each rescue classification.
        for classification in classifications:
            print(
                f"{classification['classification']}: "
                f"{classification['count']:,} "
                f"({classification['percentage']:.2f}%)"
            )

        # Compare the results with regular queries using the
        # original rescue criteria
        rescue_types = ["WATER", "MOUNTAIN", "DISASTER"]

        assert len(classifications) == len(rescue_types), (
            "Missing rescue classification results."
        )

        for rescue_type, result in zip(
            rescue_types, classifications
        ):
            expected = shelter.count_records(
                get_rescue_filter(rescue_type)
            )

            assert result["count"] == expected, (
                f"Incorrect count for {rescue_type}."
            )

            expected_percentage = round(
                (expected / total) * 100, 2
            )

            assert result["percentage"] == expected_percentage, (
                f"Incorrect percentage for {rescue_type}."
            )

        print("Rescue classification test passed.")

        # -----------------------------------------------------
        # Test 4: Filtered Breed Analysis
        # -----------------------------------------------------

        print("\n--- Filtered Breed Analysis: Water Rescue ---")

        # Verify that only animals matching the selected rescue type
        # are included in the analysis
        water_query = get_rescue_filter("WATER")
        water_breeds = shelter.aggregate_breeds(water_query)

        for breed in water_breeds:
            print(
                f"{breed['breed']}: "
                f"{breed['count']:,} "
                f"({breed['percentage']:.2f}%)"
            )

        # Water rescue has fewer than ten eligible breeds,
        # so the combined counts should equal the filtered total.
        assert sum(
            breed["count"] for breed in water_breeds
        ) == shelter.count_records(water_query), (
            "Filtered breed counts do not match database count."
        )

        print("Filtered breed analysis test passed.")

        # -----------------------------------------------------
        # Test 5: Empty Query Results
        # -----------------------------------------------------

        print("\n--- Empty Result Handling ---")

        # Use a filter that returns no records to make sure
        # the calculations do not attempt do divide by zero.
        empty_query = {"_id": {"$exists": False}}

        assert shelter.aggregate_breeds(empty_query) == []
        assert shelter.aggregate_ages(empty_query) == []

        empty_classifications = (
            shelter.aggregate_rescue_classifications(empty_query)
        )

        assert len(empty_classifications) == len(rescue_types)

        for classification in empty_classifications:
            assert classification["count"] == 0
            assert classification["percentage"] == 0

        print("Empty result handling test passed.")

        print("\nAll aggregation tests passed!")

    except Exception as error:
        # Report failed assertions or database errors.
        print(f"Aggregation test failed: {error}")
        raise SystemExit(1)

    finally:
        # Release database resources regardless of test results.
        if shelter is not None:
            shelter.close()


# Execute the tests only when this script is run directly.
if __name__ == "__main__":
    main()