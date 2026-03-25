import { cloneRuntimeConfig, formatHardwareProfile, getRuntimeConfigForProfile, updateRuntimeField } from "../lib/runtimeConfig";

const sampleTypes = ["WGS", "Virome", "16S+WGS"];
const hostOptions = ["None", "Bovine", "Human"];

export function BatchSampleTable({
  pairs,
  metadata,
  onChange,
  sharedDefaults,
  onSharedChange,
  databases,
  runtimeOptions,
}) {
  const sharedRuntimeConfig = cloneRuntimeConfig(sharedDefaults.runtime_config);

  function updateRow(index, field, value) {
    const updated = [...metadata];
    updated[index] = { ...updated[index], [field]: value };
    onChange(updated);
  }

  function applyToAll(field) {
    const value = sharedDefaults[field];
    if (!value) return;
    onChange(metadata.map((m) => ({ ...m, [field]: value })));
  }

  function updateRowRuntime(index, updater) {
    const updated = [...metadata];
    const current = cloneRuntimeConfig(updated[index]?.runtime_config || sharedRuntimeConfig);
    updated[index] = { ...updated[index], runtime_config: updater(current) };
    onChange(updated);
  }

  function updateSharedRuntime(updater) {
    onSharedChange({
      ...sharedDefaults,
      runtime_config: updater(sharedRuntimeConfig),
    });
  }

  function applyRuntimeToAll() {
    const runtimeConfig = cloneRuntimeConfig(sharedDefaults.runtime_config);
    onChange(metadata.map((m) => ({ ...m, runtime_config: cloneRuntimeConfig(runtimeConfig) })));
  }

  return (
    <div className="batch-table-wrapper">
      <div className="batch-shared-row">
        <span className="batch-shared-label">Apply to all:</span>
        <select
          className="select-input"
          value={sharedDefaults.sample_type}
          onChange={(e) => onSharedChange({ ...sharedDefaults, sample_type: e.target.value })}
        >
          {sampleTypes.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <button className="secondary-button" type="button" onClick={() => applyToAll("sample_type")}>Set Type</button>

        <select
          className="select-input"
          value={sharedDefaults.host_label}
          onChange={(e) => onSharedChange({ ...sharedDefaults, host_label: e.target.value })}
        >
          {hostOptions.map((h) => <option key={h} value={h}>{h}</option>)}
        </select>
        <button className="secondary-button" type="button" onClick={() => applyToAll("host_label")}>Set Host</button>

        <select
          className="select-input"
          value={sharedDefaults.database_key}
          onChange={(e) => onSharedChange({ ...sharedDefaults, database_key: e.target.value })}
        >
          <option value="">Select database</option>
          {databases.map((d) => <option key={d.key} value={d.key}>{d.label}</option>)}
        </select>
        <button className="secondary-button" type="button" onClick={() => applyToAll("database_key")}>Set DB</button>

        <select
          aria-label="Batch hardware profile"
          className="select-input"
          value={sharedRuntimeConfig.hardware_profile}
          onChange={(e) => updateSharedRuntime(() => getRuntimeConfigForProfile(runtimeOptions, e.target.value))}
        >
          {Object.keys(runtimeOptions?.presets || {}).map((profile) => (
            <option key={profile} value={profile}>{formatHardwareProfile(profile)}</option>
          ))}
        </select>
        <input
          aria-label="Batch CPU cores"
          className="text-input"
          inputMode="numeric"
          min="1"
          type="number"
          value={sharedRuntimeConfig.cpu_cores}
          onChange={(e) => updateSharedRuntime((current) => updateRuntimeField(current, "cpu_cores", e.target.value))}
        />
        <input
          aria-label="Batch memory limit"
          className="text-input"
          inputMode="numeric"
          min="1"
          placeholder="Memory GB"
          type="number"
          value={sharedRuntimeConfig.memory_gb ?? ""}
          onChange={(e) => updateSharedRuntime((current) => updateRuntimeField(current, "memory_gb", e.target.value))}
        />
        <button className="secondary-button" type="button" onClick={applyRuntimeToAll}>Set Runtime</button>
      </div>

      <div className="table-shell">
        <table className="data-table">
          <thead>
            <tr>
              <th>Sample Name</th>
              <th>R1 File</th>
              <th>R2 File</th>
              <th>Type</th>
              <th>Host</th>
              <th>Database</th>
              <th>Hardware</th>
              <th>CPU</th>
              <th>Memory</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {pairs.map((pair, i) => {
              const m = metadata[i] || {};
              const runtimeConfig = cloneRuntimeConfig(m.runtime_config || sharedRuntimeConfig);
              const hasKraken2 = (m.analysis_tools || ["kraken2"]).includes("kraken2");
              const valid = m.sample_name && (hasKraken2 ? m.database_key : true);
              return (
                <tr key={pair.name + i}>
                  <td>
                    <input
                      className="text-input batch-name-input"
                      value={m.sample_name || ""}
                      onChange={(e) => updateRow(i, "sample_name", e.target.value)}
                    />
                  </td>
                  <td className="mono" style={{ fontSize: "0.78rem" }}>{pair.r1?.name || "\u2014"}</td>
                  <td className="mono" style={{ fontSize: "0.78rem" }}>{pair.r2?.name || "Single-end"}</td>
                  <td>
                    <select className="select-input" value={m.sample_type || "WGS"} onChange={(e) => updateRow(i, "sample_type", e.target.value)}>
                      {sampleTypes.map((t) => <option key={t} value={t}>{t}</option>)}
                    </select>
                  </td>
                  <td>
                    <select className="select-input" value={m.host_label || "None"} onChange={(e) => updateRow(i, "host_label", e.target.value)}>
                      {hostOptions.map((h) => <option key={h} value={h}>{h}</option>)}
                    </select>
                  </td>
                  <td>
                    <select className="select-input" value={m.database_key || ""} onChange={(e) => updateRow(i, "database_key", e.target.value)}>
                      <option value="">Select...</option>
                      {databases.map((d) => <option key={d.key} value={d.key}>{d.label}</option>)}
                    </select>
                  </td>
                  <td>
                    <select
                      aria-label={`Hardware profile ${i + 1}`}
                      className="select-input"
                      value={runtimeConfig.hardware_profile}
                      onChange={(e) => updateRowRuntime(i, () => getRuntimeConfigForProfile(runtimeOptions, e.target.value))}
                    >
                      {Object.keys(runtimeOptions?.presets || {}).map((profile) => (
                        <option key={profile} value={profile}>{formatHardwareProfile(profile)}</option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <input
                      aria-label={`CPU cores ${i + 1}`}
                      className="text-input batch-name-input"
                      inputMode="numeric"
                      min="1"
                      type="number"
                      value={runtimeConfig.cpu_cores}
                      onChange={(e) => updateRowRuntime(i, (current) => updateRuntimeField(current, "cpu_cores", e.target.value))}
                    />
                  </td>
                  <td>
                    <input
                      aria-label={`Memory GB ${i + 1}`}
                      className="text-input batch-name-input"
                      inputMode="numeric"
                      min="1"
                      placeholder="None"
                      type="number"
                      value={runtimeConfig.memory_gb ?? ""}
                      onChange={(e) => updateRowRuntime(i, (current) => updateRuntimeField(current, "memory_gb", e.target.value))}
                    />
                  </td>
                  <td>{valid ? "\u2705" : "\u274C"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
