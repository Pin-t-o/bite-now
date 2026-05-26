from flask import Blueprint, request, jsonify

from models import db, RestaurantProfile, Promotion, PromotionStatus, utc_now
from routes.promotions import deactivate_expired_promotions


map_bp = Blueprint("map", __name__)


@map_bp.route("/promotions", methods=["GET"])
def map_promotions():
    try:
        deactivate_expired_promotions()
        query_text = str(request.args.get("q", "")).strip().lower()
        query = (
            Promotion.query.join(RestaurantProfile)
            .filter(
                Promotion.status == PromotionStatus.ACTIVE,
                Promotion.stock > 0,
                Promotion.valid_until > utc_now(),
            )
        )
        if query_text:
            like = f"%{query_text}%"
            query = query.filter(
                db.or_(
                    db.func.lower(Promotion.title).like(like),
                    db.func.lower(Promotion.description).like(like),
                    db.func.lower(RestaurantProfile.restaurant_name).like(like),
                    db.func.lower(RestaurantProfile.address).like(like),
                )
            )
        promotions = query.order_by(Promotion.created_at.desc()).all()
        markers = []
        for promotion in promotions:
            markers.append({
                "promotion_id": promotion.id,
                "title": promotion.title,
                "restaurant_name": promotion.restaurant.restaurant_name,
                "address": promotion.restaurant.address,
                "latitude": promotion.restaurant.latitude,
                "longitude": promotion.restaurant.longitude,
                "stock": promotion.stock,
                "valid_until": promotion.valid_until.isoformat(),
            })
        return jsonify({"markers": markers, "updated_at": utc_now().isoformat()}), 200
    except Exception:
        return jsonify({"error": "No pudimos actualizar el mapa. Intenta nuevamente."}), 500
