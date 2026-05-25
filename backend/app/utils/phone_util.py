# app/utils/phone_util.py
def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    
    # Clean up Meta prefixes & formatting
    clean = phone.replace("whatsapp:", "").replace("+", "").replace("-", "").replace(" ", "").strip()
    
    # Indian number logic
    if clean.startswith("91") and len(clean) == 12:
        return f"+91{clean[2:]}"  # Standardizes to +919840186755
    elif len(clean) == 10:
        return f"+91{clean}"       # Standardizes to +919001234567
    return clean  # Fallback