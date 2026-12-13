import { describe, expect, it } from "vitest";
import { createBatchResultsCsv, createBatchTemplateCsv } from "./batchCsv.js";

describe("batch CSV helpers", () => {
  it("creates a UTF-8 template with the optional reference column and feature headers", () => {
    expect(createBatchTemplateCsv(["mean radius", "worst area"]))
      .toBe('\uFEFF"patient_code","mean radius","worst area"\r\n');
  });

  it("exports prediction results and protects spreadsheet formula-like values", () => {
    const csv = createBatchResultsCsv({
      rows: [{
        row_number: 2,
        patient_code: "=HYPERLINK(\"bad\")",
        input: { "mean radius": "14.2" },
        status: "predicted",
        predicted_diagnosis: "benign",
        probability: 0.04,
        risk_band: "low",
        assessment_id: 7,
      }],
    }, ["mean radius"]);

    expect(csv).toContain('"source_row","patient_code","mean radius","status"');
    expect(csv).toContain(`"'=HYPERLINK(""bad"")","14.2","predicted","benign","0.04","low","7",""`);
  });
});
