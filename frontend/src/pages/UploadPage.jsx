import { startTransition, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { BatchSampleTable } from "../components/BatchSampleTable";
import { FileCard } from "../components/FileCard";
import { UploadDropzone } from "../components/UploadDropzone";
import { NewProjectModal } from "../components/NewProjectModal";
import {
  useBatchCreateMutation,
  useCreateJobMutation,
  useDatabasesQuery,
  useProjectsQuery,
  useRuntimeOptionsQuery,
} from "../hooks/queries";
import {
  cloneRuntimeConfig,
  formatHardwareProfile,
  formatRuntimeSummary,
  getRuntimeConfigForProfile,
  updateRuntimeField,
} from "../lib/runtimeConfig";
import { analyseBatchFiles, analyseSelectedFiles } from "../lib/upload";

const sampleTypes = ["Control", "Environmental", "Clinical", "Rumen", "Gut", "Virome", "Other"];
const hostOptions = ["None", "Human", "Cattle", "Mouse", "Custom"];

export function UploadPage() {
  const navigate = useNavigate();
  const databasesQuery = useDatabasesQuery();
  const runtimeOptionsQuery = useRuntimeOptionsQuery();
  const createJobMutation = useCreateJobMutation();
  const batchMutation = useBatchCreateMutation();
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [mode, setMode] = useState("single");
  const [readType, setReadType] = useState("short"); // "short" or "long"
  const projectsQuery = useProjectsQuery();
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [projectModalOpen, setProjectModalOpen] = useState(false);
  const [analysisTools, setAnalysisTools] = useState(["kraken2"]);
  const [runtimeSeeded, setRuntimeSeeded] = useState(false);
  const [formValues, setFormValues] = useState({
    sample_name: "",
    sample_type: "Control",
    host_label: "None",
    notes: "",
    database_key: "",
  });
  const [singleRuntimeConfig, setSingleRuntimeConfig] = useState(() => cloneRuntimeConfig());

  // Batch state
  const [batchMetadata, setBatchMetadata] = useState([]);
  const [sharedDefaults, setSharedDefaults] = useState({
    sample_type: "WGS",
    host_label: "None",
    database_key: "",
    analysis_tools: ["kraken2"],
    runtime_config: cloneRuntimeConfig(),
  });
  const [batchResult, setBatchResult] = useState(null);

  const analysis = useMemo(() => analyseSelectedFiles(selectedFiles), [selectedFiles]);
  const batchAnalysis = useMemo(() => analyseBatchFiles(selectedFiles), [selectedFiles]);

  const hasKraken2 = analysisTools.includes("kraken2");
  const hasEsviritu = analysisTools.includes("esviritu");
  const esvirituAvailable = databasesQuery.data?.esviritu_available ?? false;

  function toggleTool(tool) {
    setAnalysisTools((prev) => {
      const next = prev.includes(tool)
        ? prev.filter((t) => t !== tool)
        : [...prev, tool];
      if (next.length === 0) return prev; // at least one must be selected
      // Sync into batch metadata if in batch mode
      if (mode === "batch") {
        setBatchMetadata((rows) => rows.map((r) => ({ ...r, analysis_tools: next })));
      }
      return next;
    });
  }

  // Auto-detect mode
  useEffect(() => {
    if (selectedFiles.length > 2) {
      setMode("batch");
      const pairs = batchAnalysis.pairs;
      const defaultDb = databasesQuery.data?.items?.[0]?.key || "";
      setBatchMetadata(pairs.map((p) => ({
        sample_name: p.name,
        sample_type: sharedDefaults.sample_type,
        host_label: sharedDefaults.host_label,
        database_key: defaultDb,
        analysis_tools: analysisTools,
        runtime_config: cloneRuntimeConfig(sharedDefaults.runtime_config),
        read_1_filename: p.r1?.name || "",
        read_2_filename: p.r2?.name || null,
      })));
    } else {
      setMode("single");
    }
  }, [selectedFiles.length, batchAnalysis.pairs.length]);

  useEffect(() => {
    if (!formValues.database_key && databasesQuery.data?.items?.length) {
      setFormValues((c) => ({ ...c, database_key: c.database_key || databasesQuery.data.items[0].key }));
    }
    if (!sharedDefaults.database_key && databasesQuery.data?.items?.length) {
      setSharedDefaults((c) => ({ ...c, database_key: c.database_key || databasesQuery.data.items[0].key }));
    }
  }, [databasesQuery.data]);

  useEffect(() => {
    if (mode === "single" && !formValues.sample_name && analysis.sampleNameSuggestion) {
      setFormValues((c) => ({ ...c, sample_name: c.sample_name || analysis.sampleNameSuggestion }));
    }
  }, [analysis.sampleNameSuggestion, formValues.sample_name, mode]);

  useEffect(() => {
    if (!runtimeOptionsQuery.data || runtimeSeeded) {
      return;
    }
    const defaultRuntimeConfig = cloneRuntimeConfig(runtimeOptionsQuery.data.default_config);
    setSingleRuntimeConfig(defaultRuntimeConfig);
    setSharedDefaults((current) => ({
      ...current,
      runtime_config: cloneRuntimeConfig(defaultRuntimeConfig),
    }));
    setRuntimeSeeded(true);
  }, [runtimeOptionsQuery.data, runtimeSeeded]);

  function updateField(e) {
    const { name, value } = e.target;
    setFormValues((c) => ({ ...c, [name]: value }));
  }

  async function handleSingleSubmit(e) {
    e.preventDefault();
    const formData = new FormData();
    formData.set("sample_name", formValues.sample_name.trim());
    formData.set("sample_type", formValues.sample_type);
    formData.set("host_label", formValues.host_label);
    formData.set("notes", formValues.notes);
    formData.set("database_key", formValues.database_key);
    formData.set("analysis_tools", analysisTools.join(","));
    formData.set("runtime_config_json", JSON.stringify(singleRuntimeConfig));
    if (selectedProjectId) formData.set("project_id", selectedProjectId);
    if (readType === "long") formData.set("input_type", "long_read");
    formData.set("read_1", analysis.fileMap.read_1 || analysis.fileMap.read_2);
    if (analysis.fileMap.read_2) formData.set("read_2", analysis.fileMap.read_2);
    await createJobMutation.mutateAsync(formData);
    startTransition(() => navigate("/jobs"));
  }

  async function handleBatchSubmit() {
    const formData = new FormData();
    for (const file of selectedFiles) {
      formData.append("files", file);
    }
    formData.set("samples_json", JSON.stringify(batchMetadata));
    try {
      const result = await batchMutation.mutateAsync(formData);
      setBatchResult(result);
      if (result.total_errors === 0) {
        startTransition(() => navigate("/jobs"));
      }
    } catch {
      // error handled by mutation state
    }
  }

  // For long reads, a single valid FASTQ file is enough (no R1/R2 pairing needed)
  const filesReady = readType === "long"
    ? analysis.items.length === 1 && analysis.items[0].state === "valid"
    : analysis.canSubmit;

  const canSingleSubmit =
    filesReady &&
    formValues.sample_name.trim() &&
    (hasKraken2 ? formValues.database_key : true) &&
    analysisTools.length > 0 &&
    !createJobMutation.isPending;

  const canBatchSubmit =
    batchAnalysis.pairs.length > 0 &&
    batchMetadata.every((m) => m.sample_name && (hasKraken2 ? m.database_key : true)) &&
    !batchMutation.isPending;
  const krakenDbMissing = hasKraken2 && !databasesQuery.data?.items?.length;

  if (databasesQuery.isLoading || runtimeOptionsQuery.isLoading) {
    return <div className="panel-note">Loading configured analysis options...</div>;
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-title">FASTQ Files</div>
        <UploadDropzone onFilesSelected={(files) => { setSelectedFiles(Array.from(files || [])); setBatchResult(null); }} />
        <div className="panel-note">
          Drop 1-2 files for single sample, or multiple paired files for batch upload.
        </div>
      </section>

      <section className="panel">
        <div className="panel-title">Project</div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <select
            className="select-input"
            value={selectedProjectId}
            onChange={(e) => {
              if (e.target.value === "__new__") { setProjectModalOpen(true); return; }
              setSelectedProjectId(e.target.value);
            }}
            style={{ flex: 1 }}
          >
            <option value="">No project</option>
            {(projectsQuery.data?.items || []).map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
            <option value="__new__">+ New Project</option>
          </select>
        </div>
        <NewProjectModal
          open={projectModalOpen}
          onClose={() => setProjectModalOpen(false)}
          onCreated={(p) => setSelectedProjectId(String(p.id))}
        />
      </section>

      <section className="panel">
        <div className="panel-title">Analysis Tools</div>
        <div className="tool-selector">
          <label className="tool-toggle">
            <input
              type="checkbox"
              checked={hasKraken2}
              onChange={() => toggleTool("kraken2")}
            />
            <span className="tool-toggle-label">Kraken2</span>
            <span className="tool-toggle-desc">Taxonomic classification</span>
          </label>
          <label className={`tool-toggle${!esvirituAvailable ? " disabled" : ""}`}>
            <input
              type="checkbox"
              checked={hasEsviritu}
              onChange={() => toggleTool("esviritu")}
              disabled={!esvirituAvailable}
            />
            <span className="tool-toggle-label">EsViritu</span>
            <span className="tool-toggle-desc">
              {esvirituAvailable ? "Viral detection & quantification" : "Database not configured"}
            </span>
          </label>
        </div>
        {krakenDbMissing && (
          <div className="message-block info" role="status">
            No Kraken2 databases found. Switch to EsViritu-only mode or add a Kraken2 database under the configured data root.
          </div>
        )}
        <div className="panel-title" style={{ marginTop: 16 }}>Read Type</div>
        <div className="tool-selector">
          <label className="tool-toggle">
            <input type="radio" name="readType" checked={readType === "short"} onChange={() => setReadType("short")} />
            <span className="tool-toggle-label">Short Read</span>
            <span className="tool-toggle-desc">Illumina paired-end or single-end</span>
          </label>
          <label className="tool-toggle">
            <input type="radio" name="readType" checked={readType === "long"} onChange={() => setReadType("long")} />
            <span className="tool-toggle-label">Long Read</span>
            <span className="tool-toggle-desc">ONT / PacBio single file</span>
          </label>
        </div>
      </section>

      {mode === "batch" ? (
        <>
          <section className="panel">
            <div className="panel-title-row">
              <div className="panel-title">Batch Upload — {batchAnalysis.pairs.length} sample{batchAnalysis.pairs.length !== 1 ? "s" : ""} detected</div>
            </div>
            {batchAnalysis.unpaired.length > 0 && (
              <div className="message-block danger">
                {batchAnalysis.unpaired.length} file(s) could not be paired and will be skipped.
              </div>
            )}
            <BatchSampleTable
              pairs={batchAnalysis.pairs}
              metadata={batchMetadata}
              onChange={setBatchMetadata}
              sharedDefaults={sharedDefaults}
              onSharedChange={setSharedDefaults}
              databases={databasesQuery.data?.items || []}
              runtimeOptions={runtimeOptionsQuery.data}
            />
          </section>

          {batchResult && batchResult.total_errors > 0 && (
            <section className="panel">
              <div className="panel-title">Submission Results</div>
              <div className="message-block info">{batchResult.total_created} created, {batchResult.total_errors} errors</div>
              {batchResult.errors.map((e, i) => (
                <div key={i} className="message-block danger">{e.sample_name}: {e.error}</div>
              ))}
            </section>
          )}

          {batchMutation.isError && (
            <div className="message-block danger">{batchMutation.error.message}</div>
          )}

          <button className="primary-button" type="button" disabled={!canBatchSubmit} onClick={handleBatchSubmit}>
            {batchMutation.isPending ? "Submitting..." : `Submit ${batchAnalysis.pairs.length} samples`}
          </button>
        </>
      ) : (
        <section className="content-grid align-start">
          <form className="panel stack-grid" onSubmit={handleSingleSubmit}>
            {analysis.items.length > 0 && (
              <div className="file-grid">
                {analysis.items.map((item) => (
                  <FileCard key={item.id} item={item} />
                ))}
              </div>
            )}
            {analysis.errors.length > 0 && (
              <div className="message-block danger" role="alert">
                {analysis.errors.map((error) => <div key={error}>{error}</div>)}
              </div>
            )}
            <div className="form-grid">
              <label className="field">
                <span className="field-label">Sample name</span>
                <input className="text-input" name="sample_name" value={formValues.sample_name} onChange={updateField} />
              </label>
              {hasKraken2 && (
                <label className="field">
                  <span className="field-label">Database</span>
                  <select className="select-input" name="database_key" value={formValues.database_key} onChange={updateField}>
                    {(databasesQuery.data?.items || []).map((d) => <option key={d.key} value={d.key}>{d.label}</option>)}
                  </select>
                </label>
              )}
              <label className="field">
                <span className="field-label">Sample type</span>
                <select className="select-input" name="sample_type" value={formValues.sample_type} onChange={updateField}>
                  {sampleTypes.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
              </label>
              <label className="field">
                <span className="field-label">Host label</span>
                <select className="select-input" name="host_label" value={formValues.host_label} onChange={updateField}>
                  {hostOptions.map((h) => <option key={h} value={h}>{h}</option>)}
                </select>
              </label>
            </div>
            <label className="field">
              <span className="field-label">Notes</span>
              <textarea className="textarea-input" name="notes" value={formValues.notes} onChange={updateField} />
            </label>
            <div className="panel-title">Hardware / Runtime</div>
            <div className="form-grid">
              <label className="field">
                <span className="field-label">Hardware profile</span>
                <select
                  aria-label="Hardware profile"
                  className="select-input"
                  value={singleRuntimeConfig.hardware_profile}
                  onChange={(e) => setSingleRuntimeConfig(getRuntimeConfigForProfile(runtimeOptionsQuery.data, e.target.value))}
                >
                  {Object.keys(runtimeOptionsQuery.data?.presets || {}).map((profile) => (
                    <option key={profile} value={profile}>{formatHardwareProfile(profile)}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span className="field-label">CPU cores</span>
                <input
                  aria-label="CPU cores"
                  className="text-input"
                  inputMode="numeric"
                  min="1"
                  type="number"
                  value={singleRuntimeConfig.cpu_cores}
                  onChange={(e) => setSingleRuntimeConfig((current) => updateRuntimeField(current, "cpu_cores", e.target.value))}
                />
              </label>
              <label className="field">
                <span className="field-label">Memory limit (GB)</span>
                <input
                  aria-label="Memory limit"
                  className="text-input"
                  inputMode="numeric"
                  min="1"
                  placeholder="No limit"
                  type="number"
                  value={singleRuntimeConfig.memory_gb ?? ""}
                  onChange={(e) => setSingleRuntimeConfig((current) => updateRuntimeField(current, "memory_gb", e.target.value))}
                />
              </label>
            </div>
            {createJobMutation.isError && (
              <div className="message-block danger">{createJobMutation.error.message}</div>
            )}
            <button className="primary-button full-width" type="submit" disabled={!canSingleSubmit}>
              {createJobMutation.isPending ? "Submitting..." : "Submit analysis"}
            </button>
          </form>

          <section className="panel emphasis-panel">
            <div className="panel-title">Submission Preview</div>
            <div className="sequence-list">
              <div className="sequence-row">
                <span>Input mode</span>
                <strong>{readType === "long" ? "Long read" : analysis.inputType === "paired_end" ? "Paired-end" : analysis.inputType === "single_end" ? "Single-end" : "Waiting"}</strong>
              </div>
              <div className="sequence-row">
                <span>Pair validation</span>
                <strong>{analysis.errors.length ? "Needs attention" : analysis.items.length ? "Passed" : "Pending"}</strong>
              </div>
              <div className="sequence-row">
                <span>Analysis tools</span>
                <strong>{analysisTools.map(t => t === "kraken2" ? "Kraken2" : "EsViritu").join(", ")}</strong>
              </div>
              <div className="sequence-row">
                <span>Hardware profile</span>
                <strong>{formatHardwareProfile(singleRuntimeConfig.hardware_profile)}</strong>
              </div>
              <div className="sequence-row">
                <span>Runtime</span>
                <strong>{formatRuntimeSummary(singleRuntimeConfig)}</strong>
              </div>
              {hasKraken2 && (
                <div className="sequence-row">
                  <span>Database</span>
                  <strong>{formValues.database_key || "Not selected"}</strong>
                </div>
              )}
            </div>
          </section>
        </section>
      )}
    </div>
  );
}
