import { describe, expect, it } from "vitest";
import { unitSchema } from "../lib/schemas";

describe("unit schema", () => {
  it("normalizes block letter and accepts em_obra status", () => {
    const unit = unitSchema.parse({
      condominium_id: 1,
      block_letter: "a",
      lot_number: "101",
      status: "em_obra",
    });

    expect(unit.block_letter).toBe("A");
    expect(unit.status).toBe("em_obra");
  });
});
