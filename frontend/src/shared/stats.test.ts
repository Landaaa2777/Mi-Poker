import { describe, expect, it } from "vitest";
import {
  cellNote,
  columns,
  formatStat,
  hasPlayed,
  readSections,
  statNote,
  tiles,
  trend,
  type GameStatsSection,
  type StatField,
} from "./stats";

function field(key: string, extra: Partial<StatField> = {}): StatField {
  return { key, label: key, note: "", format: "count", share: "", out_of: "", column: "", tile: true, ...extra };
}

const SECTION: GameStatsSection = {
  id: "blackjack",
  name: "Blackjack",
  played: "rounds_played",
  empty: "Todavía no has terminado ninguna ronda de blackjack con esta cuenta.",
  fields: [
    field("rounds_played", { column: "Rondas" }),
    field("rounds_won", { share: "rounds_played", note: "de las jugadas", column: "Ganadas" }),
    field("balance", { format: "signed", column: "Balance" }),
    field("doubles_won", { out_of: "doubles", note: "dobladas" }),
    field("doubles", { tile: false }),
  ],
  total: { rounds_played: 12, rounds_won: 5, balance: -340, doubles_won: 2, doubles: 3 },
  breakdowns: [{ title: "Contra bots y con amigos", heading: "Mesa", rows: [] }],
};

describe("formatStat", () => {
  it("pone el punto de millar y, en los balances, el signo", () => {
    expect(formatStat(1234, "count")).toBe("1.234");
    expect(formatStat(10000, "chips")).toBe("10.000");
    expect(formatStat(1200, "signed")).toBe("+1.200");
    expect(formatStat(-300, "signed")).toBe("−300");
    expect(formatStat(0, "signed")).toBe("0");
  });

  it("solo los balances van a favor o en contra", () => {
    expect(trend(50, "signed")).toBe("gain");
    expect(trend(-50, "signed")).toBe("loss");
    expect(trend(0, "signed")).toBeNull();
    expect(trend(50, "chips")).toBeNull();
  });
});

describe("notas de cada cifra", () => {
  it("dicen el tanto por ciento, el «de N» o la nota tal cual", () => {
    const [played, won, balance, doubles] = SECTION.fields;
    expect(statNote(won, SECTION.total)).toBe("42 % de las jugadas");
    expect(statNote(doubles, SECTION.total)).toBe("de 3 dobladas");
    expect(statNote(field("x", { note: "fichas, en una ronda" }), SECTION.total)).toBe("fichas, en una ronda");
    expect(statNote(played, SECTION.total)).toBe("");
    expect(cellNote(won, SECTION.total)).toBe("(42 %)");
    expect(cellNote(doubles, SECTION.total)).toBe("de 3");
    expect(cellNote(balance, SECTION.total)).toBeNull();
  });

  it("sin nada jugado, el tanto por ciento es 0 y no divide entre cero", () => {
    expect(statNote(SECTION.fields[1], {})).toBe("0 % de las jugadas");
    expect(cellNote(SECTION.fields[3], {})).toBe("de 0");
  });
});

describe("secciones del perfil", () => {
  it("separan los recuadros del total y las columnas de las tablas", () => {
    expect(tiles(SECTION).map((stat) => stat.key)).toEqual(["rounds_played", "rounds_won", "balance", "doubles_won"]);
    expect(columns(SECTION).map((stat) => stat.column)).toEqual(["Rondas", "Ganadas", "Balance"]);
  });

  it("saben si se ha jugado algo", () => {
    expect(hasPlayed(SECTION)).toBe(true);
    expect(hasPlayed({ ...SECTION, total: { rounds_played: 0 } })).toBe(false);
    expect(hasPlayed({ ...SECTION, total: {} })).toBe(false);
  });

  it("descartan lo que no viene bien formado sin romper el perfil", () => {
    expect(readSections([SECTION, { id: "roto" }, null, "texto"])).toEqual([SECTION]);
    expect(readSections(undefined)).toEqual([]);
    expect(readSections({})).toEqual([]);
  });
});
