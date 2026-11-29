"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Provides reusable Pytest fixtures for database testing.
Temporary collections isolate test operations from the
original animal shelter dataset.
"""

from uuid import uuid4

import pytest

# Import the enhanced database module being tested.
from animal_shelter import AnimalShelter


@pytest.fixture
def test_shelter(monkeypatch):
    """Create an isolated MongoDB collection for each test."""

    # Use a unique collection name to avoid test conflicts
    # and protect existing animal records.
    collection_name = f"animals_test_{uuid4().hex}"

    # Temporarily change the collection setting for testing.
    # Pytest restores the original setting after each test.
    monkeypatch.setenv("MONGO_COLLECTION", collection_name)

    shelter = AnimalShelter()

    try:
        yield shelter

    finally:
        # Remove the temporary collection and release resources
        # even when a test fails.
        try:
            shelter.database.drop_collection(collection_name)
        finally:
            shelter.close()


@pytest.fixture
def sample_records(test_shelter):
    """Populate the temporary collection with predictable test data."""

    records = [
        {
            "animal_id": "TEST001",
            "name": "Max",
            "animal_type": "Dog",
            "breed": "Labrador Retriever Mix",
            "age_upon_outcome_in_weeks": 20
        },
        {
            "animal_id": "TEST002",
            "name": "Bella",
            "animal_type": "Dog",
            "breed": "Labrador Retriever Mix",
            "age_upon_outcome_in_weeks": 40
        },
        {
            "animal_id": "TEST003",
            "name": "Charlie",
            "animal_type": "Dog",
            "breed": "German Shepherd Mix",
            "age_upon_outcome_in_weeks": 100
        },
        {
            "animal_id": "TEST004",
            "name": "Luna",
            "animal_type": "Cat",
            "breed": "Domestic Shorthair Mix",
            "age_upon_outcome_in_weeks": 200
        },
        {
            "animal_id": "TEST005",
            "name": "Oliver",
            "animal_type": "Cat",
            "breed": "Domestic Shorthair Mix",
            "age_upon_outcome_in_weeks": 400
        }
    ]

    # Add records with known values to verify the calculations are correct.
    test_shelter.collection.insert_many(records)

    return test_shelter


@pytest.fixture(scope="module")
def original_shelter():
    """Connect to the original dataset for read-only testing."""

    shelter = AnimalShelter()

    try:
        yield shelter

    finally:
        shelter.close()