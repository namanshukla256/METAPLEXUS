const FALLBACK_RUNTIME_CONFIG = Object.freeze({
  hardware_profile: "custom",
  cpu_cores: 1,
  memory_gb: null,
});

export function cloneRuntimeConfig(config = FALLBACK_RUNTIME_CONFIG) {
  return {
    hardware_profile: config?.hardware_profile || FALLBACK_RUNTIME_CONFIG.hardware_profile,
    cpu_cores: Number(config?.cpu_cores) > 0 ? Number(config.cpu_cores) : FALLBACK_RUNTIME_CONFIG.cpu_cores,
    memory_gb: config?.memory_gb === null || config?.memory_gb === undefined || config?.memory_gb === ""
      ? null
      : Number(config.memory_gb),
  };
}

export function getRuntimeConfigForProfile(runtimeOptions, profile) {
  return cloneRuntimeConfig(
    runtimeOptions?.presets?.[profile] ||
    runtimeOptions?.default_config ||
    FALLBACK_RUNTIME_CONFIG,
  );
}

export function updateRuntimeField(config, field, value) {
  const next = cloneRuntimeConfig(config);
  next.hardware_profile = "custom";
  if (field === "cpu_cores") {
    next.cpu_cores = Math.max(1, Number.parseInt(value, 10) || 1);
    return next;
  }
  if (field === "memory_gb") {
    next.memory_gb = value === "" ? null : Math.max(1, Number.parseInt(value, 10) || 1);
    return next;
  }
  return next;
}

export function formatHardwareProfile(profile) {
  const value = profile || "custom";
  return value.charAt(0).toUpperCase() + value.slice(1);
}

export function formatRuntimeSummary(config) {
  const runtimeConfig = cloneRuntimeConfig(config);
  const memoryLabel = runtimeConfig.memory_gb ? `${runtimeConfig.memory_gb} GB RAM` : "No memory cap";
  return `${runtimeConfig.cpu_cores} CPU • ${memoryLabel}`;
}
