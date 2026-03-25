from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import HardwareProfile


class RuntimeModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class JobRuntimeConfig(RuntimeModel):
    hardware_profile: HardwareProfile
    cpu_cores: int = Field(ge=1, le=128)
    memory_gb: int | None = Field(default=None, ge=1, le=1024)


class JobRuntimeConfigInput(RuntimeModel):
    hardware_profile: HardwareProfile | None = None
    cpu_cores: int | None = Field(default=None, ge=1, le=128)
    memory_gb: int | None = Field(default=None, ge=1, le=1024)


class RuntimeOptionsResponse(RuntimeModel):
    default_config: JobRuntimeConfig
    presets: dict[str, JobRuntimeConfig]
