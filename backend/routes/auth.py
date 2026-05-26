from datetime import timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError

from models import db, User, Role, utc_now
from utils.validators import (
    normalize_email,
    validate_email_format,
    validate_password_strength,
    validate_required_fields,
)


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    try:
        data = request.get_json() or {}
        errors = validate_required_fields(data, ["full_name", "age", "email", "password"])

        email = normalize_email(data.get("email"))
        password = str(data.get("password") or "")
        full_name = str(data.get("full_name") or "").strip()
        role = str(data.get("role") or Role.CONSUMER).strip().lower()

        if role != Role.CONSUMER:
            errors["role"] = "El registro público solo permite crear usuarios consumidores"

        if email and validate_email_format(email):
            errors["email"] = "Formato de correo inválido"

        try:
            age = int(data.get("age"))
            if age <= 15:
                errors["age"] = "Debes tener al menos 15 años"
        except (TypeError, ValueError):
            errors["age"] = "La edad debe ser un número válido"
            age = None

        password_errors = validate_password_strength(password)
        if password_errors:
            errors["password"] = password_errors

        if errors:
            return jsonify({"error": "Datos inválidos", "fields": errors}), 400

        if User.query.filter_by(email=email).first():
            return jsonify({"error": "El correo ya está registrado"}), 409

        user = User(full_name=full_name, age=age, email=email, role=Role.CONSUMER, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        return jsonify({"message": "Cuenta creada exitosamente", "user": user.to_dict()}), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "El correo ya está registrado"}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Ocurrió un error al crear la cuenta. Intenta nuevamente."}), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = normalize_email(data.get("email"))
    password = str(data.get("password") or "").strip()

    if not email or not password:
        return jsonify({"error": "Correo y contraseña son obligatorios"}), 400

    user = User.query.filter_by(email=email).first()

    if not user:
        return jsonify({"error": "Credenciales incorrectas"}), 401

    if user.is_temporarily_locked():
        return jsonify({"error": "Credenciales incorrectas"}), 403

    if not user.is_active:
        return jsonify({"error": "Credenciales incorrectas"}), 403

    if not user.check_password(password):
        user.register_failed_attempt()
        db.session.commit()
        return jsonify({"error": "Credenciales incorrectas"}), 401

    user.reset_failed_attempts()
    db.session.commit()

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify({"message": "Login exitoso", "token": token, "user": user.to_dict()}), 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or not user.is_active:
        return jsonify({"error": "No autorizado"}), 401
    return jsonify({"user": user.to_dict()}), 200
