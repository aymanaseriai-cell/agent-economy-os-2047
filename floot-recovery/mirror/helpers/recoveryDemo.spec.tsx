import React from "react";
import {render, screen, fireEvent, cleanup} from "@testing-library/react";
import Index from "../pages/_index";

describe("Recovery preview synthetic evidence demo", () => {
  afterEach(cleanup);
  it("starts without claiming a verdict", () => {
    render(<Index />);
    expect(screen.getByRole("status").textContent).toBe("Choose a scenario.");
    expect(screen.queryByRole("table")).toBeNull();
  });
  it("passes the complete fixture and fails the skipped repair fixture", () => {
    render(<Index />);
    const complete = screen.getByRole("button", {name:"Complete delivery"});
    const skipped = screen.getByRole("button", {name:"Skipped repair test"});
    fireEvent.click(complete);
    expect(screen.getByRole("status").textContent).toContain("PASS");
    expect(complete.getAttribute("aria-pressed")).toBe("true");
    expect(screen.getAllByRole("row").length).toBe(4);
    fireEvent.click(skipped);
    expect(screen.getByRole("status").textContent).toContain("FAIL");
    expect(skipped.getAttribute("aria-pressed")).toBe("true");
    expect(complete.getAttribute("aria-pressed")).toBe("false");
    expect(screen.getByRole("cell", {name:"skipped"})).toBeTruthy();
    fireEvent.click(complete);
    expect(screen.getByRole("status").textContent).toContain("PASS");
  });
  it("keeps the preview free, bounded and without collection", () => {
    const {container} = render(<Index />);
    expect(container.querySelector("form, input, textarea, iframe")).toBeNull();
    expect(screen.getByText(/No independent execution/)).toBeTruthy();
    expect(screen.getByText(/Financial routes remain unavailable/)).toBeTruthy();
    const trial = screen.getByRole("link", {name:/Run the free v0.1.0 trial/});
    expect(trial.getAttribute("href")).toContain("/releases/tag/v0.1.0");
  });
});
