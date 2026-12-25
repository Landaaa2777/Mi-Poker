import { describe, expect, it } from "vitest";
import {
  REACTION_EVERY_MS,
  REACTION_MS,
  REACTIONS,
  coolingDown,
  describeReaction,
  dropExpired,
  parseReaction,
  showReaction,
} from "./reactions";

describe("la lista de reacciones", () => {
  it("es cerrada, pequeña y con los mismos ids que el servidor", () => {
    // Los de backend/server/salas.py (REACTIONS), en el mismo orden.
    expect(REACTIONS.map((kind) => kind.id)).toEqual(["aplauso", "sorpresa", "risa", "uf", "fuego", "buena-mano"]);
    expect(new Set(REACTIONS.map((kind) => kind.symbol)).size).toBe(REACTIONS.length);
    for (const kind of REACTIONS) expect(kind.label.length).toBeGreaterThan(0);
  });

  it("dura unos 2,5 segundos, y se puede mandar una cada 2", () => {
    expect(REACTION_MS).toBe(2500);
    expect(REACTION_EVERY_MS).toBe(2000);
  });
});

describe("parseReaction", () => {
  it("lee las reacciones de la lista", () => {
    expect(parseReaction({ name: "Ana", id: "fuego" })).toEqual({ name: "Ana", id: "fuego" });
  });

  it("descarta lo que no es de la lista o está mal", () => {
    for (const data of [null, "fuego", { name: "Ana" }, { name: "Ana", id: "hola" }, { name: "", id: "uf" }, { name: 3, id: "uf" }]) {
      expect(parseReaction(data)).toBeNull();
    }
  });
});

describe("los bocadillos", () => {
  it("cada persona tiene uno: el nuevo cambia al anterior", () => {
    let shown = showReaction([], { name: "Ana", id: "risa" }, 1000, 1);
    shown = showReaction(shown, { name: "Luis", id: "uf" }, 1500, 2);
    shown = showReaction(shown, { name: "Ana", id: "aplauso" }, 3200, 3);
    expect(shown.map((bubble) => [bubble.name, bubble.id, bubble.key])).toEqual([
      ["Luis", "uf", 2],
      ["Ana", "aplauso", 3],
    ]);
    expect(shown[1].until).toBe(3200 + REACTION_MS);
  });

  it("se van al cumplir su tiempo", () => {
    const shown = showReaction([], { name: "Ana", id: "risa" }, 1000, 1);
    expect(dropExpired(shown, 1000 + REACTION_MS - 1)).toHaveLength(1);
    expect(dropExpired(shown, 1000 + REACTION_MS)).toHaveLength(0);
    // Al llegar otra, los caducados ya no están.
    expect(showReaction(shown, { name: "Luis", id: "uf" }, 9000, 2).map((bubble) => bubble.name)).toEqual(["Luis"]);
  });

  it("se leen con el nombre de quien reacciona", () => {
    expect(describeReaction({ name: "Ana", id: "aplauso" })).toBe("Ana: Aplausos");
    expect(describeReaction({ name: "Luis", id: "buena-mano" })).toBe("Luis: ¡Buena mano!");
  });
});

describe("coolingDown", () => {
  it("hay que esperar 2 segundos entre una y otra", () => {
    expect(coolingDown(null, 5000)).toBe(false);
    expect(coolingDown(5000, 5000 + REACTION_EVERY_MS - 1)).toBe(true);
    expect(coolingDown(5000, 5000 + REACTION_EVERY_MS)).toBe(false);
  });
});
