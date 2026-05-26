from datetime import timedelta

from app import create_app
from models import db, User, Role, RestaurantProfile, Promotion, PromotionStatus, utc_now


app = create_app()


def get_or_create_user(full_name, email, password, role, age=None, active=True):
    user = User.query.filter_by(email=email).first()
    if user:
        return user
    user = User(full_name=full_name, email=email, role=role, age=age, is_active=active)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    return user


def get_or_create_restaurant(user, restaurant_name, address, lat, lng, description, phone="3000000000"):
    if user.restaurant_profile:
        return user.restaurant_profile
    restaurant = RestaurantProfile(
        user_id=user.id,
        restaurant_name=restaurant_name,
        description=description,
        address=address,
        latitude=lat,
        longitude=lng,
        phone=phone,
    )
    db.session.add(restaurant)
    db.session.flush()
    return restaurant


def add_promotions(restaurant, items):
    for item in items:
        db.session.add(Promotion(
            restaurant_id=restaurant.id,
            title=item[0],
            description=item[1],
            discount=item[2],
            original_price=item[3],
            promo_price=item[4],
            stock=item[5],
            status=PromotionStatus.ACTIVE,
            valid_until=utc_now() + timedelta(days=item[6]),
        ))


def main():
    with app.app_context():
        db.drop_all()
        db.create_all()

        get_or_create_user("Consumidor Demo", "consumidor@test.com", "Password1", Role.CONSUMER, age=20)
        get_or_create_user("Admin Demo", "admin@test.com", "Password1", Role.ADMIN, age=25)
        get_or_create_user("Usuario Suspendido", "suspendido@test.com", "Password1", Role.CONSUMER, age=22, active=False)

        # Coordenadas aproximadas de referencia cercanas a Universidad EIA, sede Las Palmas.
        # El mapa se centra en la EIA; los restaurantes son datos demo basados en nombres reales de la zona.
        restaurants = [
            {
                "owner": ("La Rufina Admin", "restaurante@test.com"),
                "name": "La Rufina",
                "address": "Vía Las Palmas antes de la EIA, Envigado",
                "lat": 6.1699,
                "lng": -75.5669,
                "description": "Restaurante de comida latina y casual en el corredor de Las Palmas.",
                "promos": [
                    ("Almuerzo ejecutivo 20% OFF", "Plato fuerte, bebida natural y entrada del día.", "20%", 42000, 33600, 12, 7),
                    ("Combo pareja Las Palmas", "Dos platos fuertes seleccionados y dos bebidas.", "$18.000 OFF", 98000, 80000, 8, 5),
                ],
            },
            {
                "owner": ("Rebelion Admin", "rebelion@test.com"),
                "name": "REBELION Sabores Salvajes",
                "address": "Sector Indiana, Vía Las Palmas, Envigado",
                "lat": 6.1607,
                "lng": -75.5568,
                "description": "Parrilla y bar de autor en el sector Indiana.",
                "promos": [
                    ("Burger salvaje + papas", "Hamburguesa de la casa con papas rústicas.", "25%", 54000, 40500, 10, 4),
                    ("Parrilla after class", "Corte seleccionado con acompañante.", "15%", 76000, 64600, 6, 6),
                ],
            },
            {
                "owner": ("Mikhuna Admin", "mikhuna@test.com"),
                "name": "Mikhuna Peru Restaurante",
                "address": "Mall Indiana, Envigado",
                "lat": 6.1603,
                "lng": -75.5574,
                "description": "Restaurante peruano y latino en zona Indiana.",
                "promos": [
                    ("Ceviche universitario", "Ceviche clásico con bebida de la casa.", "30%", 52000, 36400, 9, 3),
                    ("Menú criollo", "Ají de gallina o lomo saltado con bebida.", "$12.000 OFF", 58000, 46000, 7, 8),
                ],
            },
            {
                "owner": ("Ammazza Admin", "ammazza@test.com"),
                "name": "Ammazza Reservado Sede Indiana",
                "address": "Sede Indiana, Vía Las Palmas, Envigado",
                "lat": 6.1598,
                "lng": -75.5579,
                "description": "Pizzas, pastas y comida italiana en el sector Indiana.",
                "promos": [
                    ("Pizza margarita 2x1", "Compra una pizza margarita y recibe otra para compartir.", "2x1", 64000, 32000, 14, 7),
                    ("Pasta carbonara especial", "Pasta carbonara con bebida incluida.", "20%", 48000, 38400, 11, 5),
                ],
            },
            {
                "owner": ("Sky Hills Admin", "skyhills@test.com"),
                "name": "Sky Hills",
                "address": "Km 14 Vía Las Palmas, Envigado",
                "lat": 6.1433,
                "lng": -75.5171,
                "description": "Restaurante y café bar en Alto de Palmas.",
                "promos": [
                    ("Café + postre Palmas", "Café especial y postre de la casa.", "25%", 34000, 25500, 15, 10),
                    ("Brunch de montaña", "Brunch seleccionado para una persona.", "18%", 62000, 50800, 5, 6),
                ],
            },
        ]

        for item in restaurants:
            full_name, email = item["owner"]
            user = get_or_create_user(full_name, email, "Password1", Role.RESTAURANT)
            restaurant = get_or_create_restaurant(
                user,
                item["name"],
                item["address"],
                item["lat"],
                item["lng"],
                item["description"],
            )
            add_promotions(restaurant, item["promos"])

        # Promoción vencida para probar que el sistema la desactiva automáticamente.
        first_restaurant = RestaurantProfile.query.filter_by(restaurant_name="La Rufina").first()
        db.session.add(Promotion(
            restaurant_id=first_restaurant.id,
            title="Promo vencida de prueba",
            description="Esta promoción no debería aparecer activa.",
            discount="50%",
            original_price=40000,
            promo_price=20000,
            stock=10,
            status=PromotionStatus.ACTIVE,
            valid_until=utc_now() - timedelta(days=1),
        ))

        db.session.commit()

        print("Base de datos reiniciada correctamente.")
        print("Usuarios de prueba:")
        print("CONSUMER: consumidor@test.com / Password1")
        print("RESTAURANT: restaurante@test.com / Password1")
        print("ADMIN: admin@test.com / Password1")
        print("SUSPENDIDO: suspendido@test.com / Password1")
        print("Otros restaurantes: rebelion@test.com, mikhuna@test.com, ammazza@test.com, skyhills@test.com / Password1")


if __name__ == "__main__":
    main()
