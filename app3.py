"""
Metadata Catalog Creator web app.

Important difference from test3.py:
- app3.py is the Streamlit web application. It asks the user to upload datasets
  in the browser or place them in the data folder, then it shows the metadata
  catalog inside the web app.
- test3.py uses the same functions, but it prints the outputs directly
  in the VS Code terminal/output window for testing and demonstration.

The metadata logic is kept in reusable functions so both files use the same
rules for loading datasets, profiling columns, creating technical metadata,
adding business definitions, assigning owners, and classifying sensitivity.
"""

import os  # Used for working with folders and file paths.
import re  # Used for detecting patterns such as email addresses and phone numbers.
from datetime import datetime  # Used to record when the catalog was generated.

import pandas as pd
import streamlit as st  # Used to create the browser-based web app.


# The app reads input datasets from this folder.
DATA_FOLDER = "data"

# The app writes generated CSV outputs to this folder.
EXPORT_FOLDER = "exports"

# Create the required folders if they do not already exist.
# exist_ok=True prevents an error if the folders are already present.
os.makedirs(DATA_FOLDER, exist_ok=True)
os.makedirs(EXPORT_FOLDER, exist_ok=True)

def infer_dataset_context(dataset_name, df):
    """
    Infers dataset-level business metadata from the dataset name and columns.

    This replaces a fixed dictionary of dataset names. Instead of only working
    for one exact file name, the app checks keywords in the dataset name and
    column names to decide whether the dataset is about attrition, attendance,
    compensation, or a general business topic.
    """
    text_to_analyze = dataset_name.lower() + " " + " ".join(df.columns).lower() #combines the data set naame and columns into one big lowercase text

    if any(keyword in text_to_analyze for keyword in ["attrition", "turnover", "resign", "resignation", "retention"]):
        return {
            "asset_description": "Employee retention dataset used to understand workforce turnover risk.",
            "business_domain": "Human Resources",
            "primary_owner": "HR Analytics Team",
            "business_problem": "Reducing employee turnover and improving retention planning.",
            "source_system": "HR Information System",
        }

    if any(keyword in text_to_analyze for keyword in ["absence", "absenteeism", "attendance", "late", "hours"]):
        return {
            "asset_description": "Workforce attendance dataset used to analyze absence and productivity patterns.",
            "business_domain": "Workforce Operations",
            "primary_owner": "Workforce Planning Team",
            "business_problem": "Reducing absenteeism and improving workforce productivity.",
            "source_system": "Time and Attendance System",
        }

    if any(keyword in text_to_analyze for keyword in ["salary", "pay", "income", "wage", "bonus", "overtime", "compensation"]):
        return {
            "asset_description": "Compensation dataset used to understand workforce cost and pay governance.",
            "business_domain": "Finance and HR",
            "primary_owner": "Compensation and Benefits Team",
            "business_problem": "Managing workforce cost, salary governance, and overtime spend.",
            "source_system": "Payroll System",
        }

    return {
        "asset_description": "Dataset automatically added to the metadata catalog.",
        "business_domain": "General Business",
        "primary_owner": "Data Governance Team",
        "business_problem": "Supporting governed data discovery and analytics.",
        "source_system": "Unknown Source System",
    }

def normalize_dataset_name(file_name):
    """
    Converts a file name into a consistent dataset name.

    Example:
    "Employee Salaries - 2023.csv" becomes "employee_salaries___2023".
    """
    return os.path.splitext(file_name)[0].lower().replace(" ", "_").replace("-", "_")


def load_dataset(file_path):
    """
    Loads a CSV or Excel file into a pandas DataFrame.

    sep=None lets pandas detect delimiters automatically. This is important
    because one real dataset may use commas while another may use semicolons.
    encoding="utf-8-sig" removes hidden UTF-8 markers from column names.
    """
    if file_path.endswith(".csv"):
        return pd.read_csv(file_path, sep=None, engine="python", encoding="utf-8-sig")
    if file_path.endswith((".xlsx", ".xls")):
        return pd.read_excel(file_path)

    return None
 
