export function CompositionOverview({ topTaxa, classificationOverview }) {
  if (!topTaxa?.length) return null;

  const high = topTaxa.filter((t) => t.percent_of_reads >= 25);
  const medium = topTaxa.filter((t) => t.percent_of_reads >= 5 && t.percent_of_reads < 25);
  const low = topTaxa.filter((t) => t.percent_of_reads > 0 && t.percent_of_reads < 5);

  return (
    <div className="composition-overview">
      {classificationOverview && <p className="overview-text">{classificationOverview}</p>}

      <div className="overview-heading">Composition overview:</div>

      {high.length > 0 && (
        <div className="tier-section">
          <span className="tier-label tier-high">
            High Abundance ({high.length}):
          </span>
          <span className="tier-organisms">
            {high.map((t) => t.taxon_name).join(", ")}
          </span>
        </div>
      )}

      {medium.length > 0 && (
        <div className="tier-section">
          <span className="tier-label tier-medium">
            Medium Abundance ({medium.length}):
          </span>
          <span className="tier-organisms">
            {medium.map((t) => t.taxon_name).join(", ")}
          </span>
        </div>
      )}

      {low.length > 0 && (
        <div className="tier-section">
          <span className="tier-label tier-low">
            Low Abundance ({low.length}):
          </span>
          <span className="tier-organisms">
            {low.map((t) => t.taxon_name).join(", ")}
          </span>
        </div>
      )}
    </div>
  );
}
