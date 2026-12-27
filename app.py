
import streamlit as st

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
        "Islamic Banking",
        "Bank Loans",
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
    st.info(
        "The knowledge base is being prepared. "
        "Verified rulings and references will "
        "be added in the next stage."
    )

st.divider()

st.caption(
    "AI 101 - Artificial Intelligence Project"
)

st.caption(
    "This system analyzes existing jurisprudential "
    "rulings and does not issue new fatwas."
)
