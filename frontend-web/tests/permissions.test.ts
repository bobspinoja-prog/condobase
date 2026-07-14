import { describe, expect, it } from "vitest";
import {
  canExport,
  canImport,
  canManageUnits,
  canManageUsers,
  defaultPermissionsForRole,
  hasPermission,
  normalizeRole,
} from "../lib/permissions";

describe("frontend RBAC", () => {
  it("normalizes business role aliases", () => {
    expect(normalizeRole("administrador")).toBe("admin");
    expect(normalizeRole("engenheiro")).toBe("engenharia");
    expect(normalizeRole("visualizador")).toBe("consulta");
  });

  it("keeps viewer users read-only", () => {
    expect(canManageUnits("consulta")).toBe(false);
    expect(canImport("consulta")).toBe(false);
    expect(canExport("consulta")).toBe(false);
    expect(canManageUsers("consulta")).toBe(false);
  });

  it("allows admin to manage users and engineer to manage operational data", () => {
    expect(canManageUsers("admin")).toBe(true);
    expect(canManageUnits("engenharia")).toBe(true);
    expect(canImport("engenharia")).toBe(true);
    expect(canExport("engenharia")).toBe(true);
  });

  it("uses granular permissions from the authenticated user when available", () => {
    const user = {
      role: "engenharia",
      permissions: ["units.view", "units.update_address"],
    };

    expect(hasPermission(user, "units.update_address")).toBe(true);
    expect(hasPermission(user, "units.edit")).toBe(false);
    expect(canImport(user)).toBe(false);
  });

  it("keeps default role suggestions for admin-created users", () => {
    expect(defaultPermissionsForRole("consulta")).toEqual(["units.view", "units.search", "dashboard.view"]);
    expect(defaultPermissionsForRole("engenharia")).toContain("imports.units");
  });
});
