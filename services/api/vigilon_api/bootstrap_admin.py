"""Create a real administrator from a trusted terminal after applying migrations."""

import argparse
from getpass import getpass

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import database_url, engine
from .models import User
from .schemas import Name, Password
from .security import PASSWORDS, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    password = getpass("Administrator password: ")
    if password != getpass("Confirm password: "):
        parser.error("Passwords do not match")
    from pydantic import EmailStr

    try:
        email = TypeAdapter(EmailStr).validate_python(args.email).lower()
        name = TypeAdapter(Name).validate_python(args.name)
        TypeAdapter(Password).validate_python(password)
    except ValidationError:
        parser.error("Supply a valid email, name, and a password of 12 to 128 characters")
    if len(email) > 254:
        parser.error("Email is too long")
    with Session(engine(database_url())) as db:
        user = User(
            email=email, full_name=name, password_hash=PASSWORDS.hash(password), role="admin"
        )
        db.add(user)
        try:
            db.flush()
            audit(db, None, "admin.provisioned", user.id)
            db.commit()
        except IntegrityError:
            parser.error("Administrator could not be created. Check for an existing email.")
    print("Administrator created.")


if __name__ == "__main__":
    main()
