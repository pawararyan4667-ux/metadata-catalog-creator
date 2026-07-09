"""
Test file for the Metadata Catalog Creator project.

Important difference from app3.py:
- app3.py is the Streamlit web app. It asks the user to upload datasets in the
  browser and then displays the metadata catalog inside the web page.
- test3.py is the terminal testing version. It uses one real dataset
  from the same data folder and prints each function's output directly in the
  VS Code terminal/output window.

This file is useful for showing that every important function in app3.py has
been tested separately before being used in the web application.
"""

import logging
import os

import pandas as pd

# When this test file imports functions from app.py, Streamlit is not being run
# as a browser app. This line keeps unnecessary Streamlit logs quieter.
logging.getLogger("streamlit").setLevel(logging.ERROR)

# Import the actual project functions from app3.py.
# This means the test file is testing the same logic used by the web app.
from app3 import (
    calculate_data_quality_score,
    create_metadata_catalog,
    infer_access_controls,
    infer_business_definition,
    infer_column_category,
    infer_data_owner,
    infer_dataset_context,
    infer_ownership_details,
    infer_sensitivity,
    load_dataset,
    normalize_dataset_name,
    profile_column,
)


# This is one of the real datasets used by the final app.
# The test file does not ask the user to upload it through the browser.
# Instead, it loads the dataset directly from the data folder and prints results.
DATASET_FILE = "WA_Fn-UseC_-HR-Employee-Attrition.csv"
DATASET_PATH = os.path.join("data", DATASET_FILE)


