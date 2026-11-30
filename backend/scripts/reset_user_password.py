import argparse
import getpass
import os

from sqlalchemy import select, update

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import RefreshToken, User

SUPER_ADMIN_EMAIL = "ku6441544@gmail.com"


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset an existing Scholario super admin password")
    parser.add_argument("--email", default=SUPER_ADMIN_EMAIL)
    args = parser.parse_args()

    env_password = os.getenv("ADMIN_NEW_PASSWORD", "")
    if env_password:
        password = env_password
        confirmation = os.getenv("ADMIN_NEW_PASSWORD_CONFIRM", env_password)
        if password != confirmation:
            parser.error("ADMIN_NEW_PASSWORD and ADMIN_NEW_PASSWORD_CONFIRM do not match")
    else:
        password = getpass.getpass("New super admin password (min 8 characters): ")
        confirmation = getpass.getpass("Confirm new password: ")
        if password != confirmation:
            parser.error("passwords do not match")
    if len(password) < 8:
        parser.error("password must contain at least 8 characters")

    email = args.email.strip().lower()
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            parser.error(f"no account exists for {email}")
        if user.role != "super_admin":
            parser.error(f"{email} is not a super admin")

        user.password_hash = hash_password(password)
        user.token_version += 1
        session.execute(
            update(RefreshToken).where(RefreshToken.user_id == user.id).values(revoked=True)
        )
        session.commit()

    print(f"Password reset for {email}. Existing sessions were revoked.")


if __name__ == "__main__":
    main()
