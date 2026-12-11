import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SecurityGrid } from "./SecurityGrid";

describe("SecurityGrid", () => {
  it("asks the six questions of the grid, in its own words", () => {
    render(<SecurityGrid answers={{}} editable onChange={() => {}} />);

    expect(screen.getAllByRole("combobox")).toHaveLength(6);
    expect(
      screen.getByLabelText(/Les données sont-elles autorisées dans l'outil \?/),
    ).toBeInTheDocument();
    expect(
      screen.getByText("À lire une fois les 6 questions répondues"),
    ).toBeInTheDocument();
  });

  it("reads D and says why as soon as a gate is closed", () => {
    render(
      <SecurityGrid answers={{ person: "yes" }} editable={false} onChange={() => {}} />,
    );

    expect(screen.getByText("Catégorie D")).toBeInTheDocument();
    expect(screen.getByText("Évalue ou trie une personne")).toBeInTheDocument();
  });

  it("hands back the answer chosen", () => {
    const onChange = vi.fn();
    render(<SecurityGrid answers={{}} editable onChange={onChange} />);

    fireEvent.change(screen.getByLabelText(/Où va le résultat \?/), {
      target: { value: "system" },
    });

    expect(onChange).toHaveBeenCalledWith({ destination: "system" });
  });
});
