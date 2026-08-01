#!/usr/bin/env python3
"""Generate a scrypt hash suitable for ADMIN_PASSWORD_HASH."""

from getpass import getpass

from app.services.authentication import PasswordHasher


def main() -> None:
    password = getpass("Administrator password: ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match")
    print(PasswordHasher.hash(password))


if __name__ == "__main__":
    main()
