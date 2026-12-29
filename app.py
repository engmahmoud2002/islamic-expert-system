
import streamlit as st
import pandas as pd
from pathlib import Path


# ==========================================
# Islamic Jurisprudence Expert System
# Bank Transactions
# ==========================================

st.set_page_config(
    page_title="Islamic Jurisprudence Expert System",
    page_icon="📚",
    layout="wide"
)


# ==========================================
# Load Knowledge Base from Excel
# ==========================================

EXCEL_FILE = Path(__file__).parent / "database1.xlsx"


@st.cache_data
def load_knowledge_base():
    knowledge_base = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Knowledge_Base"
    )

    inference_rules = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Inference_Rules"
    )

    return knowledge_base, inference_rules


try:
    knowledge_base, inference_rules = load_knowledge_base()

except Exception as e:
    st.error("Unable to load the Excel knowledge base.")
    st.error(f"Error details: {e}")
    st.stop()


# ==========================================
# Expert System Inference Engine
# ==========================================

def infer_rules(
    account_type,
    principal_guaranteed,
    return_type,
    mudarabah
):
    """
    Match the user's transaction facts against the
    expert system's predefined inference conditions.

    Returns a list of matching (Rule_ID, Knowledge_ID) pairs.
    """

    matched_rules = []

    def add_rule(rule_id, knowledge_id):
        rule = (rule_id, knowledge_id)

        if rule not in matched_rules:
            matched_rules.append(rule)

    # ------------------------------------------
    # Current / Demand Account
    # ------------------------------------------

    if account_type == "Current / Demand Account":

        # A current account is generally treated as a loan
        add_rule("R001", "KB001")

        # Fixed interest is an additional prohibited issue
        if return_type == "Fixed / Pre-agreed Interest":
            add_rule("R002", "KB002")

    # ------------------------------------------
    # Term / Savings Deposit
    # ------------------------------------------

    elif account_type == "Term / Savings Deposit":

        if return_type == "Fixed / Pre-agreed Interest":
            add_rule("R003", "KB003")

        elif (
            return_type == "Actual Profit Share"
            and mudarabah == "Yes"
            and principal_guaranteed == "No"
        ):
            add_rule("R004", "KB004")

    # ------------------------------------------
    # Investment Account
    # ------------------------------------------

    elif account_type == "Investment Account":

        # Guaranteed capital or fixed return in Mudarabah
        if mudarabah == "Yes" and (
            principal_guaranteed == "Yes"
            or return_type == "Fixed / Pre-agreed Interest"
        ):
            add_rule("R011", "KB011")

        # Genuine profit-sharing investment
        elif (
            mudarabah == "Yes"
            and principal_guaranteed == "No"
            and return_type == "Actual Profit Share"
        ):
            add_rule("R004", "KB004")

    # ------------------------------------------
    # Debt / Late Payment
    # ------------------------------------------

    elif account_type == "Debt / Late Payment":

        if return_type == "Additional Amount for Extending Debt":
            add_rule("R010", "KB010")

    # ------------------------------------------
    # No matching specific rule
    # ------------------------------------------

    if not matched_rules:
        add_rule("R012", "KB012")

    return matched_rules


# ==========================================
# Retrieve Rule and Knowledge Records
# ==========================================

def get_rule_record(rule_id):
    result = inference_rules[
        inference_rules["Rule_ID"].astype(str) == str(rule_id)
    ]

    if result.empty:
        return None

    return result.iloc[0]


def get_knowledge_record(knowledge_id):
    result = knowledge_base[
        knowledge_base["Knowledge_ID"].astype(str)
        == str(knowledge_id)
    ]

    if result.empty:
        return None

    return result.iloc[0]


# ==========================================
# User Interface
# ==========================================

st.title("Islamic Jurisprudence Expert System")
st.subheader("Bank Transactions")

st.write(
    "A rule-based expert system for analyzing bank transactions "
    "using documented Islamic jurisprudential resolutions."
)

st.info(
    "This system analyzes transaction facts against its knowledge base. "
    "It is an academic decision-support tool and does not issue new fatwas."
)


# ==========================================
# Transaction Inputs
# ==========================================

st.header("Transaction Details")

account_type = st.selectbox(
    "What type of bank account or transaction is involved?",
    [
        "Current / Demand Account",
        "Term / Savings Deposit",
        "Investment Account",
        "Debt / Late Payment",
        "Other / Not Sure"
    ]
)

madhhab = st.selectbox(
    "Select a Madhhab:",
    [
        "Hanafi",
        "Maliki",
        "Shafi'i",
        "Hanbali"
    ]
)

