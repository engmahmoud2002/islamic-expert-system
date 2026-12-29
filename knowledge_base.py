
import pandas as pd
from pathlib import Path
import re

EXCEL_FILE = Path(__file__).parent / "database1.xlsx"


# -----------------------------
# Text utilities
# -----------------------------

def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_column(name):
    name = str(name).strip().lower()
    name = re.sub(r"[^a-z0-9\u0600-\u06ff]+", "_", name)
    return name.strip("_")


def normalize_text(value):
    value = clean_text(value).lower()
    value = re.sub(r"[\u064B-\u065F\u0670]", "", value)
    value = value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    value = re.sub(r"\s+", " ", value)
    return value


# -----------------------------
# Load Excel knowledge base
# -----------------------------

def load_knowledge_base():
    if not EXCEL_FILE.exists():
        print("Knowledge base Excel file not found:", EXCEL_FILE)
        return pd.DataFrame()

    try:
        sheets = pd.read_excel(
            EXCEL_FILE,
            sheet_name=None,
            engine="openpyxl"
        )

        if "Knowledge_Base" in sheets:
            data = sheets["Knowledge_Base"]
        else:
            data = next(
                (sheet for sheet in sheets.values() if not sheet.empty),
                pd.DataFrame()
            )

        if data.empty:
            return pd.DataFrame()

        data.columns = [
            normalize_column(column)
            for column in data.columns
        ]

        return data

    except Exception as error:
        print("Excel loading error:", error)
        return pd.DataFrame()


# -----------------------------
# Find columns by possible names
# -----------------------------

def find_column(data, candidates):
    normalized_candidates = [
        normalize_column(candidate)
        for candidate in candidates
    ]

    for candidate in normalized_candidates:
        if candidate in data.columns:
            return candidate

    for column in data.columns:
        for candidate in normalized_candidates:
            if candidate in column:
                return column

    return None


# -----------------------------
# Issue keyword dictionary
# -----------------------------

ISSUE_KEYWORDS = {
    "Bank Interest": [
        "bank interest",
        "interest",
        "banking interest",
        "interest on deposits",
        "interest-bearing",
        "interest paying",
        "usurious loan",
        "ribawi loan",
        "riba",
        "ribā",
        "فائدة البنك",
        "الفائدة البنكية",
        "الفائدة",
        "الربا",
        "ربوي"
    ],

    "Bank Deposits": [
        "bank deposit",
        "bank deposits",
        "demand deposit",
        "current account",
        "savings account",
        "وديعة",
        "الودائع",
        "الحسابات الجارية",
        "حساب التوفير"
    ],

    "Islamic Banking": [
        "islamic banking",
        "islamic bank",
        "sharia bank",
        "islamic finance",
        "البنوك الإسلامية",
        "المصرف الإسلامي",
        "التمويل الإسلامي"
    ],

    "Bank Loans": [
        "bank loan",
        "bank loans",
        "interest-bearing loan",
        "loan with interest",
        "القرض البنكي",
        "القروض البنكية",
        "قرض بفائدة"
    ]
}


# -----------------------------
# Search knowledge base
# -----------------------------

