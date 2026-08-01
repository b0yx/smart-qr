import platform
from dataclasses import dataclass
from importlib.metadata import version


@dataclass(frozen=True, slots=True)
class SystemInformation:
    """Runtime metadata shown on the internal About page."""

    application_version: str
    python_version: str
    fastapi_version: str
    sqlalchemy_version: str
    deployment_environment: str


class SystemInformationService:
    """Read stable application and dependency information from the runtime."""

    def get(
        self,
        application_version: str,
        deployment_environment: str,
    ) -> SystemInformation:
        return SystemInformation(
            application_version=application_version,
            python_version=platform.python_version(),
            fastapi_version=version("fastapi"),
            sqlalchemy_version=version("sqlalchemy"),
            deployment_environment=deployment_environment,
        )
