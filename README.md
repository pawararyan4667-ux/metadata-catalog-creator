# Metadata Catalog Creator

This project is a Streamlit-based metadata catalog creator for workforce datasets. It reads CSV or Excel datasets, profiles every column, and generates a searchable metadata catalog with technical, business, governance, security, ownership, and data quality information.

## Project Files

- `app3.py` - Main Streamlit web application.
- `test3.py` - Terminal-based function testing file.
- `data/` - Sample datasets used by the application and tests.
- `exports/` - Generated metadata catalog outputs after running the app.

## Features

- Upload CSV or Excel datasets through the Streamlit UI.
- Generate dataset-level and column-level metadata.
- Capture technical metadata such as data type, row count, missing values, unique values, and sample values.
- Generate business metadata such as business definition, business domain, source system, and data owner.
- Classify columns by category, sensitivity, security level, and permission level.
- Calculate a basic data quality score for each column.
- Search the generated metadata catalog.
- Download generated metadata catalog and data asset register CSV files.
- Run `test3.py` to test the main functions separately in the terminal.

## How To Run The Web App

Install the required packages:

```bash
pip install -r requirements.txt
```

Run the Streamlit app:

```bash
streamlit run app3.py
```

## How To Run The Test File

From the project folder, run:

```bash
python test3.py
```

The test file loads one real dataset from the `data` folder and prints function-by-function outputs in the terminal.

## Outputs

After generating the catalog, the app creates:

- `exports/metadata_catalog.csv`
- `exports/data_asset_register.csv`

These files contain the final metadata output produced by the application.
