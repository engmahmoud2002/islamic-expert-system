import re
from pathlib import Path

import pandas as pd
import streamlit as st

# ============================================================
# Islamic Jurisprudence Expert System - Data-driven version
# The inference rules and rulings are loaded from database1.xlsx.
# ============================================================

st.set_page_config(
    page_title="Islamic Jurisprudence Expert System",
    page_icon="📚",
    layout="wide",
)

EXCEL_FILE = Path(__file__).parent / "database1.xlsx"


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
    if isinstance(value, bool):
        return value
    if value is None or is_missing(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    return re.sub(r"\s+", "_", str(value).strip().lower())


def as_bool(value):
    value = normalize_value(value)
    if value in (True, "true", "yes", "1"):
        return True
    if value in (False, "false", "no", "0"):
        return False
    return None


@st.cache_data
def load_knowledge_base():
    if not EXCEL_FILE.exists():
        raise FileNotFoundError(f"Excel file not found: {EXCEL_FILE}")

    knowledge = pd.read_excel(EXCEL_FILE, sheet_name="Knowledge_Base", engine="openpyxl")
    rules = pd.read_excel(EXCEL_FILE, sheet_name="Inference_Rules", engine="openpyxl")

    required_knowledge_columns = {"Knowledge_ID"}
    required_rule_columns = {"Rule_ID", "Rule_Name", "IF_Condition", "THEN_Result", "Knowledge_ID"}
    missing_knowledge = required_knowledge_columns - set(knowledge.columns)
    missing_rules = required_rule_columns - set(rules.columns)
    if missing_knowledge:
        raise ValueError("Knowledge_Base is missing columns: " + ", ".join(sorted(missing_knowledge)))
    if missing_rules:
        raise ValueError("Inference_Rules is missing columns: " + ", ".join(sorted(missing_rules)))
    return knowledge, rules


try:
    knowledge_base, inference_rules = load_knowledge_base()
except Exception as error:
    st.error("Unable to load the Excel knowledge base.")
    st.exception(error)
    st.stop()


# Safe expression parser: no eval() or exec().
TOKEN_PATTERN = re.compile(
    r"\s*(>=|<=|!=|==|=|>|<|\(|\)|\[|\]|,|"
    r"\bAND\b|\bOR\b|\bNOT\b|\bIN\b|"
    r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|"
    r"-?\d+(?:\.\d+)?|[A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)


def tokenize_condition(condition):
    tokens, position = [], 0
    condition = str(condition).strip()
    while position < len(condition):
        match = TOKEN_PATTERN.match(condition, position)
        if not match:
            if condition[position:].strip() == "":
                break
            raise ValueError(f"Unsupported syntax near: {condition[position:position + 30]}")
        tokens.append(match.group(1))
        position = match.end()
    return tokens


class ConditionParser:
    def __init__(self, tokens, facts):
        self.tokens = tokens
        self.facts = facts
        self.position = 0

    def peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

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
        result = self.parse_not()
        while self.accept("AND"):
            right = self.parse_not()
            result = bool(result) and bool(right)
        return result

    def parse_not(self):
        if self.accept("NOT"):
            return not bool(self.parse_not())
        return self.parse_atom()

    def parse_atom(self):
        if self.accept("("):
            result = self.parse_or()
            if not self.accept(")"):
                raise ValueError("Missing closing parenthesis")
            return result

        field = self.take()
        if field.upper() in {"AND", "OR", "NOT", "IN"}:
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
            return False if left is None else any(self.values_equal(left, item) for item in choices)

        right = self.parse_value()
        left = self.facts.get(field)
        if left is None:
            return False
        if operator in ("=", "=="):
            return self.values_equal(left, right)
        if operator == "!=":
            return not self.values_equal(left, right)
        try:
            left_number, right_number = float(left), float(right)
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

    @staticmethod
    def values_equal(left, right):
        left_bool, right_bool = as_bool(left), as_bool(right)
        if left_bool is not None or right_bool is not None:
            return left_bool is not None and right_bool is not None and left_bool == right_bool
        return normalize_value(left) == normalize_value(right)


def evaluate_condition(condition, facts):
    if not clean_value(condition):
        return False
    return ConditionParser(tokenize_condition(condition), facts).parse()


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
            st.warning(f"Rule {rule_id} could not be evaluated: {error}")

    if not matched and facts.get("required_facts_missing") is True:
        fallback = rules_table[rules_table["Rule_ID"].astype(str).str.strip() == "R012"]
        if not fallback.empty:
            rule = fallback.iloc[0]
            matched.append(("R012", clean_value(rule.get("Knowledge_ID")), rule))
    return matched


def get_knowledge_record(knowledge_id):
    rows = knowledge_base[knowledge_base["Knowledge_ID"].astype(str).str.strip() == str(knowledge_id).strip()]
    return None if rows.empty else rows.iloc[0]


def display_field(record, column, label):
    if record is None or column not in record.index:
        return
    value = clean_value(record.get(column))
    if value:
        st.write(f"**{label}:** {value}")


def yes_no_unknown(label, key):
    return st.selectbox(label, ["Yes", "No", "Not Sure"], key=key)


def yn(value):
    return True if value == "Yes" else False if value == "No" else None


def build_facts(scenario, answers):
    """Convert visible scenario answers to the fact names used in Excel rules."""
    facts = {"required_facts_missing": False}

    def set_bool(name, value):
        facts[name] = yn(value) if isinstance(value, str) and value in {"Yes", "No", "Not Sure"} else value
        if facts[name] is None:
            facts["required_facts_missing"] = True

    if scenario == "Bank deposits and investment accounts":
        account = answers["account"]
        guaranteed = answers["guaranteed"]
        ret = answers["return"]
        mudarabah = answers["mudarabah"]
        is_current = account == "Current / Demand Account"
        is_term = account in {"Term Deposit", "Notice Deposit", "Savings Deposit"}
        is_investment = account == "Investment Account"
        capital = yn(guaranteed)
        fixed = ret == "Fixed / Pre-agreed Interest"
        actual = ret == "Actual Profit Share"
        mudarabah_claim = mudarabah == "Yes" and (is_investment or is_term)
        facts.update({
            "account_type": "current_account" if is_current else "term_savings" if is_term else "investment_account" if is_investment else "other",
            "deposit_type": "term" if account == "Term Deposit" else "notice" if account == "Notice Deposit" else "savings" if account == "Savings Deposit" else None,
            "bank_repayment_obligation": True if is_current else capital,
            "stipulated_interest": fixed,
            "genuine_mudarabah": bool(mudarabah_claim and actual and capital is False),
            "bank_guarantees_capital": capital,
            "claimed_mudarabah": mudarabah_claim,
            "fixed_guaranteed_return": fixed,
            "capital_guarantee_by_mudarib": bool(mudarabah_claim and capital is True),
        })
        if capital is None or mudarabah == "Not Sure" or ret == "Other / Not Sure":
            facts["required_facts_missing"] = True

    elif scenario == "Benefits and services offered by banks":
        choice = answers["benefit_case"]
        facts.update({
            "benefit_type": "administrative_service" if choice == "Administrative service without extra money" else "material" if choice == "Material benefit" else "general_promotion" if choice == "General promotion" else "deposit_withdrawal_service" if choice == "Service related to deposit or withdrawal" else "preferential_fee" if choice == "Preferential fee" else None,
            "monetary_addition": False if choice == "Administrative service without extra money" else None,
            "linked_to_loan_amount_or_duration": yn(answers.get("benefit_linked")) if choice == "Material benefit" else None,
            "offered_to_new_customers_generally": yn(answers.get("promotion_general")) if choice == "General promotion" else None,
            "not_linked_to_loan_amount_or_duration": yn(answers.get("promotion_unlinked")) if choice == "General promotion" else None,
            "service_related_to_deposit_or_withdrawal": choice == "Service related to deposit or withdrawal",
            "benefit_to_both_parties": yn(answers.get("benefit_both_parties")) if choice == "Service related to deposit or withdrawal" else None,
            "preferential_fee": choice == "Preferential fee",
            "service_unrelated_to_deposit_withdrawal": yn(answers.get("fee_unrelated")) if choice == "Preferential fee" else None,
        })
        required_value = {
            "Material benefit": answers.get("benefit_linked"),
            "General promotion": answers.get("promotion_general"),
            "Service related to deposit or withdrawal": answers.get("benefit_both_parties"),
            "Preferential fee": answers.get("fee_unrelated"),
        }.get(choice)
        if choice == "Not Sure" or required_value == "Not Sure":
            facts["required_facts_missing"] = True
        if choice == "General promotion" and answers.get("promotion_unlinked") == "Not Sure":
            facts["required_facts_missing"] = True

    elif scenario == "Debt and late payment":
        debt_status = answers["debt_status"]
        amount_case = answers["debt_amount_case"]
        facts.update({
            "debt_due": debt_status == "Debt is due",
            "extension_of_term": amount_case == "Additional amount in exchange for extending the term",
            "extra_amount_for_extension": amount_case == "Additional amount in exchange for extending the term",
            "extra_amount_for_delay": amount_case == "Additional amount because of late payment",
        })
        if debt_status == "Not Sure" or amount_case == "Not Sure":
            facts["required_facts_missing"] = True

    elif scenario == "Credit cards":
        card = answers["card_type"]
        clause = yn(answers["late_clause"])
        benefit = answers["card_benefit"]
        facts.update({
            "card_type": "unsecured_credit_card" if card == "Unsecured credit card" else "credit_card",
            "contract_has_late_interest_clause": clause,
            "interest_clause": clause,
            "benefit_type": "shariah_compliant" if benefit == "Shariah-compliant benefit" else "other",
        })
        if clause is None or card == "Not Sure" or benefit == "Not Sure":
            facts["required_facts_missing"] = True

    elif scenario == "Installment sale":
        set_bool("genuine_installment_sale", answers["genuine_sale"])
        set_bool("single_price_fixed", answers["fixed_price"])
        set_bool("late_interest_increase", answers["late_increase"])

    elif scenario == "Discounting bills or debt instruments":
        facts["debt_instrument"] = "bill_or_note"
        set_bool("discounted_for_cash", answers["discounted"])
        set_bool("discount_linked_to_time", answers["time_discount"])

    elif scenario == "Lease-to-own financing":
        facts["finance_type"] = "lease_to_own"
        set_bool("lease_and_sale_contracts_simultaneous", answers["simultaneous"])
        set_bool("lease_contract_independent", answers["independent_lease"])
        set_bool("ownership_transfer_separate_or_promise", answers["separate_transfer"])
        set_bool("owner_bears_asset_risk", answers["owner_risk"])

    elif scenario == "Tawarruq financing":
        mode = answers["tawarruq_type"]
        facts["transaction"] = "structured_tawarruq" if mode == "Structured tawarruq" else "individual_tawarruq"
        set_bool("financier_arranges_resale_or_collusion", answers["financier_resale"])
        set_bool("resale_to_unrelated_third_party", answers["unrelated_buyer"])
        set_bool("valid_ownership_and_possession", answers["ownership_possession"])
        if mode == "Not Sure":
            facts["required_facts_missing"] = True

    elif scenario == "Debt rescheduling":
        set_bool("existing_debt", answers["existing_debt"])
        facts["old_debt_amount"] = float(answers["old_amount"])
        facts["new_debt_amount"] = float(answers["new_amount"])
        set_bool("maturity_extended", answers["maturity_extended"])

    elif scenario == "Contract penalties":
        set_bool("contract_penalty", answers["penalty_exists"])
        facts["penalty_reason"] = "delay_in_payment_of_debt" if answers["penalty_reason"] == "Delay in payment of a debt" else "other" if answers["penalty_reason"] == "Other contract obligation" else None
        if facts["penalty_reason"] is None:
            facts["required_facts_missing"] = True

    return facts


# -----------------------------
# User interface
# -----------------------------
st.title("Islamic Jurisprudence Expert System")
st.subheader("Bank Transactions")
st.write("A rule-based expert system for analyzing bank transactions using documented Islamic jurisprudential resolutions.")
st.info("This system analyzes transaction facts against its knowledge base. It is an academic decision-support tool and does not issue new fatwas.")

st.header("Transaction Details")
scenario = st.selectbox(
    "Select the transaction category:",
    [
        "Bank deposits and investment accounts",
        "Benefits and services offered by banks",
        "Debt and late payment",
        "Credit cards",
        "Installment sale",
        "Discounting bills or debt instruments",
        "Lease-to-own financing",
        "Tawarruq financing",
        "Debt rescheduling",
        "Contract penalties",
    ],
)
madhhab = st.selectbox("Select a Madhhab:", ["Hanafi", "Maliki", "Shafi'i", "Hanbali"])
answers = {}

if scenario == "Bank deposits and investment accounts":
    answers["account"] = st.selectbox("What type of bank account is involved?", ["Current / Demand Account", "Term Deposit", "Notice Deposit", "Savings Deposit", "Investment Account"])
    answers["guaranteed"] = yes_no_unknown("Does the bank guarantee returning the original capital?", "deposit_guarantee")
    answers["return"] = st.selectbox("What type of return is involved?", ["Fixed / Pre-agreed Interest", "Actual Profit Share", "No Return", "Other / Not Sure"])
    answers["mudarabah"] = yes_no_unknown("Is the transaction based on a Mudarabah investment contract?", "deposit_mudarabah")

elif scenario == "Benefits and services offered by banks":
    answers["benefit_case"] = st.selectbox("Which benefit or service is involved?", ["Administrative service without extra money", "Material benefit", "General promotion", "Service related to deposit or withdrawal", "Preferential fee", "Not Sure"])
    if answers["benefit_case"] == "Material benefit":
        answers["benefit_linked"] = yes_no_unknown("Is the benefit linked to the loan amount or duration?", "benefit_linked")
    elif answers["benefit_case"] == "General promotion":
        answers["promotion_general"] = yes_no_unknown("Is the promotion generally offered to new customers?", "promotion_general")
        answers["promotion_unlinked"] = yes_no_unknown("Is it not linked to the loan amount or duration?", "promotion_unlinked")
    elif answers["benefit_case"] == "Service related to deposit or withdrawal":
        answers["benefit_both_parties"] = yes_no_unknown("Does the service benefit both parties?", "benefit_both_parties")
    elif answers["benefit_case"] == "Preferential fee":
        answers["fee_unrelated"] = yes_no_unknown("Is the service unrelated to deposit or withdrawal?", "fee_unrelated")

elif scenario == "Debt and late payment":
    answers["debt_status"] = st.selectbox("What is the status of the debt?", ["Debt is due", "Debt is not yet due", "Not Sure"])
    answers["debt_amount_case"] = st.selectbox("Why is an additional amount being charged?", ["Additional amount in exchange for extending the term", "Additional amount because of late payment", "No additional amount", "Not Sure"])

elif scenario == "Credit cards":
    answers["card_type"] = st.selectbox("What type of card is involved?", ["Unsecured credit card", "Other credit card", "Not Sure"])
    answers["late_clause"] = yes_no_unknown("Does the contract contain a late-interest clause?", "card_late_clause")
    answers["card_benefit"] = st.selectbox("What type of cardholder benefit is involved?", ["Shariah-compliant benefit", "Other benefit", "Not Sure"])

elif scenario == "Installment sale":
    answers["genuine_sale"] = yes_no_unknown("Is this a genuine sale with installments?", "installment_genuine")
    answers["fixed_price"] = yes_no_unknown("Was one final price fixed when the contract was made?", "installment_price")
    answers["late_increase"] = yes_no_unknown("Does the debt increase because of late payment?", "installment_late_increase")

elif scenario == "Discounting bills or debt instruments":
    answers["discounted"] = yes_no_unknown("Is the bill or debt instrument discounted for immediate cash?", "instrument_discounted")
    answers["time_discount"] = yes_no_unknown("Is the discount linked to the time remaining until maturity?", "instrument_time_discount")

elif scenario == "Lease-to-own financing":
    answers["simultaneous"] = yes_no_unknown("Are the lease and sale contracts concluded simultaneously as one arrangement?", "lease_simultaneous")
    answers["independent_lease"] = yes_no_unknown("Is the lease contract independent?", "lease_independent")
    answers["separate_transfer"] = yes_no_unknown("Is ownership transfer handled through a separate contract or a promise?", "lease_separate_transfer")
    answers["owner_risk"] = yes_no_unknown("Does the owner bear the risks associated with ownership of the asset?", "lease_owner_risk")

elif scenario == "Tawarruq financing":
    answers["tawarruq_type"] = st.selectbox("Which type of Tawarruq is involved?", ["Structured tawarruq", "Individual tawarruq", "Not Sure"])
    answers["financier_resale"] = yes_no_unknown("Does the financier arrange the resale or coordinate the parties?", "tawarruq_financier_resale")
    answers["unrelated_buyer"] = yes_no_unknown("Is the commodity resold to an unrelated third party?", "tawarruq_unrelated_buyer")
    answers["ownership_possession"] = yes_no_unknown("Did the customer obtain valid ownership and possession before resale?", "tawarruq_ownership")

elif scenario == "Debt rescheduling":
    answers["existing_debt"] = yes_no_unknown("Does an existing debt already exist?", "reschedule_existing_debt")
    answers["old_amount"] = st.number_input("Original debt amount", min_value=0.0, value=100.0, step=1.0, key="reschedule_old_amount")
    answers["new_amount"] = st.number_input("New debt amount", min_value=0.0, value=100.0, step=1.0, key="reschedule_new_amount")
    answers["maturity_extended"] = yes_no_unknown("Is the maturity date extended?", "reschedule_maturity")

elif scenario == "Contract penalties":
    answers["penalty_exists"] = yes_no_unknown("Does the contract impose a penalty?", "penalty_exists")
    answers["penalty_reason"] = st.selectbox("What is the reason for the penalty?", ["Delay in payment of a debt", "Other contract obligation", "Not Sure"])

if st.button("Analyze Transaction", type="primary"):
    facts = build_facts(scenario, answers)
    applied_rules = infer_rules(facts, inference_rules)

    st.header("Expert System Analysis")
    st.write(f"**Selected Madhhab:** {madhhab}")
    st.write(f"**Transaction Category:** {scenario}")
    st.write(f"**Matched Rules:** {len(applied_rules)}")
    st.divider()
    if not applied_rules:
        st.info("No specific rule in the current knowledge base matches these facts. The system cannot provide a classification for this case; further research or contract review is required.")

    for index, (rule_id, knowledge_id, rule_record) in enumerate(applied_rules, start=1):
        knowledge_record = get_knowledge_record(knowledge_id)
        st.subheader(f"Result {index}")
        st.write(f"**Applied Rule:** {rule_id}")
        display_field(rule_record, "Rule_Name", "Rule Name")
        display_field(rule_record, "IF_Condition", "Rule Condition")
        display_field(rule_record, "THEN_Result", "Rule Result")
        if knowledge_record is None:
            st.warning(f"Knowledge record {knowledge_id} was not found in the Excel Knowledge_Base sheet.")
            continue

        display_field(knowledge_record, "Fiqh_Classification_or_Ruling", "Fiqh Classification / Ruling")
        explanation = clean_value(knowledge_record.get("English_Explanation"))
        if explanation:
            st.write("**Explanation:**")
            st.write(explanation)
        arabic_summary = clean_value(knowledge_record.get("Arabic_Source_Summary"))
        if arabic_summary:
            st.write("**Arabic Source Summary:**")
            st.write(arabic_summary)
        display_field(knowledge_record, "Authority_Name", "Authority")
        display_field(knowledge_record, "Source_Title", "Source Title")
        display_field(knowledge_record, "Resolution_or_Section", "Resolution / Section")
        source_url = clean_value(knowledge_record.get("Official_Source_URL"))
        if source_url:
            urls = [url.strip() for url in source_url.split(";") if url.strip()]
            links = " | ".join(f"[Open Source {i + 1}]({url})" for i, url in enumerate(urls))
            st.markdown(f"**Source Link:** {links}")
        display_field(knowledge_record, "Evidence_Status", "Evidence Status")
        attribution_note = clean_value(knowledge_record.get("Madhhab_Attribution_Note"))
        if attribution_note:
            st.caption(attribution_note)
        st.divider()

    st.warning(
        "The selected Madhhab is recorded for academic research context. "
        "Contemporary collective resolutions are not automatically attributed "
        "to a specific Madhhab. The displayed ruling depends on the source and "
        "evidence recorded in the knowledge base."
    )
    st.caption("The system provides rule-based analysis of documented rulings. It does not replace qualified scholars or issue independent fatwas.")

st.divider()
st.caption("Artificial Intelligence Small Project | Rule-Based Islamic Jurisprudence Expert System")
