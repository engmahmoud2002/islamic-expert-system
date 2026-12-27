
KNOWLEDGE_BASE = {
    "Bank Interest": {
        "Hanafi": {
            "ruling": "Prohibited (Haram)",
            "explanation": "A bank deposit that guarantees the principal and pays a pre-agreed interest is classified as a usurious loan.",
            "arabic_fatwa": "الودائع التي تدفع لها فوائد هي قروض ربوية محرمة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "This is a contemporary collective resolution, not an individual ruling attributed specifically to the Hanafi school."
        },
        "Maliki": {
            "ruling": "Prohibited (Haram)",
            "explanation": "A guaranteed bank deposit with a stipulated interest return is classified as a usurious loan.",
            "arabic_fatwa": "الودائع التي تدفع لها فوائد هي قروض ربوية محرمة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "This is a contemporary collective resolution, not an individual ruling attributed specifically to the Maliki school."
        },
        "Shafi'i": {
            "ruling": "Prohibited (Haram)",
            "explanation": "A guaranteed bank deposit with a stipulated interest return is classified as a usurious loan.",
            "arabic_fatwa": "الودائع التي تدفع لها فوائد هي قروض ربوية محرمة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "This is a contemporary collective resolution, not an individual ruling attributed specifically to the Shafi'i school."
        },
        "Hanbali": {
            "ruling": "Prohibited (Haram)",
            "explanation": "A guaranteed bank deposit with a stipulated interest return is classified as a usurious loan.",
            "arabic_fatwa": "الودائع التي تدفع لها فوائد هي قروض ربوية محرمة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "This is a contemporary collective resolution, not an individual ruling attributed specifically to the Hanbali school."
        }
    },

    "Bank Deposits": {
        "Hanafi": {
            "ruling": "Depends on the deposit contract",
            "explanation": "A current account is treated as a loan to the bank. An interest-bearing deposit is prohibited. A genuine Sharia-compliant profit-sharing investment account is treated as Mudarabah.",
            "arabic_fatwa": "الحساب الجاري قرض بالمنظور الفقهي، والوديعة التي تدفع لها فوائد قرض ربوي محرم، وحساب الاستثمار القائم على حصة من الربح رأس مال مضاربة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "The resolution is collective and contemporary; it is not presented as a separate Hanafi fatwa."
        },
        "Maliki": {
            "ruling": "Depends on the deposit contract",
            "explanation": "A current account is treated as a loan to the bank. An interest-bearing deposit is prohibited. A genuine Sharia-compliant profit-sharing investment account is treated as Mudarabah.",
            "arabic_fatwa": "الحساب الجاري قرض بالمنظور الفقهي، والوديعة التي تدفع لها فوائد قرض ربوي محرم، وحساب الاستثمار القائم على حصة من الربح رأس مال مضاربة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "The resolution is collective and contemporary; it is not presented as a separate Maliki fatwa."
        },
        "Shafi'i": {
            "ruling": "Depends on the deposit contract",
            "explanation": "A current account is treated as a loan to the bank. An interest-bearing deposit is prohibited. A genuine Sharia-compliant profit-sharing investment account is treated as Mudarabah.",
            "arabic_fatwa": "الحساب الجاري قرض بالمنظور الفقهي، والوديعة التي تدفع لها فوائد قرض ربوي محرم، وحساب الاستثمار القائم على حصة من الربح رأس مال مضاربة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "The resolution is collective and contemporary; it is not presented as a separate Shafi'i fatwa."
        },
        "Hanbali": {
            "ruling": "Depends on the deposit contract",
            "explanation": "A current account is treated as a loan to the bank. An interest-bearing deposit is prohibited. A genuine Sharia-compliant profit-sharing investment account is treated as Mudarabah.",
            "arabic_fatwa": "الحساب الجاري قرض بالمنظور الفقهي، والوديعة التي تدفع لها فوائد قرض ربوي محرم، وحساب الاستثمار القائم على حصة من الربح رأس مال مضاربة.",
            "source": "International Islamic Fiqh Academy, Resolution 86 (3/9), 1995",
            "source_url": "https://iifa-aifi.org/1992.html",
            "source_type": "Contemporary collective ruling",
            "madhhab_note": "The resolution is collective and contemporary; it is not presented as a separate Hanbali fatwa."
        }
    }
}


def get_ruling(issue, madhhab):
    issue_data = KNOWLEDGE_BASE.get(issue)

    if issue_data is None:
        return None

    return issue_data.get(madhhab)
