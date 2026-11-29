
"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Automated tests for MongoDB connectivity, CRUD operations,
input validation, aggregation pipelines, rescue classifications,
database indexing, and query performance.
"""

import pytest

# Import shared rescue criteria and performance utilities.
from rescue_filters import RESCUE_LABELS, get_rescue_filter
from database_indexes import RESCUE_INDEX_NAME
from query_performance import compare_query_performance


# ---------------------------------------------------------
# Database Connectivity Tests
# ---------------------------------------------------------

def test_database_connection(test_shelter):
    """Verify that MongoDB accepts database commands."""

    result = test_shelter.client.admin.command("ping")

    assert result["ok"] == 1


def test_original_dataset_count(original_shelter):
    """Verify that the original dataset remains intact."""

    assert original_shelter.count_records() == 10000


# ---------------------------------------------------------
# CRUD Operation Tests
# ---------------------------------------------------------

def test_create_record(test_shelter):
    """Verify that a valid animal record can be inserted."""

    record = {
        "animal_id": "TEST100",
        "name": "Buddy",
        "animal_type": "Dog"
    }

    assert test_shelter.create(record) is True
    assert test_shelter.count_records() == 1


def test_read_records(sample_records):
    """Verify that all records can be retrieved."""

    records = sample_records.read()

    assert len(records) == 5


def test_read_filtered_records(sample_records):
    """Verify that queries return only matching records."""

    records = sample_records.read({
        "animal_type": "Dog"
    })

    assert len(records) == 3

    assert all(
        record["animal_type"] == "Dog"
        for record in records
    )


def test_update_record(sample_records):
    """Verify that a single animal record can be updated."""

    modified = sample_records.update(
        {"animal_id": "TEST001"},
        {"name": "Updated Max"}
    )

    assert modified == 1

    record = sample_records.read({
        "animal_id": "TEST001"
    })[0]

    assert record["name"] == "Updated Max"

    # Confirm that updating a field preserves other record data.
    assert record["animal_type"] == "Dog"


def test_update_multiple_records(sample_records):
    """Verify that multiple records can be explicitly updated."""

    modified = sample_records.update(
        {"animal_type": "Dog"},
        {"test_status": "Reviewed"},
        many=True
    )

    assert modified == 3

    assert sample_records.count_records({
        "test_status": "Reviewed"
    }) == 3


def test_delete_record(sample_records):
    """Verify that a single record can be deleted."""

    deleted = sample_records.delete({
        "animal_id": "TEST001"
    })

    assert deleted == 1
    assert sample_records.count_records() == 4

    assert sample_records.read({
        "animal_id": "TEST001"
    }) == []


def test_delete_multiple_records(sample_records):
    """Verify that multiple matching records can be deleted."""

    deleted = sample_records.delete(
        {"animal_type": "Dog"},
        many=True
    )

    assert deleted == 3
    assert sample_records.count_records() == 2


def test_count_filtered_records(sample_records):
    """Verify that database-side record counts are accurate."""

    assert sample_records.count_records({
        "animal_type": "Dog"
    }) == 3

    assert sample_records.count_records({
        "animal_type": "Cat"
    }) == 2


# ---------------------------------------------------------
# Input Validation and Database Safety Tests
# ---------------------------------------------------------

# Test multiple invalid inputs using the same test function.
@pytest.mark.parametrize("invalid_data", [
    None,
    {},
    [],
    "invalid"
])
def test_invalid_create(test_shelter, invalid_data):
    """Verify that invalid insertion data is rejected."""

    with pytest.raises(ValueError):
        test_shelter.create(invalid_data)


@pytest.mark.parametrize("invalid_query", [
    [],
    "invalid",
    123
])
def test_invalid_read(test_shelter, invalid_query):
    """Verify that read queries must be dictionaries."""

    with pytest.raises(ValueError):
        test_shelter.read(invalid_query)


def test_empty_update_filter(sample_records):
    """Prevent unintended updates to the entire collection."""

    with pytest.raises(ValueError):
        sample_records.update(
            {},
            {"name": "Invalid Update"},
            many=True
        )

    assert sample_records.count_records() == 5

    assert sample_records.count_records({
        "name": "Invalid Update"
    }) == 0


def test_invalid_update_values(sample_records):
    """Verify that updates require valid field values."""

    with pytest.raises(ValueError):
        sample_records.update(
            {"animal_id": "TEST001"},
            {}
        )


def test_empty_delete_filter(sample_records):
    """Prevent accidental deletion of the entire collection."""

    with pytest.raises(ValueError):
        sample_records.delete({}, many=True)

    # Confirm that the rejected operation did not remove records.
    assert sample_records.count_records() == 5


def test_invalid_aggregation_limit(sample_records):
    """Verify that breed aggregation requires a positive limit."""

    with pytest.raises(ValueError):
        sample_records.aggregate_breeds(limit=0)


def test_invalid_count_query(test_shelter):
    """Verify that record counts reject invalid query types."""

    with pytest.raises(ValueError):
        test_shelter.count_records("invalid")


# ---------------------------------------------------------
# MongoDB Aggregation Pipeline Tests
# ---------------------------------------------------------

def test_breed_aggregation(sample_records):
    """Verify breed frequencies and population percentages."""

    results = sample_records.aggregate_breeds()

    # Convert aggregation results into a dictionary for
    # straightforward comparisons against expected values.
    breeds = {
        result["breed"]: result
        for result in results
    }

    assert len(breeds) == 3

    assert breeds["Labrador Retriever Mix"]["count"] == 2
    assert breeds["Labrador Retriever Mix"]["percentage"] == 40.0

    assert breeds["Domestic Shorthair Mix"]["count"] == 2
    assert breeds["Domestic Shorthair Mix"]["percentage"] == 40.0

    assert breeds["German Shepherd Mix"]["count"] == 1
    assert breeds["German Shepherd Mix"]["percentage"] == 20.0


def test_filtered_breed_aggregation(sample_records):
    """Verify that aggregation respects the selected population."""

    results = sample_records.aggregate_breeds({
        "animal_type": "Dog"
    })

    breeds = {
        result["breed"]: result
        for result in results
    }

    assert len(breeds) == 2

    assert breeds["Labrador Retriever Mix"]["count"] == 2

    assert breeds["Labrador Retriever Mix"]["percentage"] == (
        pytest.approx(66.67)
    )


def test_breed_aggregation_limit(sample_records):
    """Verify that the requested result limit is respected."""

    results = sample_records.aggregate_breeds(limit=1)

    assert len(results) == 1

    # Percentages have to represent the entire population,
    # not just the breeds included in the limited results.
    assert results[0]["percentage"] == 40.0


def test_age_aggregation(sample_records):
    """Verify that animals are assigned to the correct age groups."""

    results = sample_records.aggregate_ages()

    groups = {
        result["age_group"]: result["count"]
        for result in results
    }

    expected = {
        "Under 6 months": 1,
        "6 months to 1 year": 1,
        "1 to 3 years": 1,
        "3 to 7 years": 1,
        "7 years and older": 1
    }

    assert groups == expected


def test_age_group_boundaries(test_shelter):
    """Verify that boundary ages enter the correct age groups."""

    # Each boundary is inclusive for the beginning of its group.
    ages = [0, 26, 52, 156, 364]

    test_shelter.collection.insert_many([
        {"age_upon_outcome_in_weeks": age}
        for age in ages
    ])

    results = test_shelter.aggregate_ages()

    assert len(results) == 5
    assert all(result["count"] == 1 for result in results)


def test_invalid_age_handling(sample_records):
    """Verify that invalid ages are excluded from analysis."""

    sample_records.collection.insert_many([
        {"age_upon_outcome_in_weeks": -10},
        {"age_upon_outcome_in_weeks": "Unknown"},
        {"age_upon_outcome_in_weeks": None},
        {"name": "Missing Age"}
    ])

    results = sample_records.aggregate_ages()

    # Only the five original records contain valid ages.
    assert sum(
        result["count"] for result in results
    ) == 5


def test_empty_aggregation_results(test_shelter):
    """Verify that empty collections are handled correctly."""

    assert test_shelter.aggregate_breeds() == []
    assert test_shelter.aggregate_ages() == []

    results = test_shelter.aggregate_rescue_classifications()

    assert len(results) == len(RESCUE_LABELS) - 1

    assert all(
        result["count"] == 0
        and result["percentage"] == 0
        for result in results
    )


# ---------------------------------------------------------
# Rescue Classification Tests
# ---------------------------------------------------------

def test_rescue_classification_counts(original_shelter):
    """Verify rescue eligibility against the original dataset."""

    results = original_shelter.aggregate_rescue_classifications()

    counts = {
        result["classification"]: result["count"]
        for result in results
    }

    # Expected rescue counts based on the original dataset.
    expected = {
        "Water Rescue": 17,
        "Mountain or Wilderness Rescue": 5,
        "Disaster or Individual Tracking": 4
    }

    assert counts == expected


def test_rescue_filter_consistency(original_shelter):
    """Verify that rescue filters and aggregation results agree."""

    results = original_shelter.aggregate_rescue_classifications()

    counts = {
        result["classification"]: result["count"]
        for result in results
    }

    for rescue_type, label in RESCUE_LABELS.items():

        if rescue_type == "RESET":
            continue

        query = get_rescue_filter(rescue_type)

        assert original_shelter.count_records(query) == counts[label]


def test_rescue_classification_percentages(original_shelter):
    """Verify rescue eligibility percentages."""

    total = original_shelter.count_records()

    results = original_shelter.aggregate_rescue_classifications()

    for result in results:

        expected = round(
            result["count"] / total * 100,
            2
        )

        assert result["percentage"] == pytest.approx(expected)


# ---------------------------------------------------------
# Database Index and Performance Tests
# ---------------------------------------------------------

def test_required_indexes(original_shelter):
    """Verify that the required database indexes exist."""

    indexes = original_shelter.collection.index_information()

    assert RESCUE_INDEX_NAME in indexes
    assert "animal_type_idx" in indexes


def test_compound_index_fields(original_shelter):
    """Verify the field order of the compound rescue index."""

    indexes = original_shelter.collection.index_information()

    expected_fields = [
        ("breed", 1),
        ("sex_upon_outcome", 1),
        ("age_upon_outcome_in_weeks", 1)
    ]

    assert indexes[RESCUE_INDEX_NAME]["key"] == expected_fields


# Execute the performance test independently for each
# rescue classification.
@pytest.mark.parametrize(
    "rescue_type",
    [
        rescue_type
        for rescue_type in RESCUE_LABELS
        if rescue_type != "RESET"
    ]
)
def test_indexed_query_performance(original_shelter, rescue_type):
    """Verify that indexing reduces documents examined."""

    result = compare_query_performance(
        original_shelter.collection,
        rescue_type
    )

    scan = result["collection_scan"]
    indexed = result["indexed_query"]

    # Both execution methods must return identical record counts.
    assert scan["records_returned"] == indexed["records_returned"]

    # The indexed query should examine fewer documents.
    assert indexed["documents_examined"] < scan["documents_examined"]

    # Verify that the efficiency improvement stays above 99%
    # when using the original dataset.
    assert result["document_reduction_percentage"] > 99