principal_guaranteed = st.selectbox(
    "Does the bank guarantee returning the original capital?",
    [
        "Yes",
        "No",
        "Not Sure"
    ]
)

return_type = st.selectbox(
    "What type of return or additional payment is involved?",
    [
        "Fixed / Pre-agreed Interest",
        "Actual Profit Share",
        "No Return",
        "Additional Amount for Extending Debt",
        "Other / Not Sure"
    ]
)

mudarabah = st.selectbox(
    "Is the transaction based on a Mudarabah investment contract?",
    [
        "Yes",
        "No",
        "Not Sure"
    ]
)


# ==========================================
# Run Expert System
# ==========================================

if st.button("Analyze Transaction", type="primary"):

    applied_rules = infer_rules(
        account_type,
        principal_guaranteed,
        return_type,
        mudarabah
    )

    st.header("Expert System Analysis")

    st.write(f"**Selected Madhhab:** {madhhab}")

    st.write(f"**Transaction Type:** {account_type}")

    st.write(f"**Matched Rules:** {len(applied_rules)}")

    st.divider()

    for index, (rule_id, knowledge_id) in enumerate(
        applied_rules,
        start=1
    ):

        rule_record = get_rule_record(rule_id)

        knowledge_record = get_knowledge_record(knowledge_id)

        st.subheader(f"Result {index}")

        if rule_record is not None:

            st.write(f"**Applied Rule:** {rule_id}")

            rule_name = rule_record.get("Rule_Name", "")

            if pd.notna(rule_name):
                st.write(f"**Rule Name:** {rule_name}")

            rule_condition = rule_record.get("IF_Condition", "")

            if pd.notna(rule_condition):
                st.write(f"**Rule Condition:** {rule_condition}")

            rule_result = rule_record.get("THEN_Result", "")

            if pd.notna(rule_result):
                st.write(f"**Rule Result:** {rule_result}")

        else:
            st.warning(
                f"Inference rule {rule_id} was not found "
                "in the Excel Inference_Rules sheet."
            )

        if knowledge_record is not None:

            classification = knowledge_record.get(
                "Fiqh_Classification_or_Ruling",
                "Not Available"
            )

            st.write(f"**Fiqh Classification / Ruling:** {classification}")

            english_explanation = knowledge_record.get(
                "English_Explanation",
                ""
            )

            if pd.notna(english_explanation):
                st.write("**Explanation:**")
                st.write(english_explanation)

            arabic_summary = knowledge_record.get(
                "Arabic_Source_Summary",
                ""
            )

            if pd.notna(arabic_summary):
                st.write("**Arabic Source Summary:**")
                st.write(arabic_summary)

            authority_name = knowledge_record.get(
                "Authority_Name",
                ""
            )

            if pd.notna(authority_name):
                st.write(f"**Authority:** {authority_name}")

            source_title = knowledge_record.get(
                "Source_Title",
                ""
            )

            if pd.notna(source_title):
                st.write(f"**Source Title:** {source_title}")

            resolution_section = knowledge_record.get(
                "Resolution_or_Section",
                ""
            )

            if pd.notna(resolution_section):
                st.write(f"**Resolution / Section:** {resolution_section}")

            source_url = knowledge_record.get(
                "Official_Source_URL",
                ""
            )

            if pd.notna(source_url) and str(source_url).strip():
                st.markdown(f"**Source Link:** [Open Source]({source_url})")

            evidence_status = knowledge_record.get(
                "Evidence_Status",
                ""
            )

            if pd.notna(evidence_status):
                st.write(f"**Evidence Status:** {evidence_status}")

            attribution_note = knowledge_record.get(
                "Madhhab_Attribution_Note",
                ""
            )

            if pd.notna(attribution_note):
                st.caption(attribution_note)

        else:
            st.warning(
                f"Knowledge record {knowledge_id} was not found "
                "in the Excel Knowledge_Base sheet."
            )

        st.divider()

    # ==========================================
    # Madhhab Attribution Disclaimer
    # ==========================================

    st.warning(
        "The selected Madhhab is recorded for academic research context. "
        "Contemporary collective resolutions are not automatically "
        "attributed to a specific Madhhab. The displayed ruling depends "
        "on the source and evidence recorded in the knowledge base."
    )

    st.caption(
        "The system provides rule-based analysis of documented rulings. "
        "It does not replace qualified scholars or issue independent fatwas."
    )


# ==========================================
# Footer
# ==========================================

st.divider()

st.caption(
    "Artificial Intelligence Small Project | "
    "Rule-Based Islamic Jurisprudence Expert System"
)
