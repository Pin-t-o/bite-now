from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError

from models import (
    db,
    User,
    Role,
    RestaurantProfile,
    Promotion,
    PromotionStatus,
    Reservation,
    ReservationStatus,
    utc_now,
    normalize_dt,
)
from utils.decorators import current_user_required, role_required


promotions_bp = Blueprint("promotions", __name__)


def parse_datetime(value):
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def deactivate_expired_promotions():
    now = utc_now()
    Promotion.query.filter(
        Promotion.status == PromotionStatus.ACTIVE,
        Promotion.valid_until <= now,
    ).update({"status": PromotionStatus.INACTIVE}, synchronize_session=False)
    db.session.commit()


def get_current_user():
    return User.query.get(get_jwt_identity())


@promotions_bp.route("/", methods=["GET"])
def list_promotions():
    try:
        deactivate_expired_promotions()
        page = max(int(request.args.get("page", 1)), 1)
        per_page = min(max(int(request.args.get("per_page", 6)), 1), 30)
        query_text = str(request.args.get("q", "")).strip().lower()

        query = Promotion.query.filter(
            Promotion.status == PromotionStatus.ACTIVE,
            Promotion.stock > 0,
            Promotion.valid_until > utc_now(),
        )

        if query_text:
            like = f"%{query_text}%"
            query = query.join(RestaurantProfile).filter(
                db.or_(
                    db.func.lower(Promotion.title).like(like),
                    db.func.lower(Promotion.description).like(like),
                    db.func.lower(RestaurantProfile.restaurant_name).like(like),
                )
            )

        pagination = query.order_by(Promotion.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
        return jsonify({
            "promotions": [promo.to_dict() for promo in pagination.items],
            "page": page,
            "per_page": per_page,
            "has_more": pagination.has_next,
            "total": pagination.total,
        }), 200
    except Exception:
        return jsonify({"error": "No pudimos cargar las promociones. Intenta nuevamente."}), 500


@promotions_bp.route("/<int:promotion_id>", methods=["GET"])
def get_promotion(promotion_id):
    promotion = Promotion.query.get_or_404(promotion_id)
    if promotion.is_expired() and promotion.status == PromotionStatus.ACTIVE:
        promotion.status = PromotionStatus.INACTIVE
        db.session.commit()
    return jsonify({"promotion": promotion.to_dict()}), 200


@promotions_bp.route("/", methods=["POST"])
@current_user_required
def create_promotion(user):
    if user.role not in [Role.RESTAURANT, Role.ADMIN]:
        return jsonify({"error": "No tienes permisos para crear promociones"}), 403

    data = request.get_json() or {}
    required = ["title", "description", "stock", "valid_until"]
    missing = {field: "Campo obligatorio" for field in required if str(data.get(field) or "").strip() == ""}
    if missing:
        return jsonify({"error": "Datos inválidos", "fields": missing}), 400

    restaurant_id = data.get("restaurant_id")
    if user.role == Role.RESTAURANT:
        if not user.restaurant_profile:
            return jsonify({"error": "La cuenta no tiene perfil de restaurante"}), 400
        restaurant_id = user.restaurant_profile.id

    restaurant = RestaurantProfile.query.get(restaurant_id)
    if not restaurant:
        return jsonify({"error": "Restaurante no encontrado"}), 404

    try:
        stock = int(data.get("stock"))
        if stock < 0:
            raise ValueError()
        valid_until = parse_datetime(data.get("valid_until"))
        if valid_until is None or valid_until <= utc_now():
            return jsonify({"error": "La fecha de vigencia debe ser futura"}), 400

        promotion = Promotion(
            restaurant_id=restaurant.id,
            title=str(data.get("title")).strip(),
            description=str(data.get("description")).strip(),
            discount=str(data.get("discount") or "").strip() or None,
            original_price=float(data.get("original_price")) if data.get("original_price") not in [None, ""] else None,
            promo_price=float(data.get("promo_price")) if data.get("promo_price") not in [None, ""] else None,
            stock=stock,
            status=PromotionStatus.ACTIVE if stock > 0 else PromotionStatus.SOLD_OUT,
            valid_until=valid_until,
            image_url=str(data.get("image_url") or "").strip() or None,
        )
        db.session.add(promotion)
        db.session.commit()
        return jsonify({"message": "Promoción creada", "promotion": promotion.to_dict()}), 201
    except ValueError:
        return jsonify({"error": "Datos numéricos inválidos"}), 400
    except Exception:
        db.session.rollback()
        return jsonify({"error": "No pudimos crear la promoción. Intenta nuevamente."}), 500


@promotions_bp.route("/<int:promotion_id>", methods=["PUT"])
@current_user_required
def update_promotion(user, promotion_id):
    promotion = Promotion.query.get_or_404(promotion_id)
    if user.role == Role.RESTAURANT and promotion.restaurant_id != user.restaurant_profile.id:
        return jsonify({"error": "No tienes permisos para editar esta promoción"}), 403
    if user.role not in [Role.RESTAURANT, Role.ADMIN]:
        return jsonify({"error": "No tienes permisos para editar promociones"}), 403

    data = request.get_json() or {}
    try:
        for field in ["title", "description", "discount", "image_url"]:
            if field in data:
                setattr(promotion, field, str(data.get(field) or "").strip() or None)
        if "stock" in data:
            promotion.stock = int(data["stock"])
            if promotion.stock <= 0:
                promotion.status = PromotionStatus.SOLD_OUT
            elif promotion.status == PromotionStatus.SOLD_OUT:
                promotion.status = PromotionStatus.ACTIVE
        if "valid_until" in data:
            promotion.valid_until = parse_datetime(data["valid_until"])
        if "original_price" in data:
            promotion.original_price = float(data["original_price"]) if data["original_price"] not in [None, ""] else None
        if "promo_price" in data:
            promotion.promo_price = float(data["promo_price"]) if data["promo_price"] not in [None, ""] else None
        db.session.commit()
        return jsonify({"message": "Promoción actualizada", "promotion": promotion.to_dict()}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"error": "No pudimos actualizar la promoción"}), 500


