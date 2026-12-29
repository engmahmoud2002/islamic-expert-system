
import streamlit as st

st.set_page_config(
    page_title="Islamic Jurisprudence Expert System",
    page_icon="📚",
    layout="centered"
)

st.title("Islamic Jurisprudence Expert System")
st.subheader("Bank Transactions")

st.write(
    "A rule-based expert system for analyzing "
    "bank transactions using documented Islamic "
    "jurisprudential resolutions."
)

st.divider()

issue = st.selectbox(
    "Select a Transaction:",
    [
        "Bank Deposits",
        "Bank Interest"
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

st.info(
    "The selected school is recorded for research context. "
    "Contemporary Academy resolutions are not automatically "
    "attributed to a specific madhhab."
)

st.subheader("Transaction Details")

deposit_type = st.selectbox(
    "What type of bank account is involved?",
    [
        "Current / Demand Account",
        "Fixed or Savings Deposit",
        "Investment Profit-Sharing Account",
        "Other / Not Sure"
    ]
)

principal_guaranteed = st.radio(
    "Does the bank guarantee returning the original capital?",
    [
        "Yes",
        "No",
        "Not Sure"
    ]
)

return_type = st.radio(
    "How is the return determined?",
    [
        "Fixed or pre-agreed interest",
        "Share of actual investment profit",
        "No return",
        "Not Sure"
    ]
)

st.divider()


def infer_ruling(
    deposit_type,
    principal_guaranteed,
    return_type
):
    # Rule 1:
    # Current / demand accounts are classified as loans
    # in IIFA Resolution 86 (3/9), 1995.

    if deposit_type == "Current / Demand Account":

        if return_type == "Fixed or pre-agreed interest":
            return {
                "result": "Prohibited interest-bearing loan",
                "arabic": "الحساب الجاري قرض، وإذا اشترطت عليه فائدة محددة فهو قرض ربوي محرم.",
                "explanation": (
                    "The Academy classifies current accounts as loans. "
                    "A stipulated interest return on such a loan is prohibited."
                ),
                "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
                "url": "https://iifa-aifi.org/en/1992.html",
                "rule": "IF current account AND stipulated interest THEN prohibited interest-bearing loan."
            }

        return {
            "result": "Classified as Qard (Loan)",
            "arabic": "الحساب الجاري يُعد قرضًا من المنظور الفقهي؛ لأن المصرف ملتزم برد المال عند الطلب.",
            "explanation": (
                "The Academy classifies current/demand accounts as loans "
                "because the bank must return the funds on demand."
            ),
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "url": "https://iifa-aifi.org/en/1992.html",
            "rule": "IF current/demand account THEN classify as Qard."
        }

    # Rule 2:
    # Interest-paying deposits are prohibited usurious loans.

    if return_type == "Fixed or pre-agreed interest":

        return {
            "result": "Prohibited interest-bearing loan",
            "arabic": "الوديعة التي تشترط فائدة محددة تُعد قرضًا ربويًا محرمًا.",
            "explanation": (
                "The Academy considers interest-paying deposits "
                "to be prohibited usurious loans."
            ),
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "url": "https://iifa-aifi.org/en/1992.html",
            "rule": "IF deposit AND stipulated interest THEN prohibited usurious loan."
        }

    # Rule 3:
    # Genuine profit-sharing investment accounts are Mudarabah
    # when the contractual conditions are met.

    if deposit_type == "Investment Profit-Sharing Account":

        if (
            return_type == "Share of actual investment profit"
            and principal_guaranteed == "No"
        ):
            return {
                "result": "Potential Sharia-Compliant Mudarabah",
                "arabic": "حساب الاستثمار القائم على المشاركة في الربح قد يكون مضاربة صحيحة إذا تحققت شروطها ولم يُضمن رأس المال.",
                "explanation": (
                    "The Academy treats genuine profit-sharing investment "
                    "accounts as Mudarabah, provided the contract meets "
                    "the relevant conditions and the capital is not guaranteed."
                ),
                "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
                "url": "https://iifa-aifi.org/en/1992.html",
                "rule": "IF investment account AND actual profit-sharing AND no capital guarantee THEN review as Mudarabah."
            }

        return {
            "result": "Requires Contract Review",
            "arabic": "هذه المعاملة تحتاج إلى مراجعة عقد الاستثمار وشروطه قبل تصنيفها.",
            "explanation": (
                "The available information is insufficient to confirm "
                "a valid Mudarabah contract. Contract details must be reviewed."
            ),
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "url": "https://iifa-aifi.org/en/1992.html",
            "rule": "IF investment contract conditions are unclear THEN require further review."
        }

    # Rule 4:
    # Incomplete information should not produce a fabricated ruling.

    return {
        "result": "Insufficient Information",
        "arabic": "المعلومات المدخلة لا تكفي لتحديد الحكم، ويلزم فحص تفاصيل المعاملة.",
        "explanation": (
            "The system cannot classify this transaction reliably "
            "without additional contractual information."
        ),
        "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
        "url": "https://iifa-aifi.org/en/1992.html",
        "rule": "IF transaction facts are insufficient THEN request further review."
    }


if st.button("Analyze Transaction"):

    result = infer_ruling(
        deposit_type,
        principal_guaranteed,
        return_type
    )

    st.success("System Result: " + result["result"])

    st.subheader("Arabic Explanation")
    st.write(result["arabic"])

    st.subheader("English Explanation")
    st.write(result["explanation"])

    st.subheader("Applied IF-THEN Rule")
    st.code(result["rule"])

    st.subheader("Reference")
    st.write(result["source"])

    st.markdown(
        f"[View Official Source]({result['url']})"
    )

    st.warning(
        "This result is based on a contemporary collective resolution "
        "and is not a separate madhhab-specific fatwa. "
        "The system analyzes documented cases and does not issue new fatwas."
    )

st.divider()

st.caption("AI 101 - Artificial Intelligence Project")
st.caption(
    "Rule-Based Expert System | "
    "Islamic Jurisprudence of Bank Transactions"
)
