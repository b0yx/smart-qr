from urllib.parse import urlsplit


class InvalidStoreUrlError(ValueError):
    """Raised when a submitted URL is not from the expected app store."""


class StoreUrlValidator:
    """Validate and normalize supported mobile application-store URLs."""

    @classmethod
    def validate_android(cls, value: str) -> str:
        return cls._validate(
            value,
            expected_host="play.google.com",
            store_name="Google Play",
        )

    @classmethod
    def validate_ios(cls, value: str) -> str:
        return cls._validate(
            value,
            expected_host="apps.apple.com",
            store_name="Apple App Store",
        )

    @staticmethod
    def _validate(value: str, expected_host: str, store_name: str) -> str:
        normalized_value = value.strip()
        parsed_url = urlsplit(normalized_value)

        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != expected_host
            or not parsed_url.path
            or len(normalized_value) > 2048
        ):
            raise InvalidStoreUrlError(
                f"Enter a valid HTTPS {store_name} application URL"
            )

        return normalized_value