@promotions_bp.route("/<int:promotion_id>", methods=["DELETE"])
@current_user_required
def delete_promotion(user, promotion_id):
    promotion = Promotion.query.get_or_404(promotion_id)
    if user.role == Role.RESTAURANT and promotion.restaurant_id != user.restaurant_profile.id:
        return jsonify({"error": "No tienes permisos para eliminar esta promoción"}), 403
    if user.role not in [Role.RESTAURANT, Role.ADMIN]:
        return jsonify({"error": "No tienes permisos para eliminar promociones"}), 403

    promotion.status = PromotionStatus.DELETED
    db.session.commit()
    return jsonify({"message": "Promoción eliminada"}), 200


@promotions_bp.route("/restaurant/mine", methods=["GET"])
@current_user_required
def my_restaurant_promotions(user):
    if user.role != Role.RESTAURANT or not user.restaurant_profile:
        return jsonify({"error": "No autorizado"}), 403
    promotions = Promotion.query.filter_by(restaurant_id=user.restaurant_profile.id).order_by(Promotion.created_at.desc()).all()
    return jsonify({"promotions": [promotion.to_dict() for promotion in promotions]}), 200


@promotions_bp.route("/my-reservations", methods=["GET"])
@current_user_required
def my_reservations(user):
    reservations = Reservation.query.filter_by(user_id=user.id).order_by(Reservation.created_at.desc()).all()
    return jsonify({"reservations": [reservation.to_dict() for reservation in reservations]}), 200


@promotions_bp.route("/<int:promotion_id>/reserve", methods=["POST"])
@current_user_required
def reserve_promotion(user, promotion_id):
    if user.role != Role.CONSUMER:
        return jsonify({"error": "Solo los consumidores pueden reservar promociones"}), 403

    try:
        existing = Reservation.query.filter_by(user_id=user.id, promotion_id=promotion_id).first()
        if existing:
            db.session.rollback()
            return jsonify({"error": "Ya reservaste esta promoción"}), 409

        promotion = Promotion.query.filter_by(id=promotion_id).with_for_update().first()
        if not promotion or promotion.status == PromotionStatus.DELETED:
            db.session.rollback()
            return jsonify({"error": "Promoción no encontrada"}), 404

        if promotion.is_expired():
            promotion.status = PromotionStatus.INACTIVE
            db.session.commit()
            return jsonify({"error": "La promoción ha expirado"}), 400

        if promotion.status != PromotionStatus.ACTIVE or promotion.stock <= 0:
            db.session.rollback()
            return jsonify({"error": "La promoción no está disponible"}), 409

        promotion.stock -= 1
        if promotion.stock == 0:
            promotion.status = PromotionStatus.SOLD_OUT

        reservation = Reservation(
            user_id=user.id,
            promotion_id=promotion.id,
            coupon_code=Reservation.generate_coupon_code(),
            status=ReservationStatus.ACTIVE,
        )
        db.session.add(reservation)
        db.session.commit()

        return jsonify({"message": "Reserva creada", "reservation": reservation.to_dict()}), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Ya reservaste esta promoción"}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "No pudimos completar la reserva. Intenta nuevamente."}), 500


@promotions_bp.route("/restaurant/reservations", methods=["GET"])
@current_user_required
def restaurant_reservations(user):
    if user.role != Role.RESTAURANT or not user.restaurant_profile:
        return jsonify({"error": "No autorizado"}), 403

    reservations = (
        Reservation.query.join(Promotion)
        .filter(Promotion.restaurant_id == user.restaurant_profile.id)
        .order_by(Reservation.created_at.desc())
        .all()
    )
    return jsonify({"reservations": [reservation.to_dict() for reservation in reservations]}), 200
