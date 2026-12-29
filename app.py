import re
from pathlib import Path

import pandas as pd
import streamlit as st

# ============================================================
# Islamic Jurisprudence Expert System - Data-driven version
# Rules are read and evaluated from database1.xlsx.
# ============================================================

st.set_page_config(
    page_title="Islamic Jurisprudence Expert System",
    page_icon="📚",
    layout="wide",
)

EXCEL_FILE = Path(__file__).parent / "database1.xlsx"


# -----------------------------
# General utilities
# -----------------------------

def is_missing(value):
    try:
        return pd.isna(value)
    except (TypeError, ValueError):
        return False


def clean_value(value):
    if is_missing(value):
        return ""
    return str(value).strip()


def normalize_value(value):
    """Normalize text values for reliable comparisons."""
    if isinstance(value, bool):
        return value
    if value is None or is_missing(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    text = re.sub(r"\s+", "_", text)
    return text


def as_bool(value):
    value = normalize_value(value)
    if value in (True, "true", "yes", "1"):
        return True
    if value in (False, "false", "no", "0"):
        return False
    return None


def values_equal(left, right):
    """Compare values while treating common Yes/No and True/False values equally."""
    left_bool = as_bool(left)
    right_bool = as_bool(right)

    if left_bool is not None or right_bool is not None:
        return (
            left_bool is not None
            and right_bool is not None
            and left_bool == right_bool
        )

    return normalize_value(left) == normalize_value(right)


# -----------------------------
# Load the Excel knowledge base
# -----------------------------

@st.cache_data
def load_knowledge_base():
    if not EXCEL_FILE.exists():
        raise FileNotFoundError(f"Excel file not found: {EXCEL_FILE}")

    knowledge = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Knowledge_Base",
        engine="openpyxl",
    )
    rules = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Inference_Rules",
        engine="openpyxl",
    )
    madhhab_rules = pd.read_excel(
        EXCEL_FILE,
        sheet_name="Madhhab_Rules",
        engine="openpyxl",
    )

    required_knowledge_columns = {"Knowledge_ID"}
    required_rule_columns = {
        "Rule_ID", "Rule_Name", "IF_Condition", "THEN_Result", "Knowledge_ID"
    }
    required_madhhab_columns = {
        "Madhhab", "Rule_ID", "IF_Condition", "THEN_Result"
    }

    missing_knowledge = required_knowledge_columns - set(knowledge.columns)
    missing_rules = required_rule_columns - set(rules.columns)
    missing_madhhab = required_madhhab_columns - set(madhhab_rules.columns)

    if missing_knowledge:
        raise ValueError(
            "Knowledge_Base is missing columns: "
            + ", ".join(sorted(missing_knowledge))
        )
    if missing_rules:
        raise ValueError(
            "Inference_Rules is missing columns: "
            + ", ".join(sorted(missing_rules))
        )
    if missing_madhhab:
        raise ValueError(
            "Madhhab_Rules is missing columns: "
            + ", ".join(sorted(missing_madhhab))
        )

    return knowledge, rules, madhhab_rules


try:
    knowledge_base, inference_rules, madhhab_rules = load_knowledge_base()
except Exception as error:
    st.error("Unable to load the Excel knowledge base.")
    st.exception(error)
    st.stop()


# -----------------------------
# Safe IF-condition parser
# Supports: AND, OR, parentheses, =, ==, !=, >, <, >=, <=, IN [a,b]
# No eval() or exec() is used.
# -----------------------------

