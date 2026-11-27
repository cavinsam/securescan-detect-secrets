import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import HomePage from "../app/page";

describe("HomePage", () => {
  it("renders the operator dashboard", () => {
    render(<HomePage />);
    expect(screen.getByText("Security dashboard")).toBeInTheDocument();
    expect(screen.getByText("Active credentials")).toBeInTheDocument();
    expect(screen.getByText("Unknown validity")).toBeInTheDocument();
    expect(screen.getByText("Historical-only findings")).toBeInTheDocument();
    expect(screen.getByText("Remediation verified")).toBeInTheDocument();
  });
});
