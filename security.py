from datetime import datetime, timezone

from flask_login import UserMixin  # type: ignore[import-untyped]
from sqlalchemy import create_engine, func, select
from sqlalchemy import String, Integer
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from api.sys_config import DB_CONFIG


class Base(DeclarativeBase):
    pass


engine = create_engine(
    URL.create(
        drivername="mysql+mysqldb",
        username=str(DB_CONFIG["user"]),
        password=str(DB_CONFIG["password"]),
        host=str(DB_CONFIG["host"]),
        port=int(DB_CONFIG["port"]),
        database=str(DB_CONFIG["database"]),
    ),
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class User(UserMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    google_sub: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    last_seen_at: Mapped[datetime | None] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, email={self.email!r})"


def get_user_by_id(user_id: int) -> User | None:
    with SessionLocal() as session:
        return session.get(User, user_id)


def get_user_by_email(email: str) -> User | None:
    email = email.strip().lower()
    with SessionLocal() as session:
        return session.scalars(select(User).where(User.email == email)).first()


def get_or_create_user(
    *,
    email: str,
    full_name: str | None = None,
    google_sub: str | None = None,
) -> User:
    """Return the user for this Google account, creating it if needed."""
    email = email.strip().lower()
    now = datetime.now(timezone.utc)

    with SessionLocal() as session:
        user = session.scalars(select(User).where(User.email == email)).first()
        if user is None:
            user = User(
                email=email,
                full_name=full_name,
                google_sub=google_sub,
                last_seen_at=now,
            )
            session.add(user)
        else:
            if full_name:
                user.full_name = full_name
            if google_sub:
                user.google_sub = google_sub
            user.last_seen_at = now

        try:
            session.commit()
        except IntegrityError:
            # Another request created the same account concurrently.
            session.rollback()
            user = session.scalars(
                select(User).where(User.email == email)).one()

        session.refresh(user)
        return user
