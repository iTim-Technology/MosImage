import { REMOTE_HOST } from "./engineLocation";

/** What a request says when nothing answered, instead of the browser's "Failed to fetch". */
export function unreachableMessage(host: string | null): string {
  return host
    ? `Could not reach the engine on ${host}. Check that it is running and that this computer can reach it, then try again.`
    : "Could not reach the local engine. Try again in a moment; if it keeps happening, reopen MosImage.";
}

export const ENGINE_UNREACHABLE = unreachableMessage(REMOTE_HOST);

/** fetch's own words when no answer came: WebView2 and Chrome, WebKit, Firefox. */
const FETCH_FAILURE = /^(Failed to fetch|Load failed|NetworkError when attempting to fetch resource)/;

export function errorMessage(error: unknown): string {
  if (error instanceof TypeError && FETCH_FAILURE.test(error.message)) return ENGINE_UNREACHABLE;
  return error instanceof Error ? error.message : "The operation failed.";
}
