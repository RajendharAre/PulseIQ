import { describe, expect, it } from "vitest";
import { buildPredictionQuery } from "./predictionQuery.js";

describe("buildPredictionQuery", () => {
  it("includes the risk band and trimmed patient reference in server-side query params", () => {
    const params = new URLSearchParams(buildPredictionQuery({
      limit: 15,
      offset: 30,
      riskBand: "moderate",
      patientCode: "  Ref-42 ",
    }));

    expect(params.get("limit")).toBe("15");
    expect(params.get("offset")).toBe("30");
    expect(params.get("risk_band")).toBe("moderate");
    expect(params.get("patient_code")).toBe("Ref-42");
  });

  it("omits empty filters", () => {
    const params = new URLSearchParams(buildPredictionQuery({
      limit: 15,
      offset: 0,
      riskBand: "",
      patientCode: "   ",
    }));

    expect([...params.entries()]).toEqual([["limit", "15"], ["offset", "0"]]);
  });
});
