"""
Grazioso Salvare Animal Rescue
CS 499 - Enhancement Three: Databases

Interactive animal rescue dashboard featuring MongoDB aggregation,
rescue classification filters, searchable animal records,
geographic visualization, and database performance analysis.
"""

import logging
import re

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import dash_leaflet as dl

from dash import (
    Dash, html, dcc, dash_table,
    Input, Output, State
)

# Import the enhanced database module for CRUD operations
# and MongoDB aggregation pipelines.
from animal_shelter import AnimalShelter

# Reuse centralized rescue criteria throughout the application.
from rescue_filters import RESCUE_LABELS, get_rescue_filter

# Import index management and query performance functions.
from database_indexes import create_indexes
from query_performance import compare_query_performance


# -------------------------------------------------------------
# Application and Database Initialization
# -------------------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Establish the database connection and ensure indexes exist.
shelter = AnimalShelter()
create_indexes(shelter.collection)

app = Dash(__name__)
app.title = "Grazioso Salvare | Animal Rescue Analytics"

PRIMARY_COLOR = "#286D88"
SECONDARY_COLOR = "#64748B"
SUCCESS_COLOR = "#279568"

DEFAULT_MAP_CENTER = [30.2672, -97.7431]

# Preserve chronological ordering in age distribution chart.
AGE_GROUPS = [
    "Under 6 months",
    "6 months to 1 year",
    "1 to 3 years",
    "3 to 7 years",
    "7 years and older"
]

# Define the fields displayed in the animal records table.
TABLE_FIELDS = {
    "animal_id": "Animal ID",
    "name": "Name",
    "animal_type": "Type",
    "breed": "Breed",
    "sex_upon_outcome": "Sex",
    "age_upon_outcome": "Age",
    "color": "Color",
    "outcome_type": "Outcome"
}


# -------------------------------------------------------------
# Dashboard Helper Functions
# -------------------------------------------------------------

def summary_card(title, component_id):
    """Create a reusable summary statistic card."""

    return html.Div(
        [
            html.Div(title, className="summary-label"),
            html.Div(
                id=component_id,
                className="summary-value"
            )
        ],
        className="summary-card"
    )


def empty_figure(message):
    """Display a message when chart data is unavailable."""

    figure = go.Figure()

    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"size": 15, "color": SECONDARY_COLOR}
    )

    figure.update_layout(
        template="plotly_white",
        xaxis={"visible": False},
        yaxis={"visible": False},
        margin={"l": 20, "r": 20, "t": 20, "b": 20}
    )

    return figure


def format_figure(figure):
    """Apply consistent formatting to dashboard visualizations."""

    figure.update_layout(
        template="plotly_white",
        font={"family": "Arial", "color": "#334155"},
        margin={"l": 20, "r": 20, "t": 25, "b": 20},
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend_title_text=""
    )

    return figure


def build_search_query(rescue_type, search_text):
    """Combine rescue eligibility and text search criteria."""

    rescue_query = get_rescue_filter(rescue_type)

    # Return the original rescue filter when no search is entered.
    if not search_text or not search_text.strip():
        return rescue_query

    # Treat special characters in user input as plain text
    # so they do not interfere with how the search works
    search_text = re.escape(search_text.strip()[:100])

    # Search across all displayed animal record fields.
    search_query = {
        "$or": [
            {
                field: {
                    "$regex": search_text,
                    "$options": "i"
                }
            }
            for field in TABLE_FIELDS
        ]
    }

    # Combine both filters so searching does not bypass
    # the selected rescue classification requirements.
    return {
        "$and": [
            rescue_query,
            search_query
        ]
    }


def build_breed_chart(query):
    """Visualize breed counts calculated within MongoDB."""

    results = shelter.aggregate_breeds(query)

    if not results:
        return empty_figure("No matching breed records.")

    dataframe = pd.DataFrame(results)

    figure = px.bar(
        dataframe,
        x="count",
        y="breed",
        orientation="h",
        custom_data=["percentage"],
        color_discrete_sequence=[PRIMARY_COLOR],
        labels={
            "count": "Number of Records",
            "breed": "Breed"
        }
    )

    # Display the most common breeds at the top.
    figure.update_yaxes(autorange="reversed")

    figure.update_traces(
        hovertemplate=(
            "%{y}<br>"
            "Records: %{x:,}<br>"
            "Population: %{customdata[0]:.2f}%"
            "<extra></extra>"
        )
    )

    return format_figure(figure)