TOKEN_PATTERN = re.compile(
    r"\s*(>=|<=|!=|==|=|>|<|\(|\)|\[|\]|,|"
    r"\bAND\b|\bOR\b|\bIN\b|"
    r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|"
    r"-?\d+(?:\.\d+)?|[A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)


def tokenize_condition(condition):
    tokens = []
    position = 0
    condition = str(condition).strip()

    while position < len(condition):
        match = TOKEN_PATTERN.match(condition, position)
        if not match:
            if condition[position:].strip() == "":
                break
            raise ValueError(
                f"Unsupported syntax near: {condition[position:position + 30]}"
            )
        tokens.append(match.group(1))
        position = match.end()

    return tokens


class ConditionParser:
    def __init__(self, tokens, facts):
        self.tokens = tokens
        self.facts = facts
        self.position = 0

    def peek(self):
        if self.position >= len(self.tokens):
            return None
        return self.tokens[self.position]

    def take(self):
        token = self.peek()
        if token is None:
            raise ValueError("Unexpected end of condition")
        self.position += 1
        return token

    def accept(self, expected):
        token = self.peek()
        if token is not None and token.upper() == expected:
            self.position += 1
            return True
        return False

    def parse(self):
        result = self.parse_or()
        if self.peek() is not None:
            raise ValueError(f"Unexpected token: {self.peek()}")
        return bool(result)

    def parse_or(self):
        result = self.parse_and()
        while self.accept("OR"):
            right = self.parse_and()
            result = bool(result) or bool(right)
        return result

    def parse_and(self):
        result = self.parse_atom()
        while self.accept("AND"):
            right = self.parse_atom()
            result = bool(result) and bool(right)
        return result

    def parse_atom(self):
        if self.accept("("):
            result = self.parse_or()
            if not self.accept(")"):
                raise ValueError("Missing closing parenthesis")
            return result

        field = self.take()
        if field.upper() in {"AND", "OR", "IN"}:
            raise ValueError(f"Expected a field name, found {field}")

        operator = self.take().upper()
        if operator == "IN":
            if not self.accept("["):
                raise ValueError("Expected '[' after IN")
            choices = []
            if not self.accept("]"):
                while True:
                    choices.append(self.parse_value())
                    if self.accept("]"):
                        break
                    if not self.accept(","):
                        raise ValueError("Expected ',' or ']' in IN list")
            left = self.facts.get(field)
            if left is None:
                return False
            return any(values_equal(left, choice) for choice in choices)

        right = self.parse_value()
        left = self.facts.get(field)
        if left is None:
            return False

        if operator in ("=", "=="):
            return values_equal(left, right)
        if operator == "!=":
            return not values_equal(left, right)

        try:
            left_number = float(left)
            right_number = float(right)
        except (TypeError, ValueError):
            return False

        if operator == ">":
            return left_number > right_number
        if operator == "<":
            return left_number < right_number
        if operator == ">=":
            return left_number >= right_number
        if operator == "<=":
            return left_number <= right_number

        raise ValueError(f"Unsupported operator: {operator}")

    def parse_value(self):
        token = self.take()

        if token.startswith("'") or token.startswith('"'):
            return normalize_value(token[1:-1])

        lower = token.lower()
        if lower == "true":
            return True
        if lower == "false":
            return False

        if re.fullmatch(r"-?\d+(?:\.\d+)?", token):
            number = float(token)
            return int(number) if number.is_integer() else number

        if token in self.facts:
            return self.facts[token]

        return normalize_value(token)


def evaluate_condition(condition, facts):
    if not clean_value(condition):
        return False
    tokens = tokenize_condition(condition)
    return ConditionParser(tokens, facts).parse()


# -----------------------------
# Convert the current UI answers into rule facts
# -----------------------------

def build_transaction_facts(
    account_type,
    principal_guaranteed,
    return_type,
    mudarabah,
):
    is_current = account_type == "Current / Demand Account"
    is_deposit = account_type == "Term / Savings Deposit"
    is_investment = account_type == "Investment Account"
    is_debt = account_type == "Debt / Late Payment"

    fixed_interest = return_type == "Fixed / Pre-agreed Interest"
    actual_profit = return_type == "Actual Profit Share"
    debt_extension_amount = (
        return_type == "Additional Amount for Extending Debt"
    )
    capital_guarantee = principal_guaranteed == "Yes"
    mudarabah_yes = mudarabah == "Yes"

    # A Mudarabah claim is relevant only to investment/deposit products.
    mudarabah_product = (is_investment or is_deposit) and mudarabah_yes

    facts = {
        "account_type": (
            "current_account" if is_current else
            "term_savings" if is_deposit else
            "investment_account" if is_investment else
            "debt_late_payment" if is_debt else
            "other"
        ),
        "deposit_type": "term" if is_deposit else None,
        "bank_repayment_obligation": (
            True if is_current else
            capital_guarantee if principal_guaranteed != "Not Sure" else
            None
        ),
        "stipulated_interest": fixed_interest,
        "genuine_mudarabah": bool(
            mudarabah_product and actual_profit and not capital_guarantee
        ),
        "bank_guarantees_capital": (
            capital_guarantee if principal_guaranteed != "Not Sure" else None
        ),
        "claimed_mudarabah": mudarabah_product,
        "fixed_guaranteed_return": fixed_interest,
        "capital_guarantee_by_mudarib": bool(
            mudarabah_product and capital_guarantee
        ),
        "debt_due": is_debt,
        "extension_of_term": debt_extension_amount,
        "extra_amount_for_extension": debt_extension_amount,
        "stipulated_lender_benefit": False,
        "required_facts_missing": (
            account_type == "Other / Not Sure"
            or principal_guaranteed == "Not Sure"
            or return_type == "Other / Not Sure"
            or mudarabah == "Not Sure"
        ),
    }
    return facts


# -----------------------------
# Data-driven inference engine
# -----------------------------

def infer_rules(facts, rules_table):
    matched = []

    for _, rule in rules_table.iterrows():
        rule_id = clean_value(rule.get("Rule_ID"))
        knowledge_id = clean_value(rule.get("Knowledge_ID"))
        condition = clean_value(rule.get("IF_Condition"))

        if not rule_id or not knowledge_id or not condition:
            continue

        try:
            if evaluate_condition(condition, facts):
                matched.append((rule_id, knowledge_id, rule))
        except Exception as error:
            st.warning(
                f"Rule {rule_id} could not be evaluated: {error}"
            )

    # R012 is a safeguard when no specific rule matches.
    if not matched:
        fallback = rules_table[
            rules_table["Rule_ID"].astype(str).str.strip() == "R012"
        ]
        if not fallback.empty:
            rule = fallback.iloc[0]
            matched.append(
                ("R012", clean_value(rule.get("Knowledge_ID")), rule)
            )

    return matched


def infer_madhhab_rule(facts, selected_madhhab, madhhab_rules_table):
    """Evaluate only rules explicitly assigned to the selected madhhab."""
    if madhhab_rules_table is None or madhhab_rules_table.empty:
        return []

    selected = madhhab_rules_table[
        madhhab_rules_table["Madhhab"].astype(str).str.strip()
        == selected_madhhab
    ]

    matched = []
    for _, rule in selected.iterrows():
        condition = clean_value(rule.get("IF_Condition"))
        if not condition:
            continue

        try:
            if evaluate_condition(condition, facts):
                matched.append(rule)
        except Exception as error:
            st.warning(
                "Madhhab rule "
                f"{clean_value(rule.get('Rule_ID'))} "
                f"could not be evaluated: {error}"
            )

    return matched


# -----------------------------
# Retrieve linked knowledge records
# -----------------------------

def get_knowledge_record(knowledge_id):
    rows = knowledge_base[
        knowledge_base["Knowledge_ID"].astype(str).str.strip()
        == str(knowledge_id).strip()
    ]
    return None if rows.empty else rows.iloc[0]


def display_field(record, column, label):
    if record is None or column not in record.index:
        return

    value = clean_value(record.get(column))
    if value:
        st.write(f"**{label}:** {value}")


# -----------------------------
# User interface
# -----------------------------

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

st.header("Transaction Details")

account_type = st.selectbox(
    "What type of bank account or transaction is involved?",
    [
        "Current / Demand Account",
        "Term / Savings Deposit",
        "Investment Account",
        "Debt / Late Payment",
        "Other / Not Sure",
    ],
)

madhhab = st.selectbox(
    "Select a Madhhab:",
    ["Hanafi", "Maliki", "Shafi'i", "Hanbali"],
)

principal_guaranteed = st.selectbox(
    "Does the bank guarantee returning the original capital?",
    ["Yes", "No", "Not Sure"],
)

return_type = st.selectbox(
    "What type of return or additional payment is involved?",
    [
        "Fixed / Pre-agreed Interest",
        "Actual Profit Share",
        "No Return",
        "Additional Amount for Extending Debt",
        "Other / Not Sure",
    ],
)

mudarabah = st.selectbox(
    "Is the transaction based on a Mudarabah investment contract?",
    ["Yes", "No", "Not Sure"],
)

st.subheader("Madhhab-Specific Loan Rule")
stipulated_benefit = st.selectbox(
    "Does the loan contract explicitly stipulate a benefit or extra return for the lender?",
    ["No", "Yes", "Not Sure"],
    help=(
        "This question checks a classical rule shared by the four schools. "
        "It is separate from contemporary Academy resolutions."
    ),
)

if st.button("Analyze Transaction", type="primary"):
    facts = build_transaction_facts(
        account_type,
        principal_guaranteed,
        return_type,
        mudarabah,
    )
    facts["stipulated_lender_benefit"] = (
        stipulated_benefit == "Yes"
    )

    applied_rules = infer_rules(facts, inference_rules)
    selected_madhhab_rules = infer_madhhab_rule(
        facts,
        madhhab,
        madhhab_rules,
    )

    st.header("Expert System Analysis")
    st.write(f"**Selected Madhhab:** {madhhab}")
    st.write(f"**Transaction Type:** {account_type}")
    st.write(
        f"**Contemporary / General Rules Matched:** {len(applied_rules)}"
    )
    st.divider()

    st.subheader(f"Selected Madhhab Analysis: {madhhab}")

    if selected_madhhab_rules:
        for school_rule in selected_madhhab_rules:
            st.success(clean_value(school_rule.get("THEN_Result")))
            st.write(
                f"**Madhhab Rule ID:** "
                f"{clean_value(school_rule.get('Rule_ID'))}"
            )
            st.write(
                f"**Issue:** {clean_value(school_rule.get('Issue'))}"
            )
            st.write(
                f"**IF condition:** "
                f"{clean_value(school_rule.get('IF_Condition'))}"
            )
            st.write(
                f"**Classical references:** "
                f"{clean_value(school_rule.get('Classical_References'))}"
            )
            st.write(
                f"**Comparative source:** "
                f"{clean_value(school_rule.get('Comparative_Source'))}"
            )
            st.caption(
                clean_value(school_rule.get("Evidence_Status"))
            )
    elif stipulated_benefit == "Not Sure":
        st.info(
            "The loan-benefit fact is uncertain. "
            "No madhhab-specific rule was triggered."
        )
    else:
        st.info(
            f"No verified madhhab-specific rule in the current "
            f"knowledge base was triggered for {madhhab}. "
            "This does not mean the transaction is permissible; "
            "it means the current database has no matching "
            "school-specific rule."
        )

    st.divider()
    st.subheader(
        "Contemporary Collective Resolutions / General Rules"
    )

    for index, (rule_id, knowledge_id, rule_record) in enumerate(
        applied_rules,
        start=1,
    ):
        knowledge_record = get_knowledge_record(knowledge_id)

        st.subheader(f"Result {index}")
        st.write(f"**Applied Rule:** {rule_id}")
        display_field(rule_record, "Rule_Name", "Rule Name")
        display_field(
            rule_record,
            "IF_Condition",
            "Rule Condition",
        )
        display_field(
            rule_record,
            "THEN_Result",
            "Rule Result",
        )

        if knowledge_record is not None:
            display_field(
                knowledge_record,
                "Fiqh_Classification_or_Ruling",
                "Fiqh Classification / Ruling",
            )

            explanation = clean_value(
                knowledge_record.get("English_Explanation")
            )
            if explanation:
                st.write("**Explanation:**")
                st.write(explanation)

            arabic_summary = clean_value(
                knowledge_record.get("Arabic_Source_Summary")
            )
            if arabic_summary:
                st.write("**Arabic Source Summary:**")
                st.write(arabic_summary)

            display_field(
                knowledge_record,
                "Authority_Name",
                "Authority",
            )
            display_field(
                knowledge_record,
                "Source_Title",
                "Source Title",
            )
            display_field(
                knowledge_record,
                "Resolution_or_Section",
                "Resolution / Section",
            )

            source_url = clean_value(
                knowledge_record.get("Official_Source_URL")
            )
            if source_url:
                urls = [
                    url.strip()
                    for url in source_url.split(";")
                    if url.strip()
                ]
                links = " | ".join(
                    f"[Open Source {i + 1}]({url})"
                    for i, url in enumerate(urls)
                )
                st.markdown(f"**Source Link:** {links}")

            display_field(
                knowledge_record,
                "Evidence_Status",
                "Evidence Status",
            )

            attribution_note = clean_value(
                knowledge_record.get("Madhhab_Attribution_Note")
            )
            if attribution_note:
                st.caption(attribution_note)
        else:
            st.warning(
                f"Knowledge record {knowledge_id} was not found "
                "in the Excel Knowledge_Base sheet."
            )

        st.divider()

    st.info(
        "The selected Madhhab filters the separate Madhhab_Rules sheet. "
        "Contemporary International Islamic Fiqh Academy resolutions "
        "remain a separate collective-authority layer and are not "
        "attributed to a school."
    )
    st.caption(
        "The system provides rule-based analysis of documented rulings. "
        "It does not replace qualified scholars or issue independent fatwas."
    )

st.divider()
st.caption(
    "Artificial Intelligence Small Project | "
    "Rule-Based Islamic Jurisprudence Expert System"
)
