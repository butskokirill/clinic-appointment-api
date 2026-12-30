from sqlalchemy import select

from app.config import settings
from app.db import SessionFactory
from app.models.user import User
from app.security import hash_password


async def ensure_first_admin() -> None:
    email = str(settings.first_admin_email).lower()

    async with SessionFactory() as session:
        existing_user = await session.scalar(select(User).where(User.email == email))

        if existing_user is not None:
            return

        admin = User(
            email=email,
            first_name="Initial",
            last_name="Administrator",
            password_hash=hash_password(
                settings.first_admin_password.get_secret_value()
            ),
            is_admin=True,
            is_active=True,
        )
        session.add(admin)
        await session.commit()