def build_age_chart(query):
    """Visualize age groups generated by MongoDB aggregation."""

    results = shelter.aggregate_ages(query)

    if not results:
        return empty_figure("No valid age records.")

    # Include empty age groups to preserve chart consistency
    # when search terms or rescue filters change.
    counts = {
        result["age_group"]: result["count"]
        for result in results
    }

    dataframe = pd.DataFrame({
        "age_group": AGE_GROUPS,
        "count": [
            counts.get(group, 0)
            for group in AGE_GROUPS
        ]
    })

    figure = px.bar(
        dataframe,
        x="age_group",
        y="count",
        text="count",
        color_discrete_sequence=[PRIMARY_COLOR],
        labels={
            "age_group": "Age Group",
            "count": "Number of Records"
        }
    )

    figure.update_traces(textposition="auto")

    return format_figure(figure)


def build_rescue_chart(query):
    """Display rescue eligibility within the selected population."""

    results = shelter.aggregate_rescue_classifications(query)

    if not results or not any(
        result["count"] for result in results
    ):
        return empty_figure("No eligible rescue records.")

    dataframe = pd.DataFrame(results)

    # Use a bar chart because rescue classifications can overlap.
    figure = px.bar(
        dataframe,
        x="count",
        y="classification",
        orientation="h",
        text="count",
        custom_data=["percentage"],
        color_discrete_sequence=[SUCCESS_COLOR],
        labels={
            "count": "Eligible Records",
            "classification": "Rescue Classification"
        }
    )

    figure.update_yaxes(autorange="reversed")

    figure.update_traces(
        hovertemplate=(
            "%{y}<br>"
            "Eligible records: %{x:,}<br>"
            "Population: %{customdata[0]:.2f}%"
            "<extra></extra>"
        )
    )

    return format_figure(figure)


# -------------------------------------------------------------
# Dashboard Layout
# -------------------------------------------------------------

app.layout = html.Div(
    [
        html.Header(
            [
                html.H1("Grazioso Salvare"),
                html.P("Animal Rescue Analytics Dashboard"),
                html.Span(
                    "CS 499 | Database Enhancement",
                    className="header-subtitle"
                )
            ],
            className="dashboard-header"
        ),

        html.Main(
            [
                # Rescue classification controls.
                html.Section(
                    [
                        html.H2("Rescue Classification"),

                        dcc.RadioItems(
                            id="rescue-filter",
                            options=[
                                {"label": label, "value": value}
                                for value, label
                                in RESCUE_LABELS.items()
                            ],
                            value="RESET",
                            className="rescue-options"
                        ),

                        html.Div(
                            id="active-filter",
                            className="active-filter"
                        )
                    ],
                    className="panel"
                ),

                html.Div(
                    id="status-message",
                    className="status-message"
                ),

                # Summary cards reflect both rescue and search filters.
                html.Div(
                    [
                        summary_card(
                            "Matching Records",
                            "total-count"
                        ),
                        summary_card("Dogs", "dog-count"),
                        summary_card("Cats", "cat-count"),
                        summary_card(
                            "Other Animals",
                            "other-count"
                        )
                    ],
                    className="summary-grid"
                ),

                # The records table and map are beside each other
                # so animal selection provides immediate feedback.
                html.Div(
                    [
                        html.Section(
                            [
                                html.H2("Animal Records"),

                                html.P(
                                    "Search the records or click "
                                    "any cell to select an animal."
                                ),

                                # Dedicated search controls
                                html.Div(
                                    [
                                        dcc.Input(
                                            id="animal-search",
                                            type="text",
                                            placeholder=(
                                                "Search name, ID, "
                                                "breed, type..."
                                            ),
                                            value="",
                                            debounce=True,
                                            maxLength=100,
                                            className="search-input"
                                        ),

                                        html.Button(
                                            "Search",
                                            id="search-button",
                                            n_clicks=0,
                                            className="search-button"
                                        ),

                                        html.Button(
                                            "Clear",
                                            id="clear-search",
                                            n_clicks=0,
                                            className="secondary-button"
                                        )
                                    ],
                                    className="search-container"
                                ),

                                dcc.Loading(
                                    dash_table.DataTable(
                                        id="animal-table",

                                        columns=[
                                            {
                                                "name": label,
                                                "id": field
                                            }
                                            for field, label
                                            in TABLE_FIELDS.items()
                                        ],

                                        data=[],
                                        page_size=10,
                                        page_action="native",
                                        sort_action="native",
                                        sort_mode="multi",

                                        # Cell selection
                                        cell_selectable=True,
                                        active_cell=None,

                                        style_table={
                                            "overflowX": "auto"
                                        },

                                        style_cell={
                                            "fontFamily": "Arial",
                                            "fontSize": "13px",
                                            "padding": "10px",
                                            "textAlign": "left",
                                            "minWidth": "75px",
                                            "maxWidth": "180px",
                                            "whiteSpace": "normal",
                                            "height": "auto",
                                            "cursor": "pointer"
                                        },

                                        style_header={
                                            "backgroundColor": "#E2E8F0",
                                            "fontWeight": "bold",
                                            "color": "#334155"
                                        },

                                        style_data_conditional=[
                                            {
                                                "if": {
                                                    "row_index": "odd"
                                                },
                                                "backgroundColor": "#F8FAFC"
                                            }
                                        ]
                                    )
                                )
                            ],
                            className="panel records-panel"
                        ),

                        # Selected animal information remains visible
                        # even when geographic coordinates are missing.
                        html.Section(
                            [
                                html.H2("Selected Animal"),

                                html.Div(
                                    id="selected-animal-details",
                                    className="animal-details"
                                ),

                                html.P(
                                    id="map-description",
                                    className="map-description"
                                ),

                                dl.Map(
                                    [
                                        dl.TileLayer(),

                                        dl.LayerGroup(
                                            id="map-marker"
                                        )
                                    ],
                                    id="animal-map",
                                    center=DEFAULT_MAP_CENTER,
                                    zoom=10,
                                    style={
                                        "height": "350px",
                                        "width": "100%"
                                    }
                                )
                            ],
                            className="panel map-panel"
                        )
                    ],
                    className="records-map-grid"
                ),

                # Database-driven analytical visualizations.
                html.Div(
                    [
                        html.Section(
                            [
                                html.H2("Top 10 Breeds"),
                                html.P(
                                    "Breed frequencies within "
                                    "the selected population."
                                ),
                                dcc.Loading(
                                    dcc.Graph(id="breed-chart")
                                )
                            ],
                            className="panel"
                        ),

                        html.Section(
                            [
                                html.H2("Age Distribution"),
                                html.P(
                                    "Age groups calculated "
                                    "within MongoDB."
                                ),
                                dcc.Loading(
                                    dcc.Graph(id="age-chart")
                                )
                            ],
                            className="panel"
                        )
                    ],
                    className="chart-grid"
                ),

                html.Section(
                    [
                        html.H2("Rescue Eligibility"),
                        html.P(
                            "An animal may qualify for "
                            "multiple rescue classifications."
                        ),
                        dcc.Loading(
                            dcc.Graph(id="rescue-chart")
                        )
                    ],
                    className="panel"
                ),

                # Performance comparisons are executed on demand
                # to avoid unnecessary full collection scans.
                html.Section(
                    [
                        html.H2("Database Query Performance"),

                        html.P(
                            "Compare full collection scans "
                            "against indexed MongoDB queries."
                        ),

                        html.Button(
                            "Run Performance Analysis",
                            id="performance-button",
                            n_clicks=0,
                            className="primary-button"
                        ),

                        dcc.Loading(
                            html.Div(id="performance-results")
                        ),

                        dcc.Loading(
                            dcc.Graph(
                                id="performance-chart",
                                figure=empty_figure(
                                    "Run analysis to view results."
                                )
                            )
                        ),

                        html.P(
                            "Execution times are individual "
                            "measurements and may vary between runs.",
                            className="muted-text"
                        )
                    ],
                    className="panel"
                )
            ],
            className="dashboard-content"
        ),

        html.Footer(
            "Grazioso Salvare | CS 499 Computer Science Capstone",
            className="dashboard-footer"
        )
    ]
)


# -------------------------------------------------------------
# Search and Filter Callbacks
# -------------------------------------------------------------

@app.callback(
    Output("animal-search", "value"),
    Input("clear-search", "n_clicks"),
    prevent_initial_call=True
)
def clear_search(n_clicks):
    """Clear the search field and restore matching records."""

    return ""


