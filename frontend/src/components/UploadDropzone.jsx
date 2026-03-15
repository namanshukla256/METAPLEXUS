import { useRef, useState } from "react";

export function UploadDropzone({ onFilesSelected, disabled = false }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  function openPicker() {
    if (!disabled) {
      inputRef.current?.click();
    }
  }

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);
    if (disabled) {
      return;
    }
    onFilesSelected(event.dataTransfer.files);
  }

  return (
    <div
      className={`dropzone ${dragging ? "dragging" : ""} ${disabled ? "disabled" : ""}`}
      onClick={openPicker}
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled) {
          setDragging(true);
        }
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      role="button"
      tabIndex={0}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          openPicker();
        }
      }}
    >
      <input
        ref={inputRef}
        hidden
        multiple
        accept=".fastq,.fq,.fastq.gz,.fq.gz"
        type="file"
        onChange={(event) => onFilesSelected(event.target.files)}
      />
      <div className="dropzone-icon">+</div>
      <div className="dropzone-title">Drop FASTQ files here</div>
      <div className="dropzone-subtitle">or click to browse your local workspace</div>
      <div className="pill-row">
        <span className="inline-pill">.fastq / .fq</span>
        <span className="inline-pill">gz supported</span>
        <span className="inline-pill">R1 / R2 auto-detect</span>
      </div>
    </div>
  );
}