def get_ruling(issue, madhhab):
    data = load_knowledge_base()

    if data.empty:
        return None

    topic_col = find_column(data, [
        "topic",
        "issue",
        "scenario",
        "subject",
        "transaction",
        "title",
        "topic_name",
        "الموضوع",
        "الحالة"
    ])

    ruling_col = find_column(data, [
        "classification_ruling",
        "classification",
        "ruling",
        "result",
        "decision",
        "الحكم",
        "التصنيف"
    ])

    explanation_col = find_column(data, [
        "english_explanation",
        "explanation",
        "description",
        "reason",
        "التفسير",
        "التعليل"
    ])

    arabic_col = find_column(data, [
        "arabic_summary",
        "arabic_ruling",
        "arabic_fatwa",
        "summary",
        "الملخص_العربي",
        "الحكم_العربي"
    ])

    source_col = find_column(data, [
        "source_name",
        "authority_name",
        "source",
        "reference",
        "المصدر"
    ])

    url_col = find_column(data, [
        "official_url",
        "source_url",
        "url",
        "الرابط"
    ])

    authority_col = find_column(data, [
        "authority_type",
        "authority",
        "body_type",
        "نوع_المرجع"
    ])

    madhhab_col = find_column(data, [
        "madhhab",
        "school",
        "fiqh_school",
        "المذهب"
    ])

    note_col = find_column(data, [
        "madhhab_attribution_note",
        "attribution_note",
        "madhhab_note",
        "ملاحظة_المذهب"
    ])

    keywords = ISSUE_KEYWORDS.get(
        issue,
        [normalize_text(issue)]
    )

    keywords = [
        normalize_text(keyword)
        for keyword in keywords
    ]

    matches = []

    # Search all text columns, not only the topic column.
    for _, row in data.iterrows():

        topic_text = (
            clean_text(row.get(topic_col, ""))
            if topic_col else ""
        )

        all_text = " ".join(
            clean_text(value)
            for value in row.values
        )

        normalized_topic = normalize_text(topic_text)
        normalized_all = normalize_text(all_text)

        # Prefer records that mention the issue in the topic.
        topic_match = any(
            keyword in normalized_topic
            for keyword in keywords
        )

        # Allow broader matching across the record.
        full_match = any(
            keyword in normalized_all
            for keyword in keywords
        )

        if topic_match:
            matches.append((2, row))

        elif full_match:
            matches.append((1, row))

    if not matches:
        return None

    # Sort topic-specific matches before broader matches.
    matches.sort(
        key=lambda item: item[0],
        reverse=True
    )

    selected = matches[0][1]

    # Use a madhhab-specific record only if it is explicitly
    # labeled and documented in the knowledge base.
    madhhab_match = None

    if madhhab_col:
        for _, row in matches:
            row_madhhab = normalize_text(
                row.get(madhhab_col, "")
            )

            if row_madhhab and normalize_text(madhhab) in row_madhhab:
                madhhab_match = row
                break

    if madhhab_match is not None:
        selected = madhhab_match

    ruling = (
        clean_text(selected.get(ruling_col, ""))
        if ruling_col else ""
    )

    explanation = (
        clean_text(selected.get(explanation_col, ""))
        if explanation_col else ""
    )

    arabic_fatwa = (
        clean_text(selected.get(arabic_col, ""))
        if arabic_col else ""
    )

    source = (
        clean_text(selected.get(source_col, ""))
        if source_col else ""
    )

    source_url = (
        clean_text(selected.get(url_col, ""))
        if url_col else ""
    )

    authority = (
        clean_text(selected.get(authority_col, ""))
        if authority_col else ""
    )

    madhhab_note = (
        clean_text(selected.get(note_col, ""))
        if note_col else ""
    )

    if not ruling:
        ruling = "Ruling not specified in the knowledge base"

    if not explanation:
        explanation = (
            "No detailed explanation is available "
            "in the selected knowledge-base record."
        )

    if not arabic_fatwa:
        arabic_fatwa = (
            "لا يتوفر ملخص عربي لهذا السجل في قاعدة المعرفة."
        )

    if not source:
        source = "Source not specified in the knowledge base"

    if not madhhab_note:

        if madhhab_match is not None:
            madhhab_note = (
                "This record is explicitly labeled for the selected "
                "madhhab. Verify the original source before presenting "
                "it as an authoritative madhhab ruling."
            )

        elif authority:
            madhhab_note = (
                f"Reference type: {authority}. "
                "This is not automatically a separate ruling "
                "for the selected madhhab."
            )

        else:
            madhhab_note = (
                "The attribution of this ruling to the selected "
                "madhhab has not been verified."
            )

    return {
        "ruling": ruling,
        "explanation": explanation,
        "arabic_fatwa": arabic_fatwa,
        "source": source,
        "source_url": source_url,
        "madhhab_note": madhhab_note
    }
