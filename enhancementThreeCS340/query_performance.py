"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Compares MongoDB query performance with and without indexing.
Execution statistics are collected to evaluate the effectiveness
of the compound rescue classification index.
"""

from animal_shelter import AnimalShelter

# Import the shared rescue criteria to ensure that performance
# comparisons use the same queries as the dashboard.
from rescue_filters import RESCUE_LABELS, get_rescue_filter

# Import the index name to maintain consistency with index creation.
from database_indexes import RESCUE_INDEX_NAME


def get_execution_stats(collection, query, hint):
    """Execute a query and retrieve MongoDB execution statistics."""

    # Use execustionStats to measure how the query actually performs.
    explanation = collection.database.command(
        "explain",
        {
            "find": collection.name,
            "filter": query,
            "hint": hint
        },
        verbosity="executionStats"
    )

    stats = explanation["executionStats"]

    # Return only the measurements needed for performance analysis
    # and eventual presentation within the dashboard.
    return {
        "execution_time_ms": stats["executionTimeMillis"],
        "documents_examined": stats["totalDocsExamined"],
        "keys_examined": stats["totalKeysExamined"],
        "records_returned": stats["nReturned"]
    }


def compare_query_performance(collection, rescue_type):
    """Compare collection scan and indexed query performance."""

    if rescue_type == "RESET":
        raise ValueError(
            "Select a specific rescue classification."
        )

    # Retrieve the same query for both execution methods
    # to ensure a consistent performance comparison.
    query = get_rescue_filter(rescue_type)

    # Force MongoDB to scan the collection without using an index.
    collection_scan = get_execution_stats(
        collection,
        query,
        {"$natural": 1}
    )

    # Force MongoDB to use the compound rescue classification index.
    indexed_query = get_execution_stats(
        collection,
        query,
        RESCUE_INDEX_NAME
    )

    # Both execution methods must return the same number of records.
    # Indexing should improve efficiency without changing results.
    if (
        collection_scan["records_returned"]
        != indexed_query["records_returned"]
    ):
        raise RuntimeError(
            "Query results differ between execution methods."
        )

    original_documents = collection_scan["documents_examined"]
    indexed_documents = indexed_query["documents_examined"]

    # Calculate the reduction in documents examined while
    # protecting against division by zero.
    reduction = (
        round(
            (
                (original_documents - indexed_documents)
                / original_documents
            ) * 100,
            2
        )
        if original_documents > 0 else 0
    )

    # Return structured results that can be reused by the dashboard.
    return {
        "classification": RESCUE_LABELS[rescue_type],
        "collection_scan": collection_scan,
        "indexed_query": indexed_query,
        "document_reduction_percentage": reduction
    }


def display_comparison(result):
    """Display query performance measurements in the terminal."""

    scan = result["collection_scan"]
    indexed = result["indexed_query"]

    print(f"\n--- {result['classification']} ---")

    # Display both execution methods side by side.
    print(
        f"{'Metric':<25}"
        f"{'Collection Scan':>18}"
        f"{'Indexed Query':>18}"
    )

    print("-" * 61)

    metrics = [
        ("Execution time (ms)", "execution_time_ms"),
        ("Documents examined", "documents_examined"),
        ("Index keys examined", "keys_examined"),
        ("Records returned", "records_returned")
    ]

    for label, key in metrics:
        print(
            f"{label:<25}"
            f"{scan[key]:>18,}"
            f"{indexed[key]:>18,}"
        )

    print(
        "\nReduction in documents examined: "
        f"{result['document_reduction_percentage']:.2f}%"
    )


def main():
    """Evaluate query performance for all rescue classifications."""

    shelter = None

    try:
        # Connect to MongoDB using the enhanced database module.
        shelter = AnimalShelter()

        # Verify that the compound index exists before running queries that use it.
        indexes = shelter.collection.index_information()

        if RESCUE_INDEX_NAME not in indexes:
            raise RuntimeError(
                "Required rescue index is missing. "
                "Run database_indexes.py first."
            )

        print("MongoDB Query Performance Analysis")
        print(
            f"Total collection records: "
            f"{shelter.count_records():,}"
        )

        # Evaluate each rescue classification independently.
        for rescue_type in RESCUE_LABELS:

            if rescue_type == "RESET":
                continue

            result = compare_query_performance(
                shelter.collection,
                rescue_type
            )

            display_comparison(result)

        print("\nQuery performance analysis completed successfully!")

    except Exception as error:
        # Report database or performance analysis failures.
        print(f"Performance analysis failed: {error}")
        raise SystemExit(1)

    finally:
        # Release database resources after completing the analysis.
        if shelter is not None:
            shelter.close()


# Run the performance analysis only when executed directly.
if __name__ == "__main__":
    main()