import { afterEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import App from "../App";

const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data });

afterEach(() => {
  sessionStorage.clear();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("App", () => {
  it("shows sign-in when no session exists", () => {
    sessionStorage.clear();
    render(<App />);
    expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
  });

  it("authenticates and loads the production dashboard", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(ok({ access_token: "test-session-token", user: { id: "u1", email: "studio@example.com", full_name: "Studio User" } }))
      .mockResolvedValueOnce(ok([]))
      .mockResolvedValueOnce(ok({ total_projects: 0, planning: 0, in_production: 0 }))
      .mockResolvedValueOnce(ok([]));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    fireEvent.change(screen.getByPlaceholderText("you@example.com"), { target: { value: "studio@example.com" } });
    fireEvent.change(screen.getByPlaceholderText("At least 10 characters"), { target: { value: "strong-test-password" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("heading", { name: "My Projects" })).toBeTruthy();
    expect(sessionStorage.getItem("token")).toBe("test-session-token");
  });

  it("shows an API authentication error", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 401, json: async () => ({ detail: "Invalid email or password" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    fireEvent.change(screen.getByPlaceholderText("you@example.com"), { target: { value: "studio@example.com" } });
    fireEvent.change(screen.getByPlaceholderText("At least 10 characters"), { target: { value: "wrong-password" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Invalid email or password")).toBeTruthy();
  });
});
