import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ComplaintNew } from "./pages/complaint-new";

expect.extend(toHaveNoViolations);

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("guided complaint preview", () => {
  it("uses accessible structure and has no initial axe violations", async () => {
    const { container } = render(<ComplaintNew />);

    expect(screen.getByRole("heading", { level: 1, name: "File a complaint" })).toBeTruthy();
    expect(screen.getByRole("form", { name: "File a complaint" })).toBeTruthy();
    expect(screen.getByRole("status").textContent).toContain("Step 1 of 6");
    expect(await axe(container)).toHaveNoViolations();
  });

  it("advances a valid step on form submission and focuses the next heading", async () => {
    render(<ComplaintNew />);
    fireEvent.change(screen.getByLabelText("Your full name"), {
      target: { value: "Synthetic Applicant" },
    });

    fireEvent.submit(screen.getByRole("form", { name: "File a complaint" }));

    const nextHeading = screen.getByRole("heading", { name: "About the advocate" });
    expect(screen.getByRole("status").textContent).toContain("Step 2 of 6");
    expect(screen.getAllByText("Completed")).toHaveLength(1);
    expect(screen.getByText("Completed").parentElement?.textContent).toContain("About you");
    await waitFor(() => expect(document.activeElement).toBe(nextHeading));
  });

  it("switches to plain Kiswahili and moves focus to the validation message", async () => {
    render(<ComplaintNew />);
    fireEvent.click(screen.getByRole("radio", { name: "Kiswahili" }));

    expect(screen.getByRole("heading", { level: 1, name: "Wasilisha malalamiko" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Endelea" }));

    const error = await screen.findByRole("alert");
    expect(error.textContent).toContain("Jina lako linahitajika");
    await waitFor(() => expect(document.activeElement).toBe(error));
  });

  it("keeps the applicant's preview in memory and never submits it", async () => {
    render(<ComplaintNew />);

    fireEvent.change(screen.getByLabelText("Your full name"), {
      target: { value: "Synthetic Applicant" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.change(screen.getByLabelText("Advocate's name"), {
      target: { value: "Synthetic Advocate" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.change(screen.getByLabelText("What happened?"), {
      target: { value: "The advocate did not return my file after I asked." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.click(
      screen.getByRole("checkbox", { name: "Return my file or documents" }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.click(screen.getByRole("button", { name: "Review answers" }));

    expect(screen.getByRole("heading", { name: "Review your answers" })).toBeTruthy();
    expect(screen.getByText("Synthetic Applicant")).toBeTruthy();
    expect(screen.getByText("Synthetic Advocate")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Finish demo preview" }));

    const completeHeading = screen.getByRole("heading", { name: "Preview complete" });
    expect(completeHeading).toBeTruthy();
    expect(screen.getAllByText("Completed")).toHaveLength(6);
    await waitFor(() => expect(document.activeElement).toBe(completeHeading));
    expect(screen.getByText(/not sent or saved/i)).toBeTruthy();
    expect(fetch).not.toHaveBeenCalled();
  });
});
