import re

def redact_email(text: str) -> str:
    """Mask emails: john.doe@company.com -> j***@company.com"""
    def mask(match):
        email = match.group(0)
        local, domain = email.split("@")
        masked_local = local[0] + "***"
        return f"{masked_local}@{domain}"

    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.sub(pattern, mask, text)


def redact_phone(text: str) -> str:
    """Mask phone numbers: 555-123-4567 -> 555-***-4567"""
    def mask(match):
        phone = match.group(0)
        digits_only = re.sub(r'\D', '', phone)
        if len(digits_only) >= 7:
            return phone[:4] + "***" + phone[-4:]
        return "***"

    pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    return re.sub(pattern, mask, text)


def redact_pii(text: str, authorized: bool = False) -> str:
    """
    Redact PII from text unless user is authorized.
    Returns the original text if authorized=True.
    """
    if authorized:
        return text

    text = redact_email(text)
    text = redact_phone(text)
    return text


def contains_pii(text: str) -> bool:
    """Check if text contains email or phone patterns."""
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    return bool(re.search(email_pattern, text)) or bool(re.search(phone_pattern, text))