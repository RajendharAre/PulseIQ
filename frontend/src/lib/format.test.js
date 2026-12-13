import { describe, expect, it } from "vitest";
import { bandMeta, fieldLabel, groupFeatures, num, pct, shortFeature } from "./format.js";

describe("formatting helpers", () => {
  it("formats percentages and numbers", () => {
    expect(pct(0.9524)).toBe("95.2%");
    expect(num(0.99712, 3)).toBe("0.997");
    expect(pct(null)).toBe("—");
  });

  it("maps bands with a safe fallback", () => {
    expect(bandMeta("high").tone).toBe("danger");
    expect(bandMeta("unknown").tone).toBe("neutral");
  });

  it("groups features into mean, standard error and worst families", () => {
    const g = groupFeatures([{ name: "mean radius" }, { name: "radius error" }, { name: "worst radius" }]);
    expect(g.Mean).toHaveLength(1);
    expect(g["Standard error"]).toHaveLength(1);
    expect(g.Worst).toHaveLength(1);
  });

  it("shortens feature names for chart axes and labels for inputs", () => {
    expect(shortFeature("worst concave points")).toBe("concave points");
    expect(shortFeature("radius error")).toBe("radius (SE)");
    expect(fieldLabel("worst concave points")).toBe("concave points");
  });
});
