"""Settings page: runtime overrides of .env, component defaults, integration status."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, RootModel, StrictBool, StrictFloat, StrictInt, StringConstraints

from app.models.base import ApiModel

SettingKind = Literal["string", "int", "float", "bool", "list", "secret", "select", "multiselect", "url"]
SettingSource = Literal["default", "env", "ui"]
IntegrationState = Literal["ok", "warning", "error", "off"]

# Values a client may send: scalars or short string lists (no nested objects)
ShortStr = Annotated[str, StringConstraints(max_length=300)]
SettingValue = StrictBool | StrictInt | StrictFloat | ShortStr | Annotated[list[ShortStr], Field(max_length=50)]
SettingKey = Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]{1,63}$")]

# Component defaults: scalar props only
ComponentName = Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Za-z0-9]{1,63}$")]
PropName = Annotated[str, StringConstraints(pattern=r"^[a-z][A-Za-z0-9]{0,63}$")]
PropValue = (
    StrictBool
    | StrictInt
    | Annotated[float, Field(allow_inf_nan=False)]
    | Annotated[str, StringConstraints(max_length=120, pattern=r"^[^\x00-\x1f\x7f]*$")]
)


class SettingField(ApiModel):
    key: str
    section: str
    kind: SettingKind
    value: SettingValue | None = Field(default=None, description="Current value; always null for secrets")
    env_value: SettingValue | None = Field(default=None, description="Value from .env / default (not for secrets)")
    is_set: bool = Field(description="Secrets: a non-empty value is configured")
    source: SettingSource
    live: bool = Field(description="Applied without restart")
    restart_pending: bool = False
    options: list[str] | None = None
    min: float | None = None
    max: float | None = None


class SettingsSection(ApiModel):
    id: str
    fields: list[SettingField]


class InfrastructureItem(ApiModel):
    key: str
    value: str


class IntegrationStatus(ApiModel):
    id: str
    state: IntegrationState
    detail: str


class SettingsState(ApiModel):
    sections: list[SettingsSection]
    infrastructure: list[InfrastructureItem]
    integrations: list[IntegrationStatus]
    secrets_writable: bool
    restart_required: list[str]


class SettingsUpdate(ApiModel):
    """`null` removes the override (value from .env again)."""

    values: dict[SettingKey, SettingValue | None] = Field(min_length=1, max_length=60)


class SettingsEvent(ApiModel):
    id: int
    at: datetime
    actor: str
    scope: Literal["settings", "components"]
    action: Literal["update", "reset"]
    keys: list[str]


class ComponentDefaults(RootModel[dict[str, dict[str, bool | int | float | str]]]):
    """Default prop values per component name."""


class ComponentDefaultsUpdate(ApiModel):
    """Replaces all defaults of one component; an empty map removes them."""

    values: dict[PropName, PropValue] = Field(max_length=40)
