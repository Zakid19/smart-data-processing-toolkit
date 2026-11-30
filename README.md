# Smart Data Processing Toolkit

A Python-based local-first application for dataset
profiling, cleaning, validation, transformation,
and export.

## Project Status

Development Phase: Phase 2

Current Version: 0.1.0

Status: Initial Project Initialization

## Features

Planned MVP features:

- CSV and Excel import
- Dataset preview
- Data profiling
- Missing value handling
- Duplicate detection and removal
- Column name normalization
- Data validation
- Data transformation
- CSV and Excel export
- Data quality reporting

## Technology Stack

- Python 3.11
- Streamlit
- Pandas
- NumPy
- OpenPyXL
- Pytest

## Requirements

- Python 3.11
- pip
- Git
- Visual Studio Code

## Installation

Clone the repository:

    git clone <repository-url>

Navigate to the project:

    cd smart-data-processing-toolkit

Create virtual environment:

    python -m venv .venv

Activate environment on Windows PowerShell:

    .\.venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

## Run Application

    streamlit run app.py

## Run Tests

    python -m pytest -v

## Project Architecture

The application uses Modular Layered Architecture:

- Presentation Layer
- Application Layer
- Processing Layer
- Infrastructure and Shared Layer

The processing engine is designed to operate
independently from Streamlit.

## Project Structure

    config/
    src/
    ui/
    tests/
    docs/
    sample_data/
    outputs/

## Data Privacy

Datasets are intended to be processed locally.

The application does not require paid external
AI APIs or cloud processing services.

## Development Roadmap

1. Requirement Analysis & System Design
2. Environment Setup & Project Initialization
3. Core Data Processing Engine
4. Streamlit UI Development
5. Application Integration
6. Testing & Quality Assurance
7. Documentation & Portfolio Preparation
8. Final Review & Release

## License

To be determined before public release.