def infer_column_category(column_name):
    """
    Assigns a broad category to a column using keywords in the column name.

    This helps the catalog group columns into areas such as Identifier,
    Demographic, Compensation, Attendance, Employment, or Performance.
    """
    name = column_name.lower()

    if any(word in name for word in ["id", "employee number", "emp"]):
        return "Identifier"

    if any(word in name for word in ["age", "gender", "education", "marital", "dob", "birth"]):
        return "Demographic"

    if any(word in name for word in ["salary", "income", "pay", "rate", "bonus", "overtime", "compensation"]):
        return "Compensation"

    if any(word in name for word in ["attrition", "termination", "left", "resign", "turnover"]):
        return "Attrition"

    if any(word in name for word in ["absence", "absenteeism", "workload", "time", "hours", "attendance"]):
        return "Attendance"

    if any(word in name for word in ["department", "job", "role", "position", "title", "manager"]):
        return "Employment"

    if any(word in name for word in ["performance", "satisfaction", "rating", "target", "engagement"]):
        return "Performance"

    if any(word in name for word in ["date", "month", "year", "day"]):
        return "Time"

    if any(word in name for word in ["distance", "travel", "transport"]):
        return "Location and Travel"

    return "General"


def infer_business_definition(column_name):
    """
    Creates a human-readable business definition for a column.

    If a known keyword is found, the function returns a specific definition.
    Otherwise, it creates a generic definition using the inferred category.
    """
    readable_name = column_name.replace("_", " ").replace("-", " ").title()
    name = column_name.lower()

    definitions = {
        "attrition": "Indicates whether an employee has left the organization.",
        "age": "Age of the employee.",
        "department": "Department or business unit where the employee works.",
        "jobrole": "Role or position assigned to the employee.",
        "job_role": "Role or position assigned to the employee.",
        "monthlyincome": "Monthly income or salary amount for the employee.",
        "monthly_income": "Monthly income or salary amount for the employee.",
        "overtime": "Indicates whether the employee works overtime.",
        "absenteeism": "Amount of working time missed due to employee absence.",
        "reason for absence": "Reason code explaining why an employee was absent.",
        "distance": "Distance between employee residence and work location.",
        "service time": "Length of service or tenure of the employee.",
        "salary": "Salary amount paid to an employee.",
        "gross pay": "Total pay before deductions.",
        "overtime pay": "Additional pay earned for overtime work.",
        "position": "Employee job position or title.",
    }

    compact_name = name.replace(" ", "").replace("_", "")

    for keyword, definition in definitions.items():
        compact_keyword = keyword.replace(" ", "").replace("_", "")
        if compact_keyword in compact_name:
            return definition

    category = infer_column_category(column_name)

    return f"{readable_name} is a {category.lower()} attribute used for workforce analysis and reporting."

def infer_sensitivity(column_name, series):
    """
    Classifies whether a column may contain sensitive information.

    The function checks the column name first, then scans sample values for
    patterns such as emails or phone numbers. This supports governance by
    flagging personal, compensation, restricted, and attendance-related data.
    """
    name = column_name.lower()

    restricted_keywords = [
        "ssn",
        "social security",
        "passport",
        "aadhaar",
        "pan",
        "bank",
        "account",
        "credit card",
    ]

    pii_keywords = [
        "name",
        "email",
        "phone",
        "mobile",
        "address",
        "dob",
        "birth",
        "gender",
        "marital",
        "age",
    ]

    compensation_keywords = [
        "salary",
        "income",
        "pay",
        "bonus",
        "overtime",
        "compensation",
        "rate",
    ]

    health_absence_keywords = [
        "absence",
        "absenteeism",
        "medical",
        "health",
        "disease",
        "body mass",
        "weight",
        "height",
    ]

    if any(word in name for word in restricted_keywords):
        return "Restricted"

    if any(word in name for word in compensation_keywords):
        return "Confidential - Compensation"

    if any(word in name for word in health_absence_keywords):
        return "Confidential - Workforce Health/Attendance"

    if any(word in name for word in pii_keywords):
        return "Confidential - Personal Data"

    sample_values = series.dropna().astype(str).head(25).tolist()

    email_pattern = r"[^@]+@[^@]+\.[^@]+"
    phone_pattern = r"^\+?\d[\d\s\-]{7,}$"

    for value in sample_values:
        if re.match(email_pattern, value):
            return "Confidential - Personal Data"
        if re.match(phone_pattern, value):
            return "Confidential - Personal Data"

    return "Internal"


