from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass


class InvalidPasswordHashError(ValueError):
    """Raised when a configured administrator password hash is malformed."""


class PasswordHasher:
    """Hash and verify administrator passwords with the standard scrypt KDF."""

    _ALGORITHM = "scrypt"
    _N = 2**14
    _R = 8
    _P = 1
    _SALT_BYTES = 16
    _KEY_BYTES = 64

    @classmethod
    def hash(cls, password: str) -> str:
        if not password:
            raise ValueError("Password must not be empty")
        salt = secrets.token_bytes(cls._SALT_BYTES)
        derived_key = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=cls._N,
            r=cls._R,
            p=cls._P,
            dklen=cls._KEY_BYTES,
        )
        return "$".join(
            (
                cls._ALGORITHM,
                str(cls._N),
                str(cls._R),
                str(cls._P),
                salt.hex(),
                derived_key.hex(),
            )
        )

    @classmethod
    def verify(cls, password: str, encoded_hash: str) -> bool:
        try:
            algorithm, n, r, p, salt_hex, key_hex = encoded_hash.split("$")
            if algorithm != cls._ALGORITHM:
                return False
            expected_key = bytes.fromhex(key_hex)
            actual_key = hashlib.scrypt(
                password.encode("utf-8"),
                salt=bytes.fromhex(salt_hex),
                n=int(n),
                r=int(r),
                p=int(p),
                dklen=len(expected_key),
            )
        except (TypeError, ValueError) as exc:
            raise InvalidPasswordHashError(
                "ADMIN_PASSWORD_HASH has an invalid format"
            ) from exc
        return hmac.compare_digest(actual_key, expected_key)


@dataclass(frozen=True, slots=True)
class AuthenticationService:
    """Authenticate the single configured administrator account."""

    username: str
    password_hash: str | None

    def authenticate(self, username: str, password: str) -> bool:
        if not self.password_hash:
            return False
        username_matches = hmac.compare_digest(username, self.username)
        password_matches = PasswordHasher.verify(password, self.password_hash)
        return username_matches and password_matches
