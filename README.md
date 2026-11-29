# CS 499 – Database Enhancement

## Project Overview

This project is an enhanced version of my Grazioso Salvare Animal Rescue application originally developed in CS 340. The application uses Python, MongoDB, and Dash to manage animal shelter records and identify animals that meet specific rescue training requirements.

The purpose of this enhancement was to improve database performance, security, data analysis, and the overall user experience.

## Repository Organization

- **CS340 Original:** Contains the original application developed in CS 340.
- **enhancementThreeCS340:** Contains the enhanced application developed for my CS 499 Computer Science Capstone.

## Enhancements

- Improved CRUD operations with input validation and error handling.
- Moved database connection settings to environment variables.
- Implemented MongoDB aggregation pipelines to analyze breeds, age groups, and rescue eligibility.
- Created database indexes to improve query efficiency.
- Added query performance comparisons between collection scans and indexed queries.
- Redesigned the interactive dashboard with improved navigation, search functionality, visualizations, and animal selection.
- Implemented automated testing using Pytest.

## Database Performance

Database indexes were implemented to reduce the number of documents MongoDB examines when filtering animals by rescue classification.

The following results were obtained using the original dataset of 10,000 animal records.

| Rescue Classification | Collection Scan | Indexed Query | Reduction |
|---|---:|---:|---:|
| Water Rescue | 10,000 | 17 | 99.83% |
| Mountain or Wilderness Rescue | 10,000 | 5 | 99.95% |
| Disaster or Individual Tracking | 10,000 | 4 | 99.96% |

These results represent the number of documents examined during query execution. Both execution methods returned identical record counts.

## Automated Testing

A suite of 37 automated tests was developed using Pytest to verify:

- Database connectivity
- CRUD operations
- Input validation and data integrity
- Aggregation accuracy
- Rescue classification filtering
- Database indexing and query performance

All 37 tests passed in 1.99 seconds during local testing. Temporary MongoDB collections were used to isolate CRUD testing from the original dataset.

## Technologies Used

- Python
- MongoDB
- PyMongo
- Dash
- Plotly
- Pandas
- Dash Leaflet
- Pytest
- Python-dotenv
- Visual Studio Code
- Git and GitHub

## Running Automated Tests

With MongoDB running, the original dataset imported, and the required indexes created, execute:

```bash
python -m pytest tests -v
```

## Course Outcomes

This enhancement demonstrates my ability to implement database solutions, evaluate performance trade-offs, apply appropriate computing techniques, and incorporate security practices into application development.

## Author

Michael Burch

Southern New Hampshire University

CS 499 – Computer Science Capstone