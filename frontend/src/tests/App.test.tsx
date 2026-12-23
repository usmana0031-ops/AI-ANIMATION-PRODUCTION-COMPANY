import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import App from "../App";
describe("App", () => { it("shows sign-in when no session exists", () => { sessionStorage.clear(); render(<App />); expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy(); }); });
