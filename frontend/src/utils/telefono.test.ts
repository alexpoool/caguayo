import { describe, expect, it } from "vitest";
import { normalizarTelefono } from "./telefono";

describe("normalizarTelefono", () => {
  it("conserva un número que ya trae +53", () => {
    expect(normalizarTelefono("+53 7 1234567")).toBe("+53 7 1234567");
  });

  it("no duplica el prefijo en +5371234567 (regresión)", () => {
    expect(normalizarTelefono("+5371234567")).toBe("+5371234567");
  });

  it("conserva un número que ya empieza por 53", () => {
    expect(normalizarTelefono("5371234567")).toBe("5371234567");
  });

  it("conserva el prefijo 0053", () => {
    expect(normalizarTelefono("0053 7 1234567")).toBe("0053 7 1234567");
  });

  it("antepone 53 a un número nacional sin prefijo", () => {
    expect(normalizarTelefono("71234567")).toBe("5371234567");
  });

  it("recorta espacios exteriores sin reformatear el interior", () => {
    expect(normalizarTelefono("  +53 7 1234567  ")).toBe("+53 7 1234567");
  });

  it("es idempotente", () => {
    const unaVez = normalizarTelefono("71234567");
    expect(normalizarTelefono(unaVez)).toBe(unaVez);
  });

  it("deja vacío como vacío", () => {
    expect(normalizarTelefono("")).toBe("");
  });
});
