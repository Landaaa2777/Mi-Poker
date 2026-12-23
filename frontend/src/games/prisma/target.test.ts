import { describe, expect, it } from "vitest";
import { withUsualTarget } from "./target";

describe("meta habitual al cambiar de modo", () => {
  it("pasa de 500 a 1000 al elegir Sin tregua, y vuelve", () => {
    const tregua = withUsualTarget({ mode: "clasico", target: 500 }, { mode: "sin_tregua" });
    expect(tregua).toEqual({ mode: "sin_tregua", target: 1000 });
    expect(withUsualTarget(tregua, { mode: "doble_cara" })).toEqual({ mode: "doble_cara", target: 500 });
  });

  it("respeta una meta elegida a mano", () => {
    expect(withUsualTarget({ mode: "clasico", target: 300 }, { mode: "sin_tregua" }).target).toBe(300);
  });

  it("sin modo guardado cuenta como Clásico, y lo demás no cambia la meta", () => {
    const unsaved: { mode?: string; target: number } = { target: 500 };
    expect(withUsualTarget(unsaved, { mode: "sin_tregua" }).target).toBe(1000);
    expect(withUsualTarget({ mode: "sin_tregua", target: 1000 }, { target: 700 }).target).toBe(700);
  });
});
