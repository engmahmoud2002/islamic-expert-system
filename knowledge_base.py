import pandas as pd
from pathlib import Path

EXCEL_FILE = Path(__file__).parent / "database1.xlsx"


def load_knowledge_base():
    if not EXCEL_FILE.exists():
        return pd.DataFrame()

    try:
        sheets = pd.read_excel(
            EXCEL_FILE,
            sheet_name=None
        )

        if "Knowledge_Base" in sheets:
            return sheets["Knowledge_Base"]

        for sheet in sheets.values():
            if not sheet.empty:
                return sheet

        return pd.DataFrame()

    except Exception:
        return pd.DataFrame()


def get_ruling(issue, madhhab):
    data = load_knowledge_base()

    if data.empty:
        return None

    data.columns = [
        str(column).strip().lower()
        for column in data.columns
    ]

    topic_columns = [
        column for column in data.columns
        if any(word in column for word in [
            "topic", "issue", "scenario", "subject"
        ])
    ]

    if not topic_columns:
        return None

    keywords = {
        "Bank Interest": ["interest", "bank interest", "فائدة"],
        "Bank Deposits": ["deposit", "deposits", "وديعة"],
    }

    search_words = keywords.get(issue, [issue.lower()])

    for _, row in data.iterrows():
        row_text = " ".join(
            str(row[column]).lower()
            for column in topic_columns
        )

        if any(word.lower() in row_text for word in search_words):
            return {
                "ruling": row.get("ruling", row.get("classification", "See record")),
                "explanation": row.get("english_explanation", row.get("explanation", "")),
                "arabic_fatwa": row.get("arabic_summary", row.get("arabic_ruling", "")),
                "source": row.get("source_name", row.get("source", "")),
                "source_url": row.get("official_url", ""),
                "madhhab_note": row.get("madhhab_attribution_note", "Collective contemporary ruling; not a separate madhhab fatwa.")
            }

    return None