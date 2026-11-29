"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

This module manages MongoDB connectivity, CRUD operations,
and aggregation pipelines for the animal rescue application.

Enhancements include secure database configuration, improved
error handling, input validation, and database-side analysis.
"""

import os
import logging
from pathlib import Path

from pymongo import MongoClient
from pymongo.errors import PyMongoError
from dotenv import load_dotenv

# Import reusable rescue criteria to maintain consistent filtering
from rescue_filters import RESCUE_LABELS, get_rescue_filter


# Load connection settings from the .env file in the project directory.
# This keeps database credentials separate from the source code.
load_dotenv(Path(__file__).resolve().parent / ".env")

# Create a module-level logger for reporting database errors.
logger = logging.getLogger(__name__)


class AnimalShelter:
    """Manages database connectivity and animal shelter records."""

    def __init__(self):
        """Establish and verify a connection to MongoDB."""

        # Retrieve database configuration from environment variables.
        uri = os.getenv("MONGO_URI")
        database_name = os.getenv("MONGO_DATABASE")
        collection_name = os.getenv("MONGO_COLLECTION")

        # Prevent connection attempts with incomplete configuration.
        if not all([uri, database_name, collection_name]):
            raise ValueError("Missing MongoDB configuration settings.")

        # Limit the time spent attempting to locate an available server.
        self.client = MongoClient(
            uri,
            serverSelectionTimeoutMS=5000
        )

        try:
            # MongoClient connects lazily, so ping the server to
            # confirm that the connection is available.
            self.client.admin.command("ping")

            # Establish references to the database and collection.
            self.database = self.client[database_name]
            self.collection = self.database[collection_name]

        except PyMongoError:
            # Release resources and report the failure without
            # exposing potentially sensitive connection details.
            self.client.close()
            raise ConnectionError(
                "Unable to connect to MongoDB."
            ) from None

    # ---------------------------------------------------------
    # CRUD Operations
    # ---------------------------------------------------------

    def create(self, data):
        """Insert a new animal record into the collection."""

        # MongoDB documents must be supplied as dictionaries.
        if not isinstance(data, dict) or not data:
            raise ValueError("Animal data must be a non-empty dictionary.")

        try:
            result = self.collection.insert_one(data)

            # Confirm that MongoDB acknowledged the insertion.
            return result.acknowledged

        except PyMongoError:
            logger.error("Unable to insert animal record.")
            raise

    def read(self, query=None):
        """Retrieve animal records matching the supplied query."""

        # An empty query retrieves all records in the collection.
        if query is None:
            query = {}

        if not isinstance(query, dict):
            raise ValueError("Query must be a dictionary.")

        try:
            # Convert the MongoDB cursor into a list for use
            # by the dashboard and other application components.
            return list(self.collection.find(query))

        except PyMongoError:
            logger.error("Unable to retrieve animal records.")
            raise

    def update(self, query, new_values, many=False):
        """Update one or more matching animal records."""

        # Reject empty filters to prevent unintended mass updates.
        if not isinstance(query, dict) or not query:
            raise ValueError("Update requires a non-empty query.")

        if not isinstance(new_values, dict) or not new_values:
            raise ValueError("Update requires valid field values.")

        # Use $set to update specified fields without replacing
        # the remaining contents of the animal record.
        update_data = {"$set": new_values}

        try:
            # Update a single record by default. Multiple records
            # are updated only when explicitly requested.
            if many:
                result = self.collection.update_many(query, update_data)
            else:
                result = self.collection.update_one(query, update_data)

            return result.modified_count

        except PyMongoError:
            logger.error("Unable to update animal records.")
            raise

    def delete(self, query, many=False):
        """Delete one or more matching animal records."""

        # Reject empty filters to prevent accidental deletion
        # of the entire collection.
        if not isinstance(query, dict) or not query:
            raise ValueError("Delete requires a non-empty query.")

        try:
            # Multiple records are deleted only when explicitly requested.
            if many:
                result = self.collection.delete_many(query)
            else:
                result = self.collection.delete_one(query)

            return result.deleted_count

        except PyMongoError:
            logger.error("Unable to delete animal records.")
            raise

    # ---------------------------------------------------------
    # Database Utility Methods
    # ---------------------------------------------------------

    def count_records(self, query=None):
        """Return the number of records matching a query."""

        if query is None:
            query = {}

        if not isinstance(query, dict):
            raise ValueError("Query must be a dictionary.")

        # Perform the count within MongoDB rather than retrieving
        # all matching documents and counting them in Python.
        return self.collection.count_documents(query)

    def close(self):
        """Release the MongoDB connection resources."""

        self.client.close()

    # ---------------------------------------------------------
    # MongoDB Aggregation Pipelines
    # ---------------------------------------------------------

    def aggregate_breeds(self, query=None, limit=10):
        """
        Return the most common breeds, their record counts,
        and their percentages of the filtered population.
        """

        if query is None:
            query = {}

        if not isinstance(query, dict):
            raise ValueError("Query must be a dictionary.")

        if not isinstance(limit, int) or limit < 1:
            raise ValueError("Limit must be a positive integer.")

        pipeline = [
            # Filter records before performing calculations.
            {"$match": query},

            # Use $facet to calculate breed counts and the total
            # population within a single database operation.
            {
                "$facet": {
                    "breeds": [
                        # Group records by breed and count each group.
                        {
                            "$group": {
                                "_id": {
                                    "$ifNull": ["$breed", "Unknown"]
                                },
                                "count": {"$sum": 1}
                            }
                        },

                        # Sort by frequency and limit the results.
                        {"$sort": {"count": -1, "_id": 1}},
                        {"$limit": limit}
                    ],

                    # Count all records in the filtered population.
                    "total": [
                        {"$count": "count"}
                    ]
                }
            },

            # Extract the total count from the results.
            {
                "$set": {
                    "total": {
                        "$ifNull": [
                            {"$arrayElemAt": ["$total.count", 0]},
                            0
                        ]
                    }
                }
            },

            # Convert each breed result into a separate document.
            {"$unwind": "$breeds"},

            # Calculate percentages using the entire filtered
            # population rather than only the displayed breeds.
            {
                "$project": {
                    "_id": 0,
                    "breed": "$breeds._id",
                    "count": "$breeds.count",
                    "percentage": {
                        "$round": [
                            {
                                "$multiply": [
                                    {
                                        "$divide": [
                                            "$breeds.count",
                                            "$total"
                                        ]
                                    },
                                    100
                                ]
                            },
                            2
                        ]
                    }
                }
            }
        ]

        try:
            # MongoDB performs the calculations and returns
            # summarized results instead of individual records.
            return list(self.collection.aggregate(pipeline))

        except PyMongoError:
            logger.error("Unable to aggregate breed information.")
            raise

    def aggregate_ages(self, query=None):
        """Group matching animal records into defined age ranges."""

        if query is None:
            query = {}

        if not isinstance(query, dict):
            raise ValueError("Query must be a dictionary.")

        pipeline = [
            # Apply the selected rescue classification filter.
            {"$match": query},

            # Exclude missing, non-numeric, and negative ages
            # to prevent invalid records from affecting analysis.
            {
                "$match": {
                    "age_upon_outcome_in_weeks": {
                        "$type": "number",
                        "$gte": 0
                    }
                }
            },

            # Group animal ages into ranges measured in weeks.
            # Lower boundaries are inclusive; upper boundaries
            # are exclusive. Ages of 364 weeks or more are seniors.
            {
                "$bucket": {
                    "groupBy": "$age_upon_outcome_in_weeks",
                    "boundaries": [0, 26, 52, 156, 364],
                    "default": "Senior",
                    "output": {
                        "count": {"$sum": 1}
                    }
                }
            },

            # Convert numeric bucket identifiers into readable
            # age group labels for the dashboard.
            {
                "$project": {
                    "_id": 0,
                    "age_group": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$eq": ["$_id", 0]},
                                    "then": "Under 6 months"
                                },
                                {
                                    "case": {"$eq": ["$_id", 26]},
                                    "then": "6 months to 1 year"
                                },
                                {
                                    "case": {"$eq": ["$_id", 52]},
                                    "then": "1 to 3 years"
                                },
                                {
                                    "case": {"$eq": ["$_id", 156]},
                                    "then": "3 to 7 years"
                                }
                            ],
                            "default": "7 years and older"
                        }
                    },
                    "count": 1
                }
            }
        ]

        try:
            return list(self.collection.aggregate(pipeline))

        except PyMongoError:
            logger.error("Unable to aggregate animal ages.")
            raise

    def aggregate_rescue_classifications(self, query=None):
        """
        Calculate eligibility counts and percentages for each
        rescue classification within the selected population.
        """

        if query is None:
            query = {}

        if not isinstance(query, dict):
            raise ValueError("Query must be a dictionary.")

        # Create an aggregation branch for the total population.
        facets = {
            "total": [
                {"$count": "count"}
            ]
        }

        # Analyze each rescue type separately using the shared filters
        # since animals can qualify for more than one category.
        for rescue_type in RESCUE_LABELS:

            # RESET represents all animals, not a rescue category.
            if rescue_type == "RESET":
                continue

            facets[rescue_type] = [
                {"$match": get_rescue_filter(rescue_type)},
                {"$count": "count"}
            ]

        pipeline = [
            # Establish the population being analyzed.
            {"$match": query},

            # Evaluate all rescue categories within one pipeline.
            {"$facet": facets}
        ]

        try:
            result = list(self.collection.aggregate(pipeline))

        except PyMongoError:
            logger.error("Unable to aggregate rescue classifications.")
            raise

        if not result:
            return []

        summary = result[0]

        # Empty results mean no animals matched the criteria.
        total = (
            summary["total"][0]["count"]
            if summary["total"] else 0
        )

        classifications = []

        # Format the results for dashboard presentation.
        for rescue_type, label in RESCUE_LABELS.items():

            if rescue_type == "RESET":
                continue

            count = (
                summary[rescue_type][0]["count"]
                if summary[rescue_type] else 0
            )

            # Calculate eligibility relative to the population
            # being analyzed while avoiding division by zero.
            percentage = (
                round((count / total) * 100, 2)
                if total > 0 else 0
            )

            classifications.append({
                "classification": label,
                "count": count,
                "percentage": percentage
            })

        return classifications