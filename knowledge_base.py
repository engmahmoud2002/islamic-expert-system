
import pandas as pd
from pathlib import Path
import re

EXCEL_FILE = Path(__file__).parent / "database1.xlsx"


def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_column(name):
    name = str(name).strip().lower()
    name = re.sub(r"[^a-z0-9\u0600-\u06ff]+", "_", name)
    return name.strip("_")


def load_knowledge_base():
    if not EXCEL_FILE.exists():
        return pd.DataFrame()

    try:
        sheets = pd.read_excel(EXCEL_FILE, sheet_name=None)

        if "Knowledge_Base" in sheets:
            data = sheets["Knowledge_Base"]
        else:
            data = next(
                (sheet for sheet in sheets.values() if not sheet.empty),
                pd.DataFrame()
            )

        data.columns = [normalize_column(c) for c in data.columns]
        return data

    except Exception as error:
        print("Excel loading error:", error)
        return pd.DataFrame()


def find_column(data, candidates):
    for candidate in candidates:
        candidate = normalize_column(candidate)

        if candidate in data.columns:
            return candidate

    for column in data.columns:
        if any(normalize_column(c) in column for c in candidates):
            return column

    return None


def get_ruling(issue, madhhab):
    data = load_knowledge_base()

    if data.empty:
        return None

    topic_col = find_column(data, [
        "topic", "issue", "scenario", "subject",
        "transaction", "title", "الموضوع", "الحالة"
    ])

    ruling_col = find_column(data, [
        "classification_ruling", "classification",
        "ruling", "result", "decision",
        "حكم", "التصنيف"
    ])

    explanation_col = find_column(data, [
        "english_explanation", "explanation",
        "description", "reason", "التفسير", "التعليل"
    ])

    arabic_col = find_column(data, [
        "arabic_summary", "arabic_ruling",
        "arabic_fatwa", "summary",
        "الملخص_العربي", "الحكم_العربي"
    ])

    source_col = find_column(data, [
        "source_name", "authority_name",
        "source", "reference", "المصدر"
    ])

    url_col = find_column(data, [
        "official_url", "source_url", "url", "الرابط"
    ])

    authority_col = find_column(data, [
        "authority_type", "authority",
        "body_type", "نوع_المرجع"
    ])

    madhhab_col = find_column(data, [
        "madhhab", "school", "المذهب"
    ])

    note_col = find_column(data, [
        "madhhab_attribution_note",
        "attribution_note", "ملاحظة_المذهب"
    ])

    topic_keywords = {
        "Bank Interest": [
            "bank interest", "interest", "ribawi loan",
            "فائدة البنك", "الفائدة البنكية", "الربا"
        ],
        "Bank Deposits": [
            "bank deposit", "deposits", "savings account",
            "وديعة", "الودائع", "حساب التوفير"
        ],
        "Islamic Banking": [
            "islamic banking", "islamic bank",
            "البنوك الإسلامية", "المصرف الإسلامي"
        ],
        "Bank Loans": [
            "bank loan", "loans", "loan",
            "القرض البنكي", "القروض"
        ]
    }

    keywords = topic_keywords.get(issue, [issue.lower()])
    matches = []

    for _, row in data.iterrows():
        topic_text = clean_text(row.get(topic_col, "")) if topic_col else ""

        if not topic_text:
            continue

        searchable_text = topic_text.lower()

        if any(keyword.lower() in searchable_text for keyword in keywords):
            matches.append(row)

    if not matches:
        return None

    # Prefer a madhhab-specific record only if it is explicitly documented.
    selected = None

    if madhhab_col:
        for row in matches:
            row_madhhab = clean_text(row.get(madhhab_col, "")).lower()

            if row_madhhab and madhhab.lower() in row_madhhab:
                selected = row
                break

    # Otherwise use the contemporary collective ruling,
    # without falsely attributing it to the selected madhhab.
    if selected is None:
        selected = matches[0]

    ruling = clean_text(selected.get(ruling_col, "")) if ruling_col else ""
    explanation = clean_text(selected.get(explanation_col, "")) if explanation_col else ""
    arabic_fatwa = clean_text(selected.get(arabic_col, "")) if arabic_col else ""
    source = clean_text(selected.get(source_col, "")) if source_col else ""
    source_url = clean_text(selected.get(url_col, "")) if url_col else ""
    authority = clean_text(selected.get(authority_col, "")) if authority_col else ""
    madhhab_note = clean_text(selected.get(note_col, "")) if note_col else ""

    if not ruling:
        ruling = "Ruling not specified in the knowledge base"

    if not madhhab_note:
        if authority:
            madhhab_note = (
                f"Reference type: {authority}. "
                "This record is not automatically a madhhab-specific fatwa."
            )
        else:
            madhhab_note = (
                "The source attribution to the selected madhhab "
                "has not been independently verified."
            )

    return {
        "ruling": ruling,
        "explanation": explanation,
        "arabic_fatwa": arabic_fatwa,
        "source": source,
        "source_url": source_url,
        "madhhab_note": madhhab_note
    }