@app.callback(
    Output("animal-table", "data"),
    Output("animal-table", "active_cell"),
    Output("animal-table", "selected_cells"),
    Output("animal-table", "page_current"),
    Output("total-count", "children"),
    Output("dog-count", "children"),
    Output("cat-count", "children"),
    Output("other-count", "children"),
    Output("breed-chart", "figure"),
    Output("age-chart", "figure"),
    Output("rescue-chart", "figure"),
    Output("status-message", "children"),
    Output("active-filter", "children"),

    Input("rescue-filter", "value"),
    Input("animal-search", "value"),
    Input("search-button", "n_clicks")
)
def update_dashboard(rescue_type, search_text, n_clicks):
    """Refresh records and analytics using the active filters."""

    try:
        # Combine rescue eligibility and user-entered search criteria.
        query = build_search_query(rescue_type, search_text)

        records = shelter.read(query)
        table_records = []

        for record in records:

            row = {
                field: record.get(field, "")
                for field in TABLE_FIELDS
            }

            # Use MongoDB's unique document ID to keep track of each row
            # when the table is sorted or the page changes.
            row["id"] = str(record["_id"])

            # Retain geographic coordinates without displaying
            # them as additional columns in the table.
            row["location_lat"] = record.get("location_lat")
            row["location_long"] = record.get("location_long")

            table_records.append(row)

        # Calculate summary statistics directly within MongoDB.
        total = shelter.count_records(query)

        dogs = shelter.count_records({
            "$and": [
                query,
                {"animal_type": "Dog"}
            ]
        })

        cats = shelter.count_records({
            "$and": [
                query,
                {"animal_type": "Cat"}
            ]
        })

        other = total - dogs - cats

        breed_chart = build_breed_chart(query)
        age_chart = build_age_chart(query)
        rescue_chart = build_rescue_chart(query)

        message = (
            f"Showing {total:,} matching records."
            if total > 0
            else "No animals match the selected criteria."
        )

        # Display the active classification to provide
        # immediate confirmation when rescue filters change.
        active_filter = (
            f"Active classification: "
            f"{RESCUE_LABELS[rescue_type]}"
        )

        # Reset selection and and page number whenever the
        # the set of records changes.
        return (
            table_records,
            None,
            [],
            0,
            f"{total:,}",
            f"{dogs:,}",
            f"{cats:,}",
            f"{other:,}",
            breed_chart,
            age_chart,
            rescue_chart,
            message,
            active_filter
        )

    except Exception:
        # Log technical errors on the server while displaying
        # a readable message to the dashboard user.
        logger.exception("Dashboard update failed.")

        return (
            [],
            None,
            [],
            0,
            "—",
            "—",
            "—",
            "—",
            empty_figure("Breed data unavailable."),
            empty_figure("Age data unavailable."),
            empty_figure("Rescue data unavailable."),
            "Unable to retrieve database information.",
            "Classification unavailable."
        )


# -------------------------------------------------------------
# Animal Selection and Geographic Mapping
# -------------------------------------------------------------