def print_section(title):
    """
    Prints a clear heading in the terminal.

    This makes the output easier to explain during a demonstration because each
    function test appears under its own numbered section.
    """
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def main():
    """
    Runs function-by-function tests using the real employee attrition dataset.

    Each section below calls one function from app3.py and prints the output in
    the terminal, so the function logic can be reviewed without opening the
    Streamlit web app.
    """

    # Test 1: Check whether the dataset file name is cleaned into a standard
    # dataset name used by the metadata catalog.
    print_section("1. Testing normalize_dataset_name()")
    dataset_name = normalize_dataset_name(DATASET_FILE)
    print("Input file name:", DATASET_FILE)
    print("Normalized dataset name:", dataset_name)

    # Test 2: Load the real CSV file from the data folder.
    # This proves that the same loading function used by the app can read the
    # dataset successfully.
    print_section("2. Testing load_dataset()")
    df = load_dataset(DATASET_PATH)
    print("Dataset loaded successfully:", df is not None)
    print("Shape of dataset:", df.shape)
    print("First 5 columns:", list(df.columns[:5]))

    # Test 3: Infer dataset-level business context.
    # This checks whether the project can identify that the dataset is related
    # to employee retention and HR analytics.
    print_section("3. Testing infer_dataset_context()")
    dataset_context = infer_dataset_context(dataset_name, df)
    print("Dataset context inferred:")
    for key, value in dataset_context.items():
        print(f"{key}: {value}")

    # These real columns are selected from the employee attrition dataset.
    # They cover different metadata categories: identifier, demographic,
    # employment, compensation, overtime, and attrition.
    test_columns = [
        "EmployeeNumber",
        "Age",
        "Department",
        "MonthlyIncome",
        "OverTime",
        "Attrition",
    ]

    # Test 4: Classify each selected column into a business category.
    print_section("4. Testing infer_column_category()")
    for column in test_columns:
        print(f"{column}: {infer_column_category(column)}")

    # Test 5: Generate a business-friendly definition for each selected column.
    print_section("5. Testing infer_business_definition()")
    for column in test_columns:
        print(f"{column}: {infer_business_definition(column)}")

        # Test 6: Check the sensitivity classification logic.
    # For example, Age is personal data and MonthlyIncome is compensation data.
    print_section("6. Testing infer_sensitivity()")
    for column in test_columns:
        sensitivity = infer_sensitivity(column, df[column])
        print(f"{column}: {sensitivity}")

    # Test 7: Assign a likely data owner based on the dataset context and
    # column category.
    print_section("7. Testing infer_data_owner()")
    for column in test_columns:
        owner = infer_data_owner(dataset_context, column)
        print(f"{column}: {owner}")

    # Test 7A: Show expanded ownership details.
    # These fields show accountability: business owner, data steward, and
    # technical owner.
    print_section("7A. Testing infer_ownership_details()")
    for column in test_columns:
        ownership = infer_ownership_details(dataset_context, column)
        print(f"{column}: {ownership}")

    # Test 7B: Show security and permission rules.
    # These are inferred from each column's sensitivity classification.
    print_section("7B. Testing infer_access_controls()")
    for column in test_columns:
        sensitivity = infer_sensitivity(column, df[column])
        access_controls = infer_access_controls(sensitivity)
        print(f"{column}: {sensitivity} -> {access_controls}")

     # Test 8: Calculate a simple data quality score for one real column.
    # The score uses missing percentage and uniqueness information.
    print_section("8. Testing calculate_data_quality_score()")
    column = "MonthlyIncome"
    series = df[column]
    total_rows = len(df)
    missing_count = int(series.isna().sum())
    missing_percentage = round((missing_count / total_rows) * 100, 2)
    unique_count = int(series.nunique(dropna=True))
    uniqueness_percentage = round((unique_count / total_rows) * 100, 2)
    score = calculate_data_quality_score(
        missing_percentage,
        uniqueness_percentage,
        total_rows,
    )
    print("Column tested:", column)
    print("Missing percentage:", missing_percentage)
    print("Uniqueness percentage:", uniqueness_percentage)
    print("Data quality score:", score)

    # Test 9: Create one complete metadata record for one column.
    # This combines technical metadata and business metadata into one output.
    print_section("9. Testing profile_column()")
    profile = profile_column(dataset_name, dataset_context, df, "MonthlyIncome")
    for key, value in profile.items():
        print(f"{key}: {value}")

    # Test 10: Show only the technical metadata fields.
    # This section is useful for explaining technical metadata separately from
    # business metadata, as requested by the supervisor.
    print_section("10. Technical Metadata Representation")
    technical_records = []

    for column in test_columns:
        profile = profile_column(dataset_name, dataset_context, df, column)
        technical_records.append(
            {
                "dataset_name": profile["dataset_name"],
                "column_name": profile["column_name"],
                "technical_data_type": profile["technical_data_type"],
                "row_count": profile["row_count"],
                "missing_count": profile["missing_count"],
                "missing_percentage": profile["missing_percentage"],
                "unique_count": profile["unique_count"],
                "uniqueness_percentage": profile["uniqueness_percentage"],
                "sample_values": profile["sample_values"],
                "data_owner": profile["data_owner"],
                "data_steward": profile["data_steward"],
                "technical_owner": profile["technical_owner"],
                "sensitivity_classification": profile["sensitivity_classification"],
                "security_level": profile["security_level"],
                "permission_level": profile["permission_level"],
                "allowed_user_groups": profile["allowed_user_groups"],
                "approval_required": profile["approval_required"],
            }
        )

    technical_metadata_df = pd.DataFrame(technical_records)
    print("This table shows technical metadata plus ownership, security, and permission fields.")
    print(technical_metadata_df.to_string(index=False))

    # Test 11: Generate the full metadata catalog for all datasets in the data
    # folder. This is the same catalog generation logic used by the Streamlit app.
    print_section("11. Testing create_metadata_catalog()")
    catalog_df, dataset_df = create_metadata_catalog()
    print("Metadata catalog shape:", catalog_df.shape)
    print("Data asset register shape:", dataset_df.shape)
    print("Datasets cataloged:", list(dataset_df["dataset_name"]))
if __name__ == "__main__":
    main()
