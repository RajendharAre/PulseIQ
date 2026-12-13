import React from "react";

export default function ConfusionMatrix({ cm }) {
  return (
    <div className="cm" role="table" aria-label="Confusion matrix on held-out test set">
      <div />
      <div className="cm-axis">Predicted benign</div>
      <div className="cm-axis">Predicted malignant</div>
      <div className="cm-axis" style={{ writingMode: "vertical-rl", transform: "rotate(180deg)" }}>Actual benign</div>
      <div className="cm-cell cm-ok"><strong>{cm.tn}</strong>True negative</div>
      <div className="cm-cell cm-bad"><strong>{cm.fp}</strong>False positive</div>
      <div className="cm-axis" style={{ writingMode: "vertical-rl", transform: "rotate(180deg)" }}>Actual malignant</div>
      <div className="cm-cell cm-bad"><strong>{cm.fn}</strong>False negative (missed)</div>
      <div className="cm-cell cm-ok"><strong>{cm.tp}</strong>True positive</div>
    </div>
  );
}
