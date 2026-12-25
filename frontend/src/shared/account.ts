// Cuenta del jugador: registrarse, entrar y salir. Todo lo que la aplicación
// sabe de cuentas pasa por este módulo. Desde la etapa 5 hace falta una cuenta
// para jugar: sin ella, la web solo enseña la pantalla de entrada.
//
// La sesión va en una cookie que este código no puede leer. Quién soy lo dice
// el servidor (`/api/me` y el mensaje "hello" de cada mesa), no se guarda aquí.

import { readSections, type GameStatsSection } from "./stats";

// Vive en stats.ts (lo usan todas las estadísticas); se sigue pudiendo importar desde aquí.
export { percent } from "./stats";

export interface User {
  username: string;
  balance: number; // fichas virtuales de la cuenta, contando las que tenga en la mesa
  next_chips_at: number | null; // cuándo llegan las próximas fichas diarias (segundos desde 1970)
}

/** Lo acumulado en las manos de poker jugadas con la cuenta. */
export interface Stats {
  hands_played: number;
  hands_won: number;
  biggest_win: number; // lo máximo cobrado en una sola mano
  best_hand: string | null; // la mejor mano enseñada en un showdown, por su nombre
  games_played: number;
  games_won: number;
}

export interface LevelStats extends Stats {
  difficulty: string;
  name: string; // nombre del nivel de los rivales
}

export interface Profile {
  user: User & {
    member_since: number | null; // segundos desde 1970
    email: string | null; // opcional: sirve para entrar en vez del nombre
  };
  stats: { total: Stats; levels: LevelStats[] }; // las del poker
  games: GameStatsSection[]; // las de los demás juegos (blackjack, Prisma…), en el orden del menú
}

export type ProfileResult = { ok: true; profile: Profile } | { ok: false; message: string };

export type AccountMode = "login" | "register";

export type AccountResult = { ok: true; user: User | null } | { ok: false; message: string };

// Las mismas reglas que aplica el servidor, que es quien decide de verdad.
export const USERNAME_MIN = 3;
export const USERNAME_MAX = 16;
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;
export const EMAIL_MAX = 254;
// Fichas diarias: cada vez que entras, si no hay unas en camino, llegan estas un día después.
export const DAILY_CHIPS = 10_000;
// Un correo con pinta de correo: algo@algo.algo. No se verifica.
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
// Este navegador ya entró alguna vez: la pantalla de entrada abre en "Entrar".
const SIGNED_IN_BEFORE = "mi-poker.signed-in-before";

const NO_CONNECTION = "Sin conexión con el servidor. Inténtalo otra vez.";
const UNEXPECTED = "No se pudo completar. Inténtalo otra vez.";

/**
 * El primer problema de lo que se va a enviar, o `null` si se puede enviar.
 * Al entrar, `username` puede ser el nombre o el correo; al crear la cuenta, el
 * correo es opcional.
 */
export function checkCredentials(
  mode: AccountMode,
  username: string,
  password: string,
  email = "",
): string | null {
  const name = username.trim();
  if (mode === "login") {
    return name && password ? null : "Escribe tu usuario (o tu correo) y tu contraseña.";
  }
  if (name.length < USERNAME_MIN || name.length > USERNAME_MAX) {
    return `El nombre de usuario debe tener entre ${USERNAME_MIN} y ${USERNAME_MAX} caracteres.`;
  }
  if (!/^[A-Za-z0-9_-]+$/.test(name)) {
    return "El nombre de usuario solo puede llevar letras sin acento, números, guion y guion bajo.";
  }
  if (password.length < PASSWORD_MIN) {
    return `La contraseña debe tener al menos ${PASSWORD_MIN} caracteres.`;
  }
  if (password.length > PASSWORD_MAX) {
    return `La contraseña no puede pasar de ${PASSWORD_MAX} caracteres.`;
  }
  const mail = email.trim();
  if (mail && (mail.length > EMAIL_MAX || !EMAIL.test(mail))) {
    return "Ese correo no parece válido. Si prefieres, déjalo en blanco.";
  }
  return null;
}

type KeyValueStorage = Pick<Storage, "getItem" | "setItem">;

function browserStorage(): KeyValueStorage | null {
  try {
    return localStorage;
  } catch {
    return null; // sin almacenamiento (modo privado estricto, o fuera del navegador)
  }
}

/** ¿Ha entrado alguien con este navegador alguna vez? */
export function signedInBefore(storage = browserStorage()): boolean {
  try {
    return storage?.getItem(SIGNED_IN_BEFORE) === "1";
  } catch {
    return false; // sin almacenamiento: como la primera vez
  }
}

export function rememberSignedIn(storage = browserStorage()): void {
  try {
    storage?.setItem(SIGNED_IN_BEFORE, "1");
  } catch {
    // Sin almacenamiento no pasa nada: solo cambia la pestaña con la que se abre.
  }
}

type Fetcher = typeof fetch;

async function post(path: string, body: unknown, fetcher: Fetcher): Promise<AccountResult> {
  let response: Response;
  try {
    response = await fetcher(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      credentials: "same-origin", // para que viaje la cookie de sesión
    });
  } catch {
    return { ok: false, message: NO_CONNECTION };
  }
  let data: { user?: User | null; message?: unknown } | null = null;
  try {
    data = await response.json();
  } catch {
    // Respuesta sin JSON: se trata abajo como un fallo inesperado.
  }
  if (response.ok && data && "user" in data) return { ok: true, user: data.user ?? null };
  const message = typeof data?.message === "string" ? data.message : UNEXPECTED;
  return { ok: false, message };
}

/** Crea la cuenta y entra. El correo es opcional: vacío, se envía como null. */
export function register(username: string, password: string, email = "", fetcher: Fetcher = fetch) {
  const mail = email.trim();
  return post("/api/register", { username: username.trim(), password, email: mail || null }, fetcher);
}

/** Entra con el nombre de usuario o con el correo. */
export function login(username: string, password: string, fetcher: Fetcher = fetch) {
  return post("/api/login", { username: username.trim(), password }, fetcher);
}

export function logout(fetcher: Fetcher = fetch) {
  return post("/api/logout", {}, fetcher);
}

/** Quién soy según el servidor: la cuenta de la cookie de sesión, o null si no hay sesión. */
export async function fetchMe(fetcher: Fetcher = fetch): Promise<User | null> {
  try {
    const response = await fetcher("/api/me", { credentials: "same-origin" });
    const data = (await response.json()) as { user?: User | null };
    return data.user ?? null;
  } catch {
    return null; // sin conexión: hasta que vuelva, se pide entrar
  }
}

/** El perfil de la cuenta con la que hay sesión: quién es y sus estadísticas. */
export async function fetchProfile(fetcher: Fetcher = fetch): Promise<ProfileResult> {
  let response: Response;
  try {
    response = await fetcher("/api/profile", { credentials: "same-origin" });
  } catch {
    return { ok: false, message: NO_CONNECTION };
  }
  let data: (Partial<Profile> & { message?: unknown }) | null = null;
  try {
    data = await response.json();
  } catch {
    // Respuesta sin JSON: se trata abajo como un fallo inesperado.
  }
  if (response.ok && data?.user && data.stats) {
    return { ok: true, profile: { user: data.user, stats: data.stats, games: readSections(data.games) } };
  }
  return { ok: false, message: typeof data?.message === "string" ? data.message : UNEXPECTED };
}
