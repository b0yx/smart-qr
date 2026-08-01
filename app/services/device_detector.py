from enum import StrEnum


class DeviceOS(StrEnum):
    """Mobile operating systems supported by the Smart Link MVP."""

    ANDROID = "android"
    IOS = "ios"


class UnsupportedDeviceError(ValueError):
    """Raised when a user agent is not from a supported mobile OS."""


class DeviceDetector:
    """Detect a supported mobile operating system from a user-agent string."""

    _IOS_IDENTIFIERS = ("iphone", "ipad", "ipod")

    def detect(self, user_agent: str | None) -> DeviceOS:
        normalized_user_agent = (user_agent or "").casefold()

        if "android" in normalized_user_agent:
            return DeviceOS.ANDROID

        if any(
            identifier in normalized_user_agent for identifier in self._IOS_IDENTIFIERS
        ):
            return DeviceOS.IOS

        # Since iPadOS 13, Safari may identify an iPad as macOS while retaining
        # the Mobile token in its user agent.
        if "macintosh" in normalized_user_agent and "mobile" in normalized_user_agent:
            return DeviceOS.IOS

        raise UnsupportedDeviceError("Only Android and iOS devices are supported")
