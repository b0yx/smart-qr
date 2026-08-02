import hmac
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AuthenticationService:
    """Authenticate the single configured administrator account."""

    username: str
    password: str | None

    def authenticate(self, username: str, password: str) -> bool:
        if self.password is None:
            return False
        username_matches = hmac.compare_digest(username, self.username)
        password_matches = hmac.compare_digest(password, self.password)
        return username_matches and password_matches