@app.callback(
    Output("selected-animal-details", "children"),
    Output("map-marker", "children"),
    Output("animal-map", "center"),
    Output("animal-map", "zoom"),
    Output("map-description", "children"),
    Output("animal-table", "style_data_conditional"),

    Input("animal-table", "active_cell"),
    Input("animal-table", "data")
)
def select_animal(active_cell, records):
    """Display animal details and location when a row is clicked."""

    # Preserve alternating row colors when no animal is selected.
    row_styles = [
        {
            "if": {"row_index": "odd"},
            "backgroundColor": "#F8FAFC"
        }
    ]

    if not active_cell or not records:
        return (
            html.P("Click any animal in the records table."),
            [],
            DEFAULT_MAP_CENTER,
            10,
            "No animal selected.",
            row_styles
        )

    # Locate the animal using its stable identifier rather than
    # its visible row position, which may change during sorting.
    selected_id = active_cell.get("row_id")

    animal = next(
        (
            record for record in records
            if record["id"] == selected_id
        ),
        None
    )

    if animal is None:
        return (
            html.P("Select an animal from the table."),
            [],
            DEFAULT_MAP_CENTER,
            10,
            "No animal selected.",
            row_styles
        )

    # Highlight the entire selected row
    row_styles.append({
        "if": {
            "filter_query": (
                f'{{id}} = "{selected_id}"'
            )
        },
        "backgroundColor": "#D0E8F4",
        "color": "#183B4E",
        "fontWeight": "bold"
    })

    name = animal.get("name") or "Unnamed Animal"
    breed = animal.get("breed") or "Unknown Breed"

    # Display animal information independently of map availability.
    details = html.Div(
        [
            html.H3(name),

            html.P([
                html.Strong("Animal ID: "),
                animal.get("animal_id") or "Unknown"
            ]),

            html.P([
                html.Strong("Breed: "),
                breed
            ]),

            html.P([
                html.Strong("Type: "),
                animal.get("animal_type") or "Unknown"
            ]),

            html.P([
                html.Strong("Sex: "),
                animal.get("sex_upon_outcome") or "Unknown"
            ]),

            html.P([
                html.Strong("Age: "),
                animal.get("age_upon_outcome") or "Unknown"
            ]),

            html.P([
                html.Strong("Outcome: "),
                animal.get("outcome_type") or "Unknown"
            ])
        ],
        className="selected-animal-card"
    )

    try:
        # Retrieve coordinates by field name rather than
        # relying on fixed column positions.
        latitude = float(animal.get("location_lat"))
        longitude = float(animal.get("location_long"))

        if not (
            -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            raise ValueError("Invalid geographic coordinates.")

        position = [latitude, longitude]

        marker = dl.Marker(
            position=position,
            children=[
                dl.Tooltip(name),

                dl.Popup(
                    html.Div([
                        html.Strong(name),
                        html.Br(),
                        html.Span(breed)
                    ])
                )
            ]
        )

        return (
            details,
            [marker],
            position,
            13,
            f"Recorded location for {name}.",
            row_styles
        )

    except (TypeError, ValueError):
        # Animal details remain available even when the
        # dataset does not contain valid geographic coordinates.
        return (
            details,
            [],
            DEFAULT_MAP_CENTER,
            10,
            "Location information is unavailable for this animal.",
            row_styles
        )


# -------------------------------------------------------------
# Query Performance Callback
# -------------------------------------------------------------

@app.callback(
    Output("performance-results", "children"),
    Output("performance-chart", "figure"),
    Input("performance-button", "n_clicks"),
    prevent_initial_call=True
)
def update_performance(n_clicks):
    """Compare indexed and non-indexed rescue queries."""

    try:
        results = []

        # Evaluate each rescue classification independently.
        for rescue_type in RESCUE_LABELS:

            if rescue_type == "RESET":
                continue

            results.append(
                compare_query_performance(
                    shelter.collection,
                    rescue_type
                )
            )

        table_data = []
        chart_data = []

        # Convert MongoDB execution statistics into structured
        # data for the performance table and chart.
        for result in results:

            label = result["classification"]
            scan = result["collection_scan"]
            indexed = result["indexed_query"]

            table_data.append({
                "classification": label,
                "scan_time": scan["execution_time_ms"],
                "indexed_time": indexed["execution_time_ms"],
                "scan_docs": scan["documents_examined"],
                "indexed_docs": indexed["documents_examined"],
                "index_keys": indexed["keys_examined"],
                "returned": indexed["records_returned"],
                "reduction": (
                    f"{result['document_reduction_percentage']:.2f}%"
                )
            })

            chart_data.extend([
                {
                    "classification": label,
                    "method": "Collection Scan",
                    "documents": scan["documents_examined"]
                },
                {
                    "classification": label,
                    "method": "Indexed Query",
                    "documents": indexed["documents_examined"]
                }
            ])

        performance_table = dash_table.DataTable(
            data=table_data,

            columns=[
                {
                    "name": "Rescue Classification",
                    "id": "classification"
                },
                {"name": "Scan (ms)", "id": "scan_time"},
                {"name": "Indexed (ms)", "id": "indexed_time"},
                {"name": "Scan Documents", "id": "scan_docs"},
                {
                    "name": "Indexed Documents",
                    "id": "indexed_docs"
                },
                {"name": "Index Keys", "id": "index_keys"},
                {"name": "Returned", "id": "returned"},
                {"name": "Reduction", "id": "reduction"}
            ],

            style_table={"overflowX": "auto"},

            style_cell={
                "padding": "10px",
                "fontFamily": "Arial",
                "fontSize": "13px",
                "textAlign": "left",
                "whiteSpace": "normal"
            },

            style_header={
                "backgroundColor": "#E2E8F0",
                "fontWeight": "bold"
            },

            style_data_conditional=[
                {
                    "if": {"column_id": "reduction"},
                    "color": SUCCESS_COLOR,
                    "fontWeight": "bold"
                }
            ]
        )

        # Use a logarithmic scale so that smaller indexed document counts
        # are easier to see when compared to full collection scans.
        figure = px.bar(
            pd.DataFrame(chart_data),
            x="classification",
            y="documents",
            color="method",
            barmode="group",
            log_y=True,

            color_discrete_map={
                "Collection Scan": SECONDARY_COLOR,
                "Indexed Query": SUCCESS_COLOR
            },

            labels={
                "classification": "Rescue Classification",
                "documents": "Documents Examined (Log Scale)",
                "method": "Execution Method"
            }
        )

        return performance_table, format_figure(figure)

    except Exception:
        logger.exception("Performance analysis failed.")

        return (
            html.P("Unable to complete performance analysis."),
            empty_figure("Performance data unavailable.")
        )


# -------------------------------------------------------------
# Application Entry Point
# -------------------------------------------------------------

if __name__ == "__main__":

    try:
        # Restrict the development server to the local computer.
        app.run(
            host="127.0.0.1",
            port=8050,
            debug=False
        )

    finally:
        # Release database resources when the application stops.
        shelter.close()