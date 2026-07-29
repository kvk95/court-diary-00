# app\whatsapp\ui\formatter.py

def title(text):
    return f"━━━━━━━━━━━━━━━━━━\n{text}\n━━━━━━━━━━━━━━━━━━"


def case_header(case):
    return (
        f"{title('📁 CASE')}\n\n"
        f"{case.case_number}\n"
        f"{case.petitioner} vs {case.respondent}"
    )


def success(message):
    return (
        f"✅ {message}"
    )