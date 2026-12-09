import mimetypes
from flask import Flask, render_template, request, redirect, url_for, flash
from dotenv import load_dotenv
from logging.config import dictConfig
import logging

from api.urls import api_bp
from portal.urls import portal_bp
import os

from portal.constants import ALLOWED_HOSTS, AUTH_SECRET, DATABASE_URI
from flask_login import LoginManager, login_user, current_user  # type: ignore[import-untyped]

from sqlalchemy import create_engine, func, select
from sqlalchemy import String, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

load_dotenv()
mimetypes.add_type('text/javascript', '.js')

dictConfig(
    {
        "version": 1,
        "formatters": {
            "default": {
                "format": "[%(asctime)s] %(levelname)s > %(module)s: %(message)s",
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "default",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "filename": "log/app.log",
                "maxBytes": 1000000,
                "backupCount": 10,
                "formatter": "default",
            },
        },
        "root": {"level": "DEBUG", "handlers": ["console", "file"]},
    }
)

app = Flask(__name__, template_folder="portal/templates")

# Essential configuration for cookies and sessions
app.config['SECRET_KEY'] = AUTH_SECRET

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.login_view = 'login'  # Redirects unauthorized users here
login_manager.init_app(app)

class Base(DeclarativeBase):
    pass


def get_user(username):
    with SessionLocal() as session:
        user = select(User).where(User.username == username)
        return session.scalars(user).first()


def get_user_by_id(user_id):
    with SessionLocal() as session:
        user = select(User).where(User.id == user_id)
        return session.scalars(user).first()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), nullable=False)
    password_hash : Mapped[str] = mapped_column(String(100), unique=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

    def __repr__(self) -> str:
        return f"User(id={self.id.l!r}, name={self.username!r})"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def save(self):
        with SessionLocal() as session:
            with session.begin():  # Starts and automatically commits the transaction
                session.add(self)


# Create tables in the MySQL database if they do not
print(DATABASE_URI)
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
engine = create_engine(
    DATABASE_URI,
    pool_pre_ping=True,
    pool_recycle=280,
    echo=True # Set to True to see raw SQL logs in your console
)

# Create a session factory
SessionLocal = sessionmaker(bind=engine)

# Required user loader function for Flask-Login session tracking
@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)
#  End of Security ----------------------------*********

@app.before_request
def access_validation():
    public_endpoints = ['login', 'static', 'register']
    if request.endpoint in public_endpoints:
        return None # Allow the request to pass through normally
    if not current_user.is_authenticated:
        return redirect(url_for('login'))
    return None

def create_app():
    # Urls Registration
    app.register_blueprint(api_bp)
    #
    app.jinja_env.variable_start_string = '[['
    app.jinja_env.variable_end_string = ']]'
    app.logger.setLevel(logging.DEBUG if os.getenv(
        "FLASK_DEBUG", "true").lower() == "true" else logging.INFO)
    app.config['ALLOWED_HOSTS'] = ALLOWED_HOSTS
    with app.app_context():
        # This scans your models and creates the "users" table if it doesn't exist
        Base.metadata.create_all(engine)
    return app



if __name__ == "__main__":
    main_app = create_app()
    main_app.run(port=5000, debug=True)