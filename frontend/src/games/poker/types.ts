// Formas de los mensajes del poker (ver backend/games/poker/protocol.py).

import type { TurnTimer } from "../../shared/room";
import type { ServerMessage as SharedServerMessage } from "../../shared/useConnection";

export type ActionName = "fold" | "check" | "call" | "raise" | "all_in";
export type SeatStatus = "active" | "folded" | "all_in" | "out";

export interface Seat {
  seat: number;
  name: string;
  stack: number;
  bet: number;
  contributed: number;
  status: SeatStatus;
  hole_cards: string[] | null; // null = ocultas
  is_human: boolean; // soy yo
  style: string;
  level: string;
  person?: boolean; // en una sala: lo juega una persona (yo u otra)
  gone?: boolean; // en una sala: esa persona se ha ido
}

export interface HandEvent {
  kind: "small_blind" | "big_blind" | "action" | "board" | "refund" | "show" | "win";
  seat: number | null;
  amount: number;
  action: string;
  cards: string[];
  all_in: boolean;
}

export interface LegalActions {
  can_check: boolean;
  call_amount: number;
  can_raise: boolean;
  min_raise_to: number;
  max_raise_to: number;
}

export interface PotAward {
  amount: number;
  eligible: number[];
  winners: number[];
  payouts: Record<string, number>;
}

export interface HandResult {
  showdown: boolean;
  board: string[];
  awards: PotAward[];
  payouts: Record<string, number>;
  shown_hands: Record<string, string[]>;
  hand_names: Record<string, string>;
}

/** Qué mano llevo con mis cartas y las comunitarias que había (`board` de ellas). */
export interface HandName {
  board: number; // comunitarias con las que se forma: 0 (antes del flop), 3, 4 o 5
  category: number; // de 1 (carta alta) a 10 (escalera real), como en el evaluador
  name: string; // "Pareja de ases", "Color al rey"…
}

export interface TableConfig {
  bots: number;
  difficulty: string;
  starting_stack: number;
  small_blind: number;
  big_blind: number;
  player_name: string;
}

export interface GameState {
  hand_number: number;
  phase: string | null;
  button_seat: number | null;
  small_blind: number;
  big_blind: number;
  board: string[];
  pot: number;
  current_bet: number;
  to_act_seat: number | null;
  seats: Seat[];
  events: HandEvent[];
  result: HandResult | null;
  viewer_seat: number;
  hole_cards: string[];
  legal_actions: LegalActions | null;
  notice: string;
  config: TableConfig;
  hand_in_progress: boolean;
  human_out: boolean;
  game_over: boolean;
  winner_seat: number | null;
  balance: number | null; // fichas de mi cuenta, contando las de la mesa; null si soy invitado
  my_hand?: HandName[]; // qué mano llevo en cada calle ya vista (solo la mía)
  // Solo en las salas:
  human_seat?: number; // mi asiento
  timer?: TurnTimer | null; // la cuenta atrás de la decisión en curso
  next_hand_in?: number | null; // segundos hasta la siguiente mano
}

export interface Options {
  notice: string;
  levels: { id: string; name: string }[];
  max_bots: number;
  max_stack: number;
  defaults: TableConfig;
}

export type ServerMessage = SharedServerMessage<GameState, Options>;

export type ClientMessage =
  | { type: "new_game"; config: TableConfig }
  | { type: "action"; action: ActionName; amount?: number }
  | { type: "next_hand" }
  | { type: "restart" };
