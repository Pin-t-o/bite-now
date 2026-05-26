from datetime import datetime, timezone
import uuid

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash


db = SQLAlchemy()


class Role:
    CONSUMER = "consumer"
    RESTAURANT = "restaurant"
    ADMIN = "admin"


class PromotionStatus:
    ACTIVE = "active"
    INACTIVE = "inactive"
    SOLD_OUT = "sold_out"
    DELETED = "deleted"


class ReservationStatus:
    ACTIVE = "active"
    CANCELLED = "cancelled"
    USED = "used"
    EXPIRED = "expired"


def utc_now():
    return datetime.now(timezone.utc)


def normalize_dt(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=True)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default=Role.CONSUMER)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    failed_login_attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    restaurant_profile = db.relationship("RestaurantProfile", back_populates="user", uselist=False)
    reservations = db.relationship("Reservation", back_populates="user")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_temporarily_locked(self):
        locked_until = normalize_dt(self.locked_until)
        return locked_until is not None and utc_now() < locked_until

    def register_failed_attempt(self):
        from datetime import timedelta
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            self.locked_until = utc_now() + timedelta(minutes=15)

    def reset_failed_attempts(self):
        self.failed_login_attempts = 0
        self.locked_until = None

    def to_dict(self):
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "age": self.age,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
        }
        if self.restaurant_profile:
            data["restaurant_profile"] = self.restaurant_profile.to_dict(include_user=False)
        return data


class RestaurantProfile(db.Model):
    __tablename__ = "restaurant_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    restaurant_name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    address = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    user = db.relationship("User", back_populates="restaurant_profile")
    promotions = db.relationship("Promotion", back_populates="restaurant")

    def to_dict(self, include_user=True):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "restaurant_name": self.restaurant_name,
            "description": self.description,
            "address": self.address,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "phone": self.phone,
            "image_url": self.image_url,
        }
        if include_user:
            data["user"] = self.user.to_dict() if self.user else None
        return data


class Promotion(db.Model):
    __tablename__ = "promotions"

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey("restaurant_profiles.id"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    discount = db.Column(db.String(60), nullable=True)
    original_price = db.Column(db.Float, nullable=True)
    promo_price = db.Column(db.Float, nullable=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(30), nullable=False, default=PromotionStatus.ACTIVE, index=True)
    valid_until = db.Column(db.DateTime(timezone=True), nullable=False)
    image_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, index=True)

    restaurant = db.relationship("RestaurantProfile", back_populates="promotions")
    reservations = db.relationship("Reservation", back_populates="promotion")

    def is_expired(self):
        return normalize_dt(self.valid_until) <= utc_now()

    def to_dict(self):
        reserved_count = len([r for r in self.reservations if r.status == ReservationStatus.ACTIVE]) if self.reservations is not None else 0
        return {
            "id": self.id,
            "restaurant_id": self.restaurant_id,
            "restaurant_name": self.restaurant.restaurant_name if self.restaurant else None,
            "address": self.restaurant.address if self.restaurant else None,
            "latitude": self.restaurant.latitude if self.restaurant else None,
            "longitude": self.restaurant.longitude if self.restaurant else None,
            "title": self.title,
            "description": self.description,
            "discount": self.discount,
            "original_price": self.original_price,
            "promo_price": self.promo_price,
            "stock": self.stock,
            "status": self.status,
            "valid_until": normalize_dt(self.valid_until).isoformat() if self.valid_until else None,
            "image_url": self.image_url,
            "created_at": normalize_dt(self.created_at).isoformat() if self.created_at else None,
            "reserved_count": reserved_count,
        }


class Reservation(db.Model):
    __tablename__ = "reservations"
    __table_args__ = (
        db.UniqueConstraint("user_id", "promotion_id", name="uq_user_promotion_reservation"),
        db.UniqueConstraint("coupon_code", name="uq_coupon_code"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    promotion_id = db.Column(db.Integer, db.ForeignKey("promotions.id"), nullable=False, index=True)
    coupon_code = db.Column(db.String(12), unique=True, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default=ReservationStatus.ACTIVE)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    user = db.relationship("User", back_populates="reservations")
    promotion = db.relationship("Promotion", back_populates="reservations")

    @staticmethod
    def generate_coupon_code():
        return uuid.uuid4().hex.upper()[:12]

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "promotion_id": self.promotion_id,
            "coupon_code": self.coupon_code,
            "status": self.status,
            "created_at": normalize_dt(self.created_at).isoformat() if self.created_at else None,
            "promotion": self.promotion.to_dict() if self.promotion else None,
        }


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    token = db.Column(db.String(80), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    user = db.relationship("User")

    def is_valid(self):
        return not self.used and normalize_dt(self.expires_at) > utc_now()
