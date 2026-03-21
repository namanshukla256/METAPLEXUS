import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { useCreateProjectMutation } from "../hooks/queries";

function slugify(text) {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 128);
}

export function NewProjectModal({ open, onClose, onCreated }) {
  const createMutation = useCreateProjectMutation();
  const [name, setName] = useState("");
  const [handle, setHandle] = useState("");
  const [handleEdited, setHandleEdited] = useState(false);
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (open) {
      setName("");
      setHandle("");
      setHandleEdited(false);
      setDescription("");
      setError("");
    }
  }, [open]);

  function handleNameChange(e) {
    const val = e.target.value;
    setName(val);
    if (!handleEdited) {
      setHandle(slugify(val));
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (!name.trim() || !handle.trim()) {
      setError("Name and handle are required.");
      return;
    }
    try {
      const project = await createMutation.mutateAsync({ name: name.trim(), handle: handle.trim(), description: description.trim() || null });
      onCreated?.(project);
      onClose();
    } catch (err) {
      setError(err.message || "Failed to create project.");
    }
  }

  if (!open) return null;

  return createPortal(
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="panel-title">New Project</div>
          <button className="modal-close" type="button" onClick={onClose}>&times;</button>
        </div>
        <form onSubmit={handleSubmit}>
          {error && <div className="message-block danger">{error}</div>}
          <label className="field">
            <span className="field-label">Project Name</span>
            <input className="text-input" value={name} onChange={handleNameChange} autoFocus required />
          </label>
          <label className="field">
            <span className="field-label">Project Handle</span>
            <input
              className="text-input"
              value={handle}
              onChange={(e) => { setHandle(slugify(e.target.value)); setHandleEdited(true); }}
              required
              pattern="[a-z0-9][a-z0-9\-]*"
              title="Lowercase letters, numbers, and hyphens"
            />
          </label>
          <label className="field">
            <span className="field-label">Description</span>
            <textarea className="textarea-input" value={description} onChange={(e) => setDescription(e.target.value)} rows={3} />
          </label>
          <div className="button-row" style={{ marginTop: 12 }}>
            <button className="secondary-button" type="button" onClick={onClose}>Cancel</button>
            <button className="primary-button" type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? "Creating..." : "Create Project"}
            </button>
          </div>
        </form>
      </div>
    </div>,
    document.body,
  );
}
