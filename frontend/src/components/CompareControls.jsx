const ranks = ["species", "genus", "family", "order", "class", "phylum"];
const yModes = [
  { value: "relative", label: "Relative Abundance" },
  { value: "reads", label: "Reads" },
  { value: "normalized", label: "Normalized" },
];

export function CompareControls({
  rank, onRankChange,
  minPercent, onMinPercentChange,
  limit, onLimitChange,
  yAxisMode, onYAxisModeChange,
  onExport, onSaveImage,
}) {
  return (
    <section className="panel compare-controls">
      <div className="compare-control-group">
        <div className="compare-control-label">Taxonomic Rank</div>
        <div className="compare-rank-group">
          {ranks.map((r) => (
            <button
              key={r}
              type="button"
              className={`compare-rank-btn${rank === r ? " active" : ""}`}
              onClick={() => onRankChange(r)}
            >
              {r.charAt(0).toUpperCase() + r.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className="compare-control-group">
        <div className="compare-control-label">Min. Percent: {minPercent}%</div>
        <input
          className="compare-slider"
          type="range"
          min="0"
          max="30"
          step="0.5"
          value={minPercent}
          onChange={(e) => onMinPercentChange(Number(e.target.value))}
        />
      </div>

      <div className="compare-control-group">
        <div className="compare-control-label">Taxa to show: {limit}</div>
        <input
          className="compare-slider"
          type="range"
          min="5"
          max="30"
          step="1"
          value={limit}
          onChange={(e) => onLimitChange(Number(e.target.value))}
        />
      </div>

      <div className="compare-control-group">
        <div className="compare-control-label">Y Axis</div>
        <div className="compare-rank-group">
          {yModes.map((m) => (
            <button
              key={m.value}
              type="button"
              className={`compare-rank-btn${yAxisMode === m.value ? " active" : ""}`}
              onClick={() => onYAxisModeChange(m.value)}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      <div className="compare-control-group compare-control-actions">
        <button className="secondary-button" type="button" onClick={onSaveImage}>Save Image</button>
        <button className="secondary-button" type="button" onClick={onExport}>Export CSV</button>
      </div>
    </section>
  );
}
