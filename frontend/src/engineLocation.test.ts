import { describe, expect, it } from "vitest";
import { API_BASE, REMOTE_HOST, remoteHost } from "./engineLocation";
import { unreachableMessage } from "./errors";

describe("engine location", () => {
  it("talks to the engine on this computer by default", () => {
    expect(API_BASE).toBe("http://127.0.0.1:8000");
    expect(REMOTE_HOST).toBeNull();
  });

  it("treats loopback addresses as this computer", () => {
    for (const base of ["http://127.0.0.1:8010", "http://localhost:8000", "http://[::1]:8000", "http://tauri.localhost"]) {
      expect(remoteHost(base)).toBeNull();
    }
  });

  it("names the host of an engine on another computer", () => {
    expect(remoteHost("https://studio.example.ts.net:8443")).toBe("studio.example.ts.net");
    expect(remoteHost("http://100.64.0.7:8000")).toBe("100.64.0.7");
  });

  it("ignores a URL it cannot read", () => {
    expect(remoteHost("not a url")).toBeNull();
  });

  it("says which engine it could not reach", () => {
    expect(unreachableMessage(null)).toMatch(/local engine.*reopen MosImage/);
    expect(unreachableMessage("studio.example.ts.net")).toBe("Could not reach the engine on studio.example.ts.net. Check that it is running and that this computer can reach it, then try again.");
  });
});