def infer_data_owner(dataset_context, column_name):
    """
    Suggests the likely owner for a column.

    Ownership is based on the column category. For example, compensation fields
    go to the Compensation and Benefits Team, while attrition and demographic
    fields go to the HR Analytics Team.
    """
    category = infer_column_category(column_name)

    if category == "Compensation":
        return "Compensation and Benefits Team"

    if category in ["Attrition", "Performance", "Demographic", "Employment"]:
        return "HR Analytics Team"

    if category == "Attendance":
        return "Workforce Planning Team"

    return dataset_context["primary_owner"]

def infer_ownership_details(dataset_context, column_name):
    """
    Adds ownership and stewardship details for a column.
    
    Ownership metadata is not purely technical metadata, but it is commonly
    included in a metadata catlaog because it shows accountability.It tells users
    which buisness team owns the data, which governance team maintains metadata
    standards, and which technical team supports the dataset pipeline.
    """
    data_owner= infer_data_owner(dataset_context,column_name)
    
    return {
        "business_owner":data_owner,
        "data_steward":"Data Governance Team",
        "technical_owner":"Data Engineering Team",
    }

def infer_access_controls(sensitivity_classification):
    """
    Converts sensitivity classification into security and permission rules.

    Security and permission fields are governance/security metadata. They are
    displayed with the technical catalog because users need to know whether a coloumn can
    be viewed freely, needs approval,or should be restricted.
    """

    if sensitivity_classification == "Restricted":
        return{
            "security_level":"Restricted",
            "permission_level":"Approval Required",
            "allowed_user_groups":"Data Governance, Legal, Approved Data Owners",
            "approval_required":"Yes",
            "access_restriction_reason":"Highly sensitive identifier or financial account information.",
        }
    
    if sensitivity_classification == "Confidential - Compensation":
        return{
            "security_level":"High",
            "permission_level":"Restricted View",
            "allowed_user_groups":"Compensation Team, HR Leadership, Data Governance",
            "approval_required":"Yes",
            "access_restriction_reason":"Compensation data requires controlled HR and finance access.",
        }
    
    if sensitivity_classification == "Confidential- Workforce health/ Attendance":
        return{
            "security_level":"High",
            "permission_level":"Restricted View",
            "allowed_user_groups":"Workforce Planning, HR Leadership, Data Governance",
            "approval_required":"Yes",
            "access_restriction_reason":"Attendace or health-related workforce data requires limited access"
        }
    
    if sensitivity_classification == "Confidential -Personal Data":
        return{
            "security_level":"Medium",
            "permission_level":"Restricted View",
            "allowed_user_groups":"HR Analytics, Data Governance, Approved Analysts",
            "approval_required":"Yes",
            "access_restriction_reason":"Personal data requires privacy-aware access controls",
        }
    
    return{
        "security_level":"low",
        "permission_level":"Standard Internal Access",
        "allowed_user_groups":"Internal Analysts, Data Governance",
        "approval_required":"No",
        "access_restriction_reason":"General internal business data.",
    }

def calculate_data_quality_score(missing_percentage, uniqueness_percentage, total_rows):
    """
    Calculates a simple data quality score for a column.

    The score starts at 100 and is reduced mainly for missing values. It also
    reduces the score slightly when a populated dataset has no unique values.
    """
    score = 100

    if missing_percentage > 0:
        score -= min(missing_percentage, 40)

    if total_rows > 0 and uniqueness_percentage == 0:
        score -= 10

    return round(max(score, 0), 2)

