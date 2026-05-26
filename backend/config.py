from datetime import timedelta
import os


BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "bite-now-dev-secret")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "instance", "bite_now.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "bite-now-jwt-dev-secret")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=60)

    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:5500")
    PASSWORD_RESET_MINUTES = 20
