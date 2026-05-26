import re
from email_validator import validate_email, EmailNotValidError


PASSWORD_MIN_LENGTH = 8


def is_blank(value):
    return value is None or str(value).strip() == ""


def normalize_email(email):
    return str(email or "").strip().lower()


def validate_email_format(email):
    try:
        validate_email(email, check_deliverability=False)
        return None
    except EmailNotValidError:
        return "Formato de correo inválido"


def validate_password_strength(password):
    errors = []
    if len(password or "") < PASSWORD_MIN_LENGTH:
        errors.append("La contraseña debe tener al menos 8 caracteres")
    if not re.search(r"[A-ZÁÉÍÓÚÑ]", password or ""):
        errors.append("La contraseña debe incluir al menos una letra mayúscula")
    if not re.search(r"\d", password or ""):
        errors.append("La contraseña debe incluir al menos un número")
    return errors


def validate_required_fields(data, fields):
    errors = {}
    for field in fields:
        if is_blank(data.get(field)):
            errors[field] = "Campo obligatorio"
    return errors
