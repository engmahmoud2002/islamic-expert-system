
import streamlit as st
from knowledge_base import get_ruling

st.set_page_config(
    page_title="Islamic Expert System",
    page_icon="📚",
    layout="centered"
)

st.title("Islamic Jurisprudence Expert System")
st.subheader("Bank Transactions")

st.write(
    "An expert system for analyzing Islamic "
    "jurisprudential rulings according to the "
    "four Islamic schools of thought."
)

st.divider()

issue = st.selectbox(
    "Select an Issue:",
    [
        "Bank Interest",
        "Bank Deposits"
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

if st.button("Show Ruling"):

    result = get_ruling(issue, madhhab)

    if result:

        st.success("Ruling: " + result["ruling"])

        st.subheader("Explanation")
        st.write(result["explanation"])

        st.subheader("Arabic Fatwa")
        st.write(result["arabic_fatwa"])

        st.subheader("Reference")
        st.write(result["source"])

        st.markdown(
            f"[View Source]({result['source_url']})"
        )

        st.warning(result["madhhab_note"])

    else:
        st.error("No verified ruling found.")

st.divider()

st.caption("AI 101 - Artificial Intelligence Project")

st.caption(
    "This system analyzes existing jurisprudential "
    "rulings and does not issue new fatwas."
)
