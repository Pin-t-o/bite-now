from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError

from models import db, User, RestaurantProfile, Role
from utils.decorators import current_user_required, role_required
from utils.validators import normalize_email, validate_email_format, validate_password_strength


restaurants_bp = Blueprint("restaurants", __name__)


@restaurants_bp.route("/", methods=["GET"])
def list_restaurants():
    restaurants = RestaurantProfile.query.all()
    return jsonify({"restaurants": [restaurant.to_dict(include_user=False) for restaurant in restaurants]}), 200


@restaurants_bp.route("/<int:restaurant_id>", methods=["GET"])
def get_restaurant(restaurant_id):
    restaurant = RestaurantProfile.query.get_or_404(restaurant_id)
    return jsonify({"restaurant": restaurant.to_dict(include_user=False)}), 200


@restaurants_bp.route("/", methods=["POST"])
@role_required(Role.ADMIN)
def create_restaurant_account():
    data = request.get_json() or {}
    required = ["full_name", "email", "password", "restaurant_name", "address", "latitude", "longitude"]
    errors = {field: "Campo obligatorio" for field in required if str(data.get(field) or "").strip() == ""}

    email = normalize_email(data.get("email"))
    email_error = validate_email_format(email) if email else "Formato de correo inválido"
    if email_error:
        errors["email"] = email_error
    password_errors = validate_password_strength(str(data.get("password") or ""))
    if password_errors:
        errors["password"] = password_errors

    if errors:
        return jsonify({"error": "Datos inválidos", "fields": errors}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "El correo ya está registrado"}), 409

    try:
        user = User(
            full_name=str(data.get("full_name")).strip(),
            age=None,
            email=email,
            role=Role.RESTAURANT,
            is_active=True,
        )
        user.set_password(str(data.get("password")))
        db.session.add(user)
        db.session.flush()

        restaurant = RestaurantProfile(
            user_id=user.id,
            restaurant_name=str(data.get("restaurant_name")).strip(),
            description=str(data.get("description") or "").strip() or None,
            address=str(data.get("address")).strip(),
            latitude=float(data.get("latitude")),
            longitude=float(data.get("longitude")),
            phone=str(data.get("phone") or "").strip() or None,
            image_url=str(data.get("image_url") or "").strip() or None,
        )
        db.session.add(restaurant)
        db.session.commit()
        return jsonify({"message": "Cuenta de restaurante creada", "user": user.to_dict(), "restaurant": restaurant.to_dict(include_user=False)}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "El correo ya está registrado"}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "No pudimos crear el restaurante"}), 500
