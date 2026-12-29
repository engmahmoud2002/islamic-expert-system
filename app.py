
import streamlit as st
import pandas as pd
from pathlib import Path

# --------------------------------
# Page Configuration
# --------------------------------
st.set_page_config(
    page_title="Islamic Jurisprudence Expert System",
    page_icon="📚",
    layout="centered"
)

st.title("Islamic Jurisprudence Expert System")
st.subheader("Bank Transactions")

st.write(
    "A rule-based expert system that analyzes bank transactions "
    "using a structured knowledge base of documented Islamic "
    "jurisprudential rulings."
)

# --------------------------------
# Load Knowledge Base from Excel
# --------------------------------
EXCEL_FILE = Path(__file__).parent / "database1.xlsx"

@st.cache_data
def load_knowledge_base():
    knowledge = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Knowledge_Base"
    )

    rules = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Inference_Rules"
    )

    knowledge = knowledge.fillna("")
    rules = rules.fillna("")

    return knowledge, rules


try:
    knowledge_base, inference_rules = load_knowledge_base()

except Exception as e:
    st.error("Could not load the Excel knowledge base.")
    st.error(str(e))
    st.stop()


# --------------------------------
# User Interface
# --------------------------------
st.header("Transaction Details")

madhhab = st.selectbox(
    "Select a Madhhab:",
    ["Hanafi", "Maliki", "Shafi'i", "Hanbali"]
)

account_type = st.selectbox(
    "What type of bank account is involved?",
    [
        "Current / Demand Account",
        "Term / Savings Deposit",
        "Investment Account",
        "Debt / Late Payment",
        "Other / Not Sure"
    ]
)

principal_guaranteed = st.selectbox(
    "Does the bank guarantee returning the original capital?",
    ["Yes", "No", "Not Sure"]
)

return_type = st.selectbox(
    "What type of return or benefit is involved?",
    [
        "Fixed or pre-agreed interest",
        "Share of actual investment profit",
        "No return",
        "Additional amount for extending debt",
        "Other / Not Sure"
    ]
)

contract_type = st.selectbox(
    "Is the investment contract described as Mudarabah?",
    ["Yes", "No", "Not Sure"]
)


# --------------------------------
# Inference Engine
# --------------------------------
def infer_rule(
    account_type,
    principal_guaranteed,
    return_type,
    contract_type
):

    # Current / Demand Account with stipulated interest
    if (
        account_type == "Current / Demand Account"
        and return_type == "Fixed or pre-agreed interest"
    ):
        return "R002", "KB002"

    # Current / Demand Account without stipulated interest
    elif account_type == "Current / Demand Account":
        return "R001", "KB001"

    # Term or savings deposit with interest
    elif (
        account_type == "Term / Savings Deposit"
        and return_type == "Fixed or pre-agreed interest"
    ):
        return "R003", "KB003"

    # Mudarabah with capital guarantee or fixed return
    elif (
        account_type == "Investment Account"
        and contract_type == "Yes"
        and (
            principal_guaranteed == "Yes"
            or return_type == "Fixed or pre-agreed interest"
        )
    ):
        return "R011", "KB011"

    # Investment Mudarabah without capital guarantee
    elif (
        account_type == "Investment Account"
        and contract_type == "Yes"
        and principal_guaranteed == "No"
        and return_type == "Share of actual investment profit"
    ):
        return "R004", "KB004"

    # Debt increase for extension of repayment term
    elif (
        account_type == "Debt / Late Payment"
        and return_type == "Additional amount for extending debt"
    ):
        return "R010", "KB010"

    # Insufficient information
    else:
        return "R012", "KB012"


# --------------------------------
# Retrieve Records from Excel
# --------------------------------
def get_record(dataframe, column, value):

    matching_rows = dataframe[
        dataframe[column].astype(str) == str(value)
    ]

    if matching_rows.empty:
        return None

    return matching_rows.iloc[0]


# --------------------------------
# Display Result
# --------------------------------
if st.button("Analyze Transaction"):

    rule_id, knowledge_id = infer_rule(
        account_type,
        principal_guaranteed,
        return_type,
        contract_type
    )

    ruling = get_record(
        knowledge_base,
        "Knowledge_ID",
        knowledge_id
    )

    rule = get_record(
        inference_rules,
        "Rule_ID",
        rule_id
    )

    if ruling is None or rule is None:
        st.error(
            "The matching knowledge record or inference rule "
            "was not found in the Excel file."
        )

    else:

        st.header("System Result")

        st.write(
            "**Transaction:**",
            ruling["Transaction_or_Scenario"]
        )

        st.write(
            "**Classification:**",
            ruling["Fiqh_Classification_or_Ruling"]
        )

        st.subheader("Arabic Explanation")
        st.write(ruling["Arabic_Source_Summary"])

        st.subheader("English Explanation")
        st.write(ruling["English_Explanation"])

        st.subheader("Applied Inference Rule")

        st.write("Rule ID:", rule["Rule_ID"])
        st.write("Rule Name:", rule["Rule_Name"])
        st.write("IF:", rule["IF_Condition"])
        st.write("THEN:", rule["THEN_Result"])

        st.subheader("Knowledge Base Reference")

        st.write("Knowledge ID:", ruling["Knowledge_ID"])
        st.write("Authority:", ruling["Authority_Name"])
        st.write("Source:", ruling["Source_Title"])
        st.write("Reference:", ruling["Resolution_or_Section"])

        if ruling["Official_Source_URL"]:
            st.markdown(
                f"[Open Source]({ruling['Official_Source_URL']})"
            )

        st.write("Evidence Status:", ruling["Evidence_Status"])

        st.subheader("Madhhab Context")
        st.write(
            "Selected Madhhab:",
            madhhab
        )

        st.info(
            "The selected madhhab is recorded for research context. "
            "The displayed contemporary collective resolution is "
            "not automatically attributed to this madhhab."
        )

        st.warning(
            "This system analyzes summarized documented rulings. "
            "It does not issue new fatwas. Complex contracts require "
            "review of their actual terms and authoritative sources."
        )
