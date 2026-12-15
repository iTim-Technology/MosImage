/**
 * Where the engine runs. A build normally talks to the engine on this computer; one
 * built with MOSIMAGE_ENGINE_URL talks to an engine on another computer instead, and
 * the desktop app then starts none of its own.
 */
export const API_BASE: string = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

const LOOPBACK = new Set(["127.0.0.1", "localhost", "[::1]", "::1"]);

/** The host of an engine on another computer, or null for one on this computer. */
export function remoteHost(base: string): string | null {
  let host: string;
  try { host = new URL(base).hostname; }
  catch { return null; }
  return LOOPBACK.has(host) || host.endsWith(".localhost") ? null : host;
}

/** Set when this build uses an engine on another computer. */
export const REMOTE_HOST = remoteHost(API_BASE);
