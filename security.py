from sqlalchemy import create_engine, func, select
from sqlalchemy import String, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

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
        return f"User(id={self.id!r}, name={self.username!r})"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def save(self):
        with SessionLocal() as session:
            with session.begin():  # Starts and automatically commits the transaction
                session.add(self)