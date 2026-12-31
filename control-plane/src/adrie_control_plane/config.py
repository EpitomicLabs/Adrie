"""Configuration for the Adrie control plane."""

import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, SecretStr, field_validator
from pydantic_settings import (
    BaseSettings,
    EnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

from adrie_control_plane.domain.prompt_proposals import PromptModelDefinition, SafeIdentifier


class PromptProviderRuntimeDefinition(BaseModel):
    """Worker/API shared runtime definition; base_url and credential stay server-side."""

    model_config = ConfigDict(extra="forbid", strict=True)

    provider_id: SafeIdentifier
    label: Annotated[str, Field(min_length=1, max_length=200)]
    protocol: Literal["openai_compatible"]
    base_url: AnyHttpUrl
    credential_id: SafeIdentifier
    models: tuple[PromptModelDefinition, ...]
    enabled: bool = True

    @field_validator("models", mode="before")
    @classmethod
    def _coerce_models(cls, value: object) -> object:
        if isinstance(value, list):
            return tuple(value)
        return value


class SettingsValidationError(ValueError):
    """Safe settings validation error that does not retain constructor inputs."""

    def errors(self) -> list[dict[str, str]]:
        """Provide a Pydantic-like sanitized error shape without input values."""

        return [{"type": "value_error", "msg": str(self)}]


logger = logging.getLogger(__name__)

# Rename PR 2a: each ADRIE_ setting still reads its old name until the env files are edited.
LEGACY_PREFIXES: tuple[tuple[str, str], ...] = (
    ("ADRIE_LOCAL_", "THOTH_STAGE1_"),
    ("ADRIE_", "THOTH_"),
)
_WARNED_LEGACY_NAMES: set[str] = set()


def legacy_name(name: str) -> str | None:
    """The old name of an ADRIE_ setting, or None for a name that has none."""
    for new, old in LEGACY_PREFIXES:
        if name.startswith(new):
            return old + name[len(new) :]
    return None


def _resolve(name: str, environ: Mapping[str, str | None]) -> tuple[str | None, str | None]:
    """The value for `name` and the old name it came from; empty counts as unset."""
    new_value = environ.get(name) or None
    old = legacy_name(name)
    old_value = (environ.get(old) or None) if old else None
    if new_value is not None and old_value is not None and new_value != old_value:
        raise SettingsValidationError(
            f"{name} and {old} are both set to different values; keep only {name}"
        )
    if new_value is None and old_value is not None:
        return old_value, old
    return new_value, None


def _warn_legacy(names: list[str]) -> None:
    fresh = sorted(set(names) - _WARNED_LEGACY_NAMES)
    if fresh:
        _WARNED_LEGACY_NAMES.update(fresh)
        logger.warning("old setting names in use, rename them to ADRIE_: %s", ", ".join(fresh))


def read_env(name: str, environ: Mapping[str, str | None] = os.environ) -> str | None:
    """Read an ADRIE_ name, or its THOTH_ name while only that one is set."""
    if legacy_name(name) is None:
        return environ.get(name)
    value, old = _resolve(name, environ)
    if old is not None:
        _warn_legacy([old])
    return value


def adrie_name(name: str) -> str | None:
    """The ADRIE_ name of an old THOTH_ name, or None for any other name."""
    for new, old in LEGACY_PREFIXES:
        if name.startswith(old):
            return new + name[len(old) :]
    return None


def with_adrie_names(values: Mapping[str, str]) -> dict[str, str]:
    """A copy of env-file values with each old name also under its ADRIE_ name."""
    resolved = dict(values)
    used: list[str] = []
    for name in values:
        new = adrie_name(name)
        if new is None:
            continue
        value, old = _resolve(new, values)
        if value is not None:
            resolved[new] = value
        if old is not None:
            used.append(old)
    _warn_legacy(used)
    return resolved


class LegacyEnvSource(EnvSettingsSource):
    """The env source, with each missing ADRIE_ field filled from its old name."""

    def _load_env_vars(self) -> Mapping[str, str | None]:
        env_vars = dict(super()._load_env_vars())
        used: list[str] = []
        for field in self.settings_cls.model_fields:
            if legacy_name(field) is None:
                continue
            value, old = _resolve(field, env_vars)
            if old is not None:
                env_vars[field] = value
                used.append(old)
        _warn_legacy(used)
        return env_vars


def _is_same_origin_path(value: str) -> bool:
    """A preview URL must stay same-origin so no capability can travel to another host."""
    return (
        value.startswith("/")
        and not value.startswith("//")
        and not any(character in value for character in ":\\?#")
    )


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or explicit values."""

    model_config = SettingsConfigDict(env_prefix="", case_sensitive=True)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """The default sources, with the env source reading old names too."""
        return (init_settings, LegacyEnvSource(settings_cls), dotenv_settings, file_secret_settings)

    ADRIE_CONTROL_PLANE_API_KEY: SecretStr
    ADRIE_CONTROL_PLANE_CORS_ORIGINS: list[str] = Field(default_factory=list)
    ADRIE_CONTROL_PLANE_ARTIFACT_ROOT: Path = Path(".thoth-artifacts")
    ADRIE_FFPROBE: str = "ffprobe"
    ADRIE_TEMPORAL_TARGET: str = "localhost:7233"
    ADRIE_TEMPORAL_NAMESPACE: str = "default"
    ADRIE_EDITOR_DATABASE_URL: SecretStr | None = None
    ADRIE_EDITOR_PREVIEW_SIGNING_KEY: SecretStr | None = None
    ADRIE_EDITOR_PREVIEW_TTL_SECONDS: Annotated[int, Field(ge=30, le=3600)] = 300
    ADRIE_EDITOR_PREVIEW_BASE_URL: str | None = None
    ADRIE_SITE_ORIGIN: str = "http://localhost:8088"
    ADRIE_AUTH_SECRET: SecretStr | None = None
    ADRIE_AUTH_GOOGLE_CLIENT_ID: str | None = None
    ADRIE_AUTH_GOOGLE_CLIENT_SECRET: SecretStr | None = None
    ADRIE_AUTH_GOOGLE_DOMAIN: str | None = None
    ADRIE_AUTH_GITHUB_CLIENT_ID: str | None = None
    ADRIE_AUTH_GITHUB_CLIENT_SECRET: SecretStr | None = None
    ADRIE_AUTH_GITHUB_ORG: str | None = None
    # Development sign-in (operator 2026-11-25): one username and password from env sign into
    # ADRIE_AUTH_DEV_EMAIL's account with no provider and no emailed code. All three or none.
    ADRIE_AUTH_DEV_USERNAME: str | None = None
    ADRIE_AUTH_DEV_PASSWORD: SecretStr | None = None
    ADRIE_AUTH_DEV_EMAIL: str | None = None
    ADRIE_SMTP_HOST: str | None = None
    ADRIE_SMTP_PORT: Annotated[int, Field(ge=1, le=65535)] = 587
    ADRIE_SMTP_USERNAME: str | None = None
    ADRIE_SMTP_PASSWORD: SecretStr | None = None
    ADRIE_SMTP_FROM: str | None = None
    ADRIE_AUTH_WORKSPACE_TOKENS: bool = False
    # Admit verified users outside the Google domain / GitHub org (billing spec 3.2).
    ADRIE_AUTH_PUBLIC_SIGNUP: bool = False
    # Billing (spec 2026-10-20): both empty leave checkout and the webhook off.
    ADRIE_XENDIT_SECRET_KEY: SecretStr | None = None
    ADRIE_XENDIT_CALLBACK_TOKEN: SecretStr | None = None
    ADRIE_PROMPT_PROVIDER_CATALOG: tuple[PromptProviderRuntimeDefinition, ...] = ()
    ADRIE_PROMPT_PROVIDER_SECRETS: dict[SafeIdentifier, SecretStr] = Field(default_factory=dict)
    ADRIE_RENDERER_INTERNAL_URL: AnyHttpUrl | None = None
    ADRIE_RENDERER_INTERNAL_CREDENTIAL: SecretStr | None = None
    # The style probe: the renderer image in probe mode, on a network with no egress.
    ADRIE_RENDERER_SANDBOX_URL: AnyHttpUrl | None = None
    # Its own secret: the sandbox never holds the internal credential that opens /internal routes.
    ADRIE_RENDERER_SANDBOX_CREDENTIAL: SecretStr | None = None
    ADRIE_RENDER_MAX_SECONDS: Annotated[int, Field(ge=60, le=7200)] = 900
    ADRIE_RENDERER_VERSION: str = "remotion-4.0.550"
    ADRIE_RENDER_PRESET_ID: Literal["standard_vertical_mp4_v1"] = "standard_vertical_mp4_v1"
    # A Fernet key; source accounts need it and the editor database, else they stay off.
    ADRIE_ACCOUNT_VAULT_KEY: SecretStr | None = None
    # Spec 2026-10-13, 3.2: sealed per-account browser profiles, a volume of their own.
    ADRIE_ACCOUNT_PROFILE_DIR: Path = Path("/var/lib/thoth/account-profiles")
    # Stage 4 source attribution. Without a key, that half of the evidence is skipped.
    ADRIE_FFMPEG: str = "ffmpeg"
    # Judges captions, footage and slides; attribution asks it only when its own model fails.
    ADRIE_SOURCE_VISION_MODEL: str = "qwen/qwen3-vl-30b-a3b-instruct"
    # Attribution's first vision model: read more headlines in full (operator, 2026-12-24).
    ADRIE_ATTRIBUTION_VISION_MODEL: str = "google/gemini-3.1-flash-lite"
    # Planner stage 1 (spec 2026-11-13): what each narration phrase shows, one call per draft.
    ADRIE_PLANNER_MODEL: str = "qwen/qwen3.7-flash"
    # Kept the 3-shot cap and added no unpicked cards in the trial (operator, 2026-11-13).
    ADRIE_PLANNER_FALLBACK_MODEL: str = "google/gemini-3.1-flash-lite"
    ADRIE_PLANNER_ENABLED: bool = True
    # Which phrases keep the picture before them, for a style that holds (spec 2026-12-30).
    ADRIE_PLANNER_HOLD_MODEL: str = "google/gemma-4-31b-it"
    # Whether a searched clip tells the story or another incident (spec 2026-12-30).
    ADRIE_FOOTAGE_READER_MODEL: str = "google/gemma-4-31b-it"
    # Vision and Jev decisions both go through OpenRouter (operator, 2026-10-08/09).
    ADRIE_OPENROUTER_API_KEY: SecretStr | None = None
    # Voice adapter (spec 2026-10-18, section 9): ElevenLabs, or any OpenAI-compatible server.
    ADRIE_ELEVENLABS_API_KEY: SecretStr | None = None
    ADRIE_VOICE_OPENAI_COMPATIBLE_BASE_URL: AnyHttpUrl | None = None
    ADRIE_VOICE_OPENAI_COMPATIBLE_API_KEY: SecretStr | None = None
    # Read by the API when it starts an identify_original workflow; a kill switch.
    ADRIE_SOURCE_ATTRIBUTION_ENABLED: bool = True
    # Speech models baked into the image (spec 2026-10-13); never downloaded at run time.
    ADRIE_WHISPER_MODEL_DIR: Path = Path("/opt/adrie/models/whisper-large-v3-turbo")
    ADRIE_DIARIZATION_MODEL_DIR: Path = Path("/opt/adrie/models/diarization")
    ADRIE_EMBEDDING_MODEL_DIR: Path = Path("/opt/adrie/models/embedding")
    # The footage face check (spec 2026-11-15, 10.12): YuNet and ArcFace.
    ADRIE_FACE_MODELS_DIR: Path = Path("/opt/adrie/models/faces")
    # Cut-outs of the people a story names (spec 2026-12-31): SAM 2.1 small.
    ADRIE_CUTOUT_MODELS_DIR: Path = Path("/opt/adrie/models/cutout")
    # Stage 5a content assembly. Off by default; the worker refuses to start with it on and
    # no ffmpeg or ffprobe (operator, 2026-10-11).
    ADRIE_CONTENT_ASSEMBLY_ENABLED: bool = False
    ADRIE_FOOTAGE_ENABLED: bool = False
    ADRIE_FOOTAGE_STORY_MIN: Annotated[float, Field(ge=0.0, le=1.0)] = 0.36
    ADRIE_SUBTITLE_OCR_MAX_FRAMES: Annotated[int, Field(ge=1, le=60)] = 12
    ADRIE_FIGURES_MODEL: str = "deepseek/deepseek-v4-flash-0731"
    ADRIE_FOOTAGE_QUERY_MODEL: str = "deepseek/deepseek-v4-flash-0731"
    # Footage library (spec 2026-11-15): the context card path, and the model that reads it;
    # the query model above is its fallback.
    ADRIE_FOOTAGE_CONTEXT_ENABLED: bool = True
    ADRIE_FOOTAGE_CARD_MODEL: str = "google/gemini-3.1-flash-lite"
    # Where activities stage media for ffmpeg and the models; None is the system temp directory.
    ADRIE_MEDIA_SCRATCH_DIR: Path | None = None
    # Workflow media in S3-compatible storage (spec 2026-10-17); unset keeps it on the volume.
    ADRIE_MEDIA_S3_ENDPOINT: str | None = None
    ADRIE_MEDIA_S3_BUCKET: str = "thoth-media"
    ADRIE_MEDIA_S3_ACCESS_KEY: SecretStr | None = None
    ADRIE_MEDIA_S3_SECRET_KEY: SecretStr | None = None
    ADRIE_MEDIA_S3_SECURE: bool = False
    #: Signing a probe URL locally needs the region; MinIO's own default is us-east-1.
    ADRIE_MEDIA_S3_REGION: str = "us-east-1"
    # The hourly sweep of unregistered uploads only logs what it finds until the operator
    # turns deletion on: MinIO holds the only copy of every upload.
    ADRIE_UPLOAD_SWEEP_DELETE: bool = False

    def __init__(self, **values: object) -> None:
        """Load settings, then reject incomplete pairs without retaining inputs."""
        super().__init__(**values)
        preview_base_url = self.ADRIE_EDITOR_PREVIEW_BASE_URL
        if preview_base_url is not None and not _is_same_origin_path(preview_base_url):
            raise SettingsValidationError(
                "editor preview base URL must be a same-origin relative path"
            )
        has_renderer_url = self.ADRIE_RENDERER_INTERNAL_URL is not None
        has_renderer_credential = bool(
            self.ADRIE_RENDERER_INTERNAL_CREDENTIAL is not None
            and self.ADRIE_RENDERER_INTERNAL_CREDENTIAL.get_secret_value().strip()
        )
        if has_renderer_url != has_renderer_credential:
            raise SettingsValidationError(
                "renderer internal URL and credential must be configured together"
            )
        provider_ids: set[str] = set()
        for provider in self.ADRIE_PROMPT_PROVIDER_CATALOG:
            if provider.provider_id in provider_ids:
                raise SettingsValidationError("prompt provider catalog contains a duplicate id")
            provider_ids.add(provider.provider_id)
            model_ids: set[str] = set()
            for model in provider.models:
                if model.model_id in model_ids:
                    raise SettingsValidationError(
                        "prompt provider catalog contains a duplicate model id"
                    )
                model_ids.add(model.model_id)

    @field_validator(
        "ADRIE_AUTH_SECRET",
        "ADRIE_AUTH_GOOGLE_CLIENT_ID",
        "ADRIE_AUTH_GOOGLE_CLIENT_SECRET",
        "ADRIE_AUTH_GOOGLE_DOMAIN",
        "ADRIE_AUTH_GITHUB_CLIENT_ID",
        "ADRIE_AUTH_GITHUB_CLIENT_SECRET",
        "ADRIE_AUTH_GITHUB_ORG",
        "ADRIE_AUTH_DEV_USERNAME",
        "ADRIE_AUTH_DEV_PASSWORD",
        "ADRIE_AUTH_DEV_EMAIL",
        "ADRIE_SMTP_HOST",
        "ADRIE_SMTP_USERNAME",
        "ADRIE_SMTP_PASSWORD",
        "ADRIE_SMTP_FROM",
        "ADRIE_XENDIT_SECRET_KEY",
        "ADRIE_XENDIT_CALLBACK_TOKEN",
        "ADRIE_RENDERER_SANDBOX_CREDENTIAL",
        mode="before",
    )
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        """Compose passes `${VAR:-}` as an empty string; empty means not configured."""
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("ADRIE_SITE_ORIGIN")
    @classmethod
    def _origin(cls, value: str) -> str:
        """Compared exactly with the browser's Origin header, so keep only scheme://host[:port]."""
        scheme, _, rest = value.strip().partition("://")
        return f"{scheme.lower()}://{rest.split('/', 1)[0].lower()}"

    @property
    def cookie_secure(self) -> bool:
        return self.ADRIE_SITE_ORIGIN.startswith("https://")

    @property
    def email_codes_enabled(self) -> bool:
        return self.ADRIE_SMTP_HOST is not None and self.ADRIE_SMTP_FROM is not None

    @property
    def sign_in_ready(self) -> bool:
        """Everything a provider needs besides its own client: a secret, the DB, and mail."""
        return (
            self.ADRIE_AUTH_SECRET is not None
            and self.ADRIE_EDITOR_DATABASE_URL is not None
            and self.email_codes_enabled
        )

    @property
    def google_sign_in_enabled(self) -> bool:
        # Public sign-up ignores the domain rule, so it does not need a domain (billing 3.2).
        return self.sign_in_ready and None not in (
            self.ADRIE_AUTH_GOOGLE_CLIENT_ID,
            self.ADRIE_AUTH_GOOGLE_CLIENT_SECRET,
            "public" if self.ADRIE_AUTH_PUBLIC_SIGNUP else self.ADRIE_AUTH_GOOGLE_DOMAIN,
        )

    @property
    def github_sign_in_enabled(self) -> bool:
        return self.sign_in_ready and None not in (
            self.ADRIE_AUTH_GITHUB_CLIENT_ID,
            self.ADRIE_AUTH_GITHUB_CLIENT_SECRET,
            "public" if self.ADRIE_AUTH_PUBLIC_SIGNUP else self.ADRIE_AUTH_GITHUB_ORG,
        )

    @property
    def password_sign_in_enabled(self) -> bool:
        """The env username and password; no mail needed, since no code is sent."""
        return None not in (
            self.ADRIE_AUTH_SECRET,
            self.ADRIE_AUTH_DEV_USERNAME,
            self.ADRIE_AUTH_DEV_PASSWORD,
            self.ADRIE_AUTH_DEV_EMAIL,
        )

    @property
    def billing_enabled(self) -> bool:
        return (
            self.ADRIE_XENDIT_SECRET_KEY is not None
            and self.ADRIE_XENDIT_CALLBACK_TOKEN is not None
            and self.ADRIE_EDITOR_DATABASE_URL is not None
        )

    @property
    def prompt_provider_secrets(self) -> dict[str, SecretStr]:
        """Worker-only credential map keyed by catalog credential_id."""
        return dict(self.ADRIE_PROMPT_PROVIDER_SECRETS)

    @property
    def account_vault_key(self) -> str | None:
        """The source-account vault key, when the editor database is configured too."""
        if self.ADRIE_ACCOUNT_VAULT_KEY is None or self.ADRIE_EDITOR_DATABASE_URL is None:
            return None
        return self.ADRIE_ACCOUNT_VAULT_KEY.get_secret_value().strip() or None

    @property
    def openrouter_api_key(self) -> str | None:
        """The OpenRouter key for vision and Jev; attribution refuses to start without it."""
        return _secret(self.ADRIE_OPENROUTER_API_KEY)

    @property
    def renderer_enabled(self) -> bool:
        """Whether a private renderer is fully configured; absence only degrades."""
        return (
            self.ADRIE_RENDERER_INTERNAL_URL is not None
            and self.ADRIE_RENDERER_INTERNAL_CREDENTIAL is not None
        )


def _secret(value: SecretStr | None) -> str | None:
    return (value.get_secret_value().strip() or None) if value is not None else None