def profile_column(dataset_name, dataset_context, df, column):
    """
    Creates one metadata record for one column.

    This is the main function that combines:
    - technical metadata, such as data type, row count, missing values, unique
      values, and sample values
    - business metadata, such as definition, owner, sensitivity, domain, and
      business problem
    """
    series = df[column]

    total_rows = len(df)
    missing_count = int(series.isna().sum())
    missing_percentage = round((missing_count / total_rows) * 100, 2) if total_rows else 0

    unique_count = int(series.nunique(dropna=True))
    uniqueness_percentage = round((unique_count / total_rows) * 100, 2) if total_rows else 0

    sample_values = series.dropna().astype(str).unique()[:5].tolist()

    sensitivity_classification = infer_sensitivity(column, series)
    data_owner = infer_data_owner(dataset_context, column)
    ownership_details = infer_ownership_details(dataset_context, column)
    access_controls = infer_access_controls(sensitivity_classification)

    return {
        "dataset_name": dataset_name,
        "business_domain": dataset_context["business_domain"],
        "source_system": dataset_context["source_system"],
        "asset_description": dataset_context["asset_description"],
        "business_problem": dataset_context["business_problem"],
        "column_name": column,
        "column_category": infer_column_category(column),
        "technical_data_type": str(series.dtype),
        "row_count": total_rows,
        "missing_count": missing_count,
        "missing_percentage": missing_percentage,
        "unique_count": unique_count,
        "uniqueness_percentage": uniqueness_percentage,
        "sample_values": ", ".join(sample_values),
        "business_definition": infer_business_definition(column),
        "data_owner": data_owner,
        "business_owner": ownership_details["business_owner"],
        "data_steward": ownership_details["data_steward"],
        "technical_owner": ownership_details["technical_owner"],
        "sensitivity_classification": sensitivity_classification,
        "security_level": access_controls["security_level"],
        "permission_level": access_controls["permission_level"],
        "allowed_user_groups": access_controls["allowed_user_groups"],
        "approval_required": access_controls["approval_required"],
        "access_restriction_reason": access_controls["access_restriction_reason"],
        "data_quality_score": calculate_data_quality_score(
            missing_percentage,
            uniqueness_percentage,
            total_rows,
        ),
        "catalog_created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    
def create_metadata_catalog(selected_files=None):
    """
    Builds the metadata catalog for datasets in the data folder.

    If selected_files is provided, only those files are cataloged. This keeps
    uploaded datasets separate from older files already present in the folder.

    It returns two DataFrames:
    - catalog_df: column-level metadata for every column in every dataset
    - dataset_df: dataset-level asset register with one row per dataset
    """
    catalog_records = []
    dataset_records = []

    files = [
        file for file in os.listdir(DATA_FOLDER)
        if file.endswith((".csv", ".xlsx", ".xls"))
    ]

    if selected_files is not None:
        selected_files = set(selected_files)
        files = [file for file in files if file in selected_files]

    for file in files:
        file_path = os.path.join(DATA_FOLDER, file)
        df = load_dataset(file_path)

        if df is None:
            continue

        dataset_name = normalize_dataset_name(file)
        dataset_context = infer_dataset_context(dataset_name, df)

        dataset_records.append(
            {
                "dataset_name": dataset_name,
                "file_name": file,
                "business_domain": dataset_context["business_domain"],
                "source_system": dataset_context["source_system"],
                "asset_description": dataset_context["asset_description"],
                "business_problem": dataset_context["business_problem"],
                "primary_owner": dataset_context["primary_owner"],
                "data_steward": "Data Governance Team",
                "technical_owner": "Data Engineering Team",
                "row_count": len(df),
                "column_count": len(df.columns),
            }
        )

        for column in df.columns:
            catalog_records.append(
                profile_column(dataset_name, dataset_context, df, column)
            )

    return pd.DataFrame(catalog_records), pd.DataFrame(dataset_records)

def main():
    """
    Runs the Streamlit web app.
    """
    st.set_page_config(
        page_title="Metadata Catalog Creator",
        layout="wide",
    )

    st.title("Metadata Catalog Creator")
    st.caption(
        "A centralized data dictionary for HR, absenteeism, and compensation datasets."
    )

    # Sidebar controls are the main user input area in the web app.
    # This is where the user uploads datasets instead of hard-coding a file.
    st.sidebar.header("Catalog Controls")

    # The app accepts multiple CSV or Excel files.
    # Uploaded files are saved into the data folder so create_metadata_catalog()
    # can scan them using the same folder-based logic.
    uploaded_files = st.sidebar.file_uploader(
        "Upload CSV or Excel datasets",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=True,
    )

    # Save each uploaded browser file into the local data folder.
    if uploaded_files:
        uploaded_file_names = []

        for uploaded_file in uploaded_files:
            uploaded_file_names.append(uploaded_file.name)
            file_path = os.path.join(DATA_FOLDER, uploaded_file.name)

            # If the dataset is already in the data folder, do not overwrite it.
            # This prevents Windows permission errors when the file is open,
            # locked, or already being used by the app.
            if os.path.exists(file_path):
                st.sidebar.info(
                    f"{uploaded_file.name} already exists in the data folder. "
                    "The existing file will be used."
                )
                continue

            with open(file_path, "wb") as file:
                file.write(uploaded_file.getbuffer())

        st.session_state["uploaded_file_names"] = uploaded_file_names
        st.sidebar.success("Files uploaded successfully.")
    elif "uploaded_file_names" not in st.session_state:
        st.session_state["uploaded_file_names"] = []

    # This reminds the user which three project datasets are expected.
    # The app can still work with other CSV or Excel files.
    st.sidebar.markdown("Expected project files:")
    st.sidebar.code(
        "employee_attrition.csv\nabsenteeism_at_work.csv\nemployee_salaries_2023.csv"
    )

    # CHANGE 1: Add a metadata view selector in the sidebar.
    # This lets the user decide whether the catalog table should show all fields,
    # only technical metadata, or business/governance metadata.
    metadata_view = st.sidebar.radio(
        "Choose metadata view",
        ["All Metadata", "Technical Metadata", "Business/Governance Metadata"],
    )

    # CHANGE 2: Initialize session state for generated catalog outputs.
    # Streamlit reruns the whole script whenever the user types in the search box.
    # Storing the DataFrames in session_state keeps the generated catalog available
    # after the rerun, so the search bar can work without losing the UI.
    if "catalog_df" not in st.session_state:
        st.session_state["catalog_df"] = pd.DataFrame()
    if "dataset_df" not in st.session_state:
        st.session_state["dataset_df"] = pd.DataFrame()
    if "catalog_generated" not in st.session_state:
        st.session_state["catalog_generated"] = False

    # The catalog is generated when the user clicks this button.
    # The result is stored in session_state so search/filter actions do not erase it.
    if st.sidebar.button("Generate Metadata Catalog"):
        selected_files = st.session_state.get("uploaded_file_names") or None
        catalog_df, dataset_df = create_metadata_catalog(selected_files)

        if catalog_df.empty:
            st.warning("No datasets found. Upload files or place them inside the data folder.")
            st.session_state["catalog_generated"] = False
        else:
            # Save the two final deliverables as CSV files.
            metadata_export_path = os.path.join(EXPORT_FOLDER, "metadata_catalog.csv")
            asset_export_path = os.path.join(EXPORT_FOLDER, "data_asset_register.csv")

            catalog_df.to_csv(metadata_export_path, index=False)
            dataset_df.to_csv(asset_export_path, index=False)

            # CHANGE 3: Store generated outputs in session_state.
            # This fixes the issue where the page refreshed and lost the generated table
            # when the user typed something into the search box.
            st.session_state["catalog_df"] = catalog_df
            st.session_state["dataset_df"] = dataset_df
            st.session_state["catalog_generated"] = True
            st.session_state["success_message"] = "Metadata catalog generated successfully."

    # CHANGE 4: Display the generated catalog outside the button block.
    # This is the main fix for the search bar. The table remains visible because
    # it is read from session_state instead of existing only during the button click.
    if st.session_state["catalog_generated"]:
        catalog_df = st.session_state["catalog_df"]
        dataset_df = st.session_state["dataset_df"]

        if st.session_state.get("success_message"):
            st.success(st.session_state["success_message"])

        st.subheader("Business Problem")

        st.write(
            "This catalog supports workforce governance by documenting datasets related "
            "to employee turnover, absenteeism, productivity, salary, and workforce cost."
        )

        # High-level metrics give a quick summary of the catalog output.
        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Datasets Cataloged", dataset_df["dataset_name"].nunique())
        col2.metric("Columns Documented", len(catalog_df))
        col3.metric(
            "Sensitive Columns",
            len(catalog_df[catalog_df["sensitivity_classification"] != "Internal"]),
        )
        col4.metric(
            "Average Data Quality Score",
            round(catalog_df["data_quality_score"].mean(), 2),
        )

        st.subheader("Data Asset Register")
        st.dataframe(dataset_df, use_container_width=True)

        # CHANGE 5: Define column groups for the metadata view selector.
        # Technical Metadata focuses on structure/profiling fields.
        # Business/Governance Metadata focuses on meaning, ownership, security, and permissions.
        technical_columns = [
            "dataset_name",
            "column_name",
            "column_category",
            "technical_data_type",
            "row_count",
            "missing_count",
            "missing_percentage",
            "unique_count",
            "uniqueness_percentage",
            "sample_values",
        ]

        business_governance_columns = [
            "dataset_name",
            "business_domain",
            "source_system",
            "asset_description",
            "business_problem",
            "column_name",
            "business_definition",
            "data_owner",
            "business_owner",
            "data_steward",
            "technical_owner",
            "sensitivity_classification",
            "security_level",
            "permission_level",
            "allowed_user_groups",
            "approval_required",
            "access_restriction_reason",
            "data_quality_score",
            "catalog_created_at",
        ]

        if metadata_view == "Technical Metadata":
            display_columns = [col for col in technical_columns if col in catalog_df.columns]
            display_df = catalog_df[display_columns].copy()
            st.subheader("Search Technical Metadata Catalog")
        elif metadata_view == "Business/Governance Metadata":
            display_columns = [col for col in business_governance_columns if col in catalog_df.columns]
            display_df = catalog_df[display_columns].copy()
            st.subheader("Search Business/Governance Metadata Catalog")
        else:
            display_df = catalog_df.copy()
            st.subheader("Search Metadata Catalog")

        # CHANGE 6: Search now runs against the selected display table.
        # Because display_df comes from session_state-backed catalog_df, typing here
        # filters the current catalog instead of resetting the full page.
        search = st.text_input(
            "Search by dataset, column, owner, definition, category, sensitivity, security, or permission",
            key="metadata_search",
        )

        filtered_df = display_df.copy()

        if search:
            search_lower = search.lower()
            filtered_df = filtered_df[
                filtered_df.apply(
                    lambda row: search_lower in " ".join(row.astype(str)).lower(),
                    axis=1,
                )
            ]

        st.dataframe(filtered_df, use_container_width=True)

        # Summary table showing how many columns fall into each sensitivity class.
        st.subheader("Sensitivity Summary")

        sensitivity_summary = (
            catalog_df.groupby(["dataset_name", "sensitivity_classification"])
            .size()
            .reset_index(name="column_count")
        )

        st.dataframe(sensitivity_summary, use_container_width=True)

        # Summary table showing security and permission rules by dataset.
        st.subheader("Security and Permissions Summary")

        security_summary = (
            catalog_df.groupby(["dataset_name", "security_level", "permission_level", "approval_required"])
            .size()
            .reset_index(name="column_count")
        )

        st.dataframe(security_summary, use_container_width=True)

        # Summary table showing how many columns fall into each business category.
        st.subheader("Column Category Summary")

        category_summary = (
            catalog_df.groupby(["dataset_name", "column_category"])
            .size()
            .reset_index(name="column_count")
        )

        st.dataframe(category_summary, use_container_width=True)

        # Download buttons allow the user to export the generated catalog outputs.
        st.download_button(
            label="Download Metadata Catalog CSV",
            data=catalog_df.to_csv(index=False),
            file_name="metadata_catalog.csv",
            mime="text/csv",
        )

        st.download_button(
            label="Download Data Asset Register CSV",
            data=dataset_df.to_csv(index=False),
            file_name="data_asset_register.csv",
            mime="text/csv",
        )
    else:
        st.info(
            "Upload the three datasets or place them inside the data folder, then click Generate Metadata Catalog."
        )


if __name__ == "__main__":
    main()
