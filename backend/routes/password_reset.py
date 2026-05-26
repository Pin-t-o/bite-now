from datetime import timedelta
import logging
import uuid

from flask import Blueprint, current_app, request, jsonify

from models import db, User, PasswordResetToken, utc_now, normalize_dt
from utils.validators import normalize_email, validate_password_strength


password_bp = Blueprint("password", __name__)
logger = logging.getLogger(__name__)


@password_bp.route("/forgot", methods=["POST"])
def forgot_password():
    data = request.get_json() or {}
    email = normalize_email(data.get("email"))
    neutral_message = "Si el correo existe, recibirás instrucciones"

    if not email:
        return jsonify({"message": neutral_message}), 200

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": neutral_message}), 200

    try:
        token = uuid.uuid4().hex + uuid.uuid4().hex[:16]
        expires_at = utc_now() + timedelta(minutes=current_app.config["PASSWORD_RESET_MINUTES"])
        reset_token = PasswordResetToken(user_id=user.id, token=token, expires_at=expires_at)
        db.session.add(reset_token)
        db.session.commit()

        reset_link = f"{current_app.config['FRONTEND_URL']}/reset-password.html?token={token}"
        print("\n================ PASSWORD RESET LINK ================")
        print(f"Correo: {email}")
        print(f"Enlace: {reset_link}")
        print("=====================================================\n")

        return jsonify({"message": neutral_message, "dev_reset_link": reset_link}), 200
    except Exception as exc:
        db.session.rollback()
        logger.exception("Password email service failed: %s", exc)
        return jsonify({"error": "No pudimos procesar la solicitud. Intenta nuevamente."}), 500


@password_bp.route("/reset", methods=["POST"])
def reset_password():
    data = request.get_json() or {}
    token = str(data.get("token") or "").strip()
    new_password = str(data.get("password") or "")

    reset_token = PasswordResetToken.query.filter_by(token=token).first()
    if not reset_token:
        return jsonify({"error": "El enlace no es válido. Solicita uno nuevo."}), 400

    if reset_token.used:
        return jsonify({"error": "Este enlace ya fue utilizado."}), 400

    if normalize_dt(reset_token.expires_at) <= utc_now():
        return jsonify({"error": "El enlace expiró. Solicita uno nuevo."}), 400

    password_errors = validate_password_strength(new_password)
    if password_errors:
        return jsonify({"error": "Contraseña inválida", "fields": {"password": password_errors}}), 400

    try:
        reset_token.user.set_password(new_password)
        reset_token.used = True
        db.session.commit()
        return jsonify({"message": "Contraseña actualizada correctamente"}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"error": "No pudimos actualizar la contraseña. Intenta nuevamente."}), 500
