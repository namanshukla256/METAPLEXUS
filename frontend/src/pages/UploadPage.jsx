import { startTransition, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { BatchSampleTable } from "../components/BatchSampleTable";
import { EmptyState } from "../components/EmptyState";
import { FileCard } from "../components/FileCard";
import { UploadDropzone } from "../components/UploadDropzone";
import { useBatchCreateMutation, useCreateJobMutation, useDatabasesQuery } from "../hooks/queries";
import { analyseBatchFiles, analyseSelectedFiles } from "../lib/upload";

const sampleTypes = ["Control", "Environmental", "Clinical", "Rumen", "Gut", "Virome", "Other"];
const hostOptions = ["None", "Human", "Cattle", "Mouse", "Custom"];

export function UploadPage() {
  const navigate = useNavigate();
  const databasesQuery = useDatabasesQuery();
  const createJobMutation = useCreateJobMutation();
  const batchMutation = useBatchCreateMutation();
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [mode, setMode] = useState("single");
  const [analysisTools, setAnalysisTools] = useState(["kraken2"]);
  const [formValues, setFormValues] = useState({
    sample_name: "",
    sample_type: "Control",
    host_label: "None",
    notes: "",
    database_key: "",
  });

  // Batch state
  const [batchMetadata, setBatchMetadata] = useState([]);
  const [sharedDefaults, setSharedDefaults] = useState({ sample_type: "WGS", host_label: "None", database_key: "", analysis_tools: ["kraken2"] });
  const [batchResult, setBatchResult] = useState(null);

  const analysis = useMemo(() => analyseSelectedFiles(selectedFiles), [selectedFiles]);
  const batchAnalysis = useMemo(() => analyseBatchFiles(selectedFiles), [selectedFiles]);

  const hasKraken2 = analysisTools.includes("kraken2");
  const hasEsviritu = analysisTools.includes("esviritu");
  const esvirituAvailable = databasesQuery.data?.esviritu_available ?? false;

  function toggleTool(tool) {
    setAnalysisTools((prev) => {
      if (prev.includes(tool)) {
        const next = prev.filter((t) => t !== tool);
        return next.length > 0 ? next : prev; // at least one must be selected
      }
      return [...prev, tool];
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
        analysis_tools: sharedDefaults.analysis_tools,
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

  const canSingleSubmit =
    analysis.canSubmit &&
    formValues.sample_name.trim() &&
    (hasKraken2 ? formValues.database_key : true) &&
    analysisTools.length > 0 &&
    !createJobMutation.isPending;

  const canBatchSubmit =
    batchAnalysis.pairs.length > 0 &&
    batchMetadata.every((m) => m.sample_name && (hasKraken2 ? m.database_key : true)) &&
    !batchMutation.isPending;

  if (databasesQuery.isLoading) {
    return <div className="panel-note">Loading configured databases...</div>;
  }

  // Only block if Kraken2 is selected and no databases exist
  if (hasKraken2 && !databasesQuery.data?.items?.length) {
    return (
      <EmptyState
        title="No Kraken2 databases found"
        description="Place an extracted Kraken2 database under the configured data root, then reload this page."
      />
    );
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
                <strong>{analysis.inputType === "paired_end" ? "Paired-end" : analysis.inputType === "single_end" ? "Single-end" : "Waiting"}</strong>
              </div>
              <div className="sequence-row">
                <span>Pair validation</span>
                <strong>{analysis.errors.length ? "Needs attention" : analysis.items.length ? "Passed" : "Pending"}</strong>
              </div>
              <div className="sequence-row">
                <span>Analysis tools</span>
                <strong>{analysisTools.map(t => t === "kraken2" ? "Kraken2" : "EsViritu").join(", ")}</strong>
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
