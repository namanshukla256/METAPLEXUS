from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from app.core.config import Settings
from app.core.enums import HardwareProfile
from app.core.errors import ApiError
from app.db.models import Job
from app.schemas.runtime import JobRuntimeConfig, JobRuntimeConfigInput, RuntimeOptionsResponse


PRESET_CONFIGS: dict[HardwareProfile, dict[str, int | None]] = {
    HardwareProfile.LOW: {"cpu_cores": 2, "memory_gb": 4},
    HardwareProfile.STANDARD: {"cpu_cores": 4, "memory_gb": 8},
    HardwareProfile.HIGH: {"cpu_cores": 8, "memory_gb": 16},
}


def get_default_runtime_config(settings: Settings) -> JobRuntimeConfig:
    return JobRuntimeConfig(
        hardware_profile=HardwareProfile.CUSTOM,
        cpu_cores=max(1, settings.kraken2_threads),
        memory_gb=None,
    )


def get_runtime_presets(settings: Settings) -> dict[str, JobRuntimeConfig]:
    default_config = get_default_runtime_config(settings)
    presets: dict[str, JobRuntimeConfig] = {
        profile.value: JobRuntimeConfig(hardware_profile=profile, **values)
        for profile, values in PRESET_CONFIGS.items()
    }
    presets[HardwareProfile.CUSTOM.value] = default_config
    return presets


def get_runtime_options(settings: Settings) -> RuntimeOptionsResponse:
    return RuntimeOptionsResponse(
        default_config=get_default_runtime_config(settings),
        presets=get_runtime_presets(settings),
    )


def validate_runtime_config_input(
    payload: Any,
    *,
    field_name: str = "runtime_config",
) -> JobRuntimeConfigInput:
    try:
        return JobRuntimeConfigInput.model_validate(payload)
    except ValidationError as exc:
        raise ApiError(
            status_code=400,
            code="validation_error",
            message=f"`{field_name}` is invalid.",
            details={"errors": exc.errors()},
        ) from exc


def parse_runtime_config_json(payload: str | None) -> JobRuntimeConfigInput | None:
    if payload is None or not payload.strip():
        return None
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_json",
            message="`runtime_config_json` is not valid JSON.",
        ) from exc
    return validate_runtime_config_input(parsed, field_name="runtime_config_json")


def _profile_from_input(
    runtime_input: JobRuntimeConfigInput | None,
    default_config: JobRuntimeConfig,
) -> HardwareProfile:
    if runtime_input is None or runtime_input.hardware_profile is None:
        return default_config.hardware_profile
    return runtime_input.hardware_profile


def resolve_runtime_config(
    settings: Settings,
    runtime_input: JobRuntimeConfigInput | dict[str, Any] | None = None,
) -> JobRuntimeConfig:
    if runtime_input is not None and not isinstance(runtime_input, JobRuntimeConfigInput):
        runtime_input = validate_runtime_config_input(runtime_input)
    default_config = get_default_runtime_config(settings)
    if runtime_input is None:
        return default_config

    selected_profile = _profile_from_input(runtime_input, default_config)
    preset_config = get_runtime_presets(settings).get(selected_profile.value, default_config)
    resolved = preset_config.model_copy(deep=True)
    resolved.hardware_profile = selected_profile

    if "cpu_cores" in runtime_input.model_fields_set and runtime_input.cpu_cores is not None:
        resolved.cpu_cores = runtime_input.cpu_cores
    if "memory_gb" in runtime_input.model_fields_set:
        resolved.memory_gb = runtime_input.memory_gb

    override_differs = any(
        (
            "cpu_cores" in runtime_input.model_fields_set and runtime_input.cpu_cores is not None and runtime_input.cpu_cores != preset_config.cpu_cores,
            "memory_gb" in runtime_input.model_fields_set and runtime_input.memory_gb != preset_config.memory_gb,
        )
    )
    if override_differs:
        resolved.hardware_profile = HardwareProfile.CUSTOM
    return resolved


def get_job_runtime_config(job: Job, settings: Settings) -> JobRuntimeConfig:
    if job.runtime_config is None:
        return get_default_runtime_config(settings)
    try:
        return JobRuntimeConfig.model_validate(job.runtime_config)
    except ValidationError:
        return get_default_runtime_config(settings)
