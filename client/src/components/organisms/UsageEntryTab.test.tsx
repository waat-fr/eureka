import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DEMO_CASES } from "@/lib/usages/demo-cases";
import type { UsageCase } from "@/lib/usages/model";

import { UsageEntryTab } from "./UsageEntryTab";

const filed = (entry: Partial<UsageCase["entry"]>): UsageCase => ({
  ...DEMO_CASES[0],
  entry: { ...DEMO_CASES[0].entry, ...entry },
});

describe("UsageEntryTab", () => {
  it("estimates no hours from a sheet whose ranges are unanswered", () => {
    render(
      <UsageEntryTab usage={filed({ frequency: null, duration: null, who: null })} />,
    );

    expect(screen.queryByText(/h\/mois/)).not.toBeInTheDocument();
    expect(screen.getByText("Non estimées")).toBeInTheDocument();
    expect(screen.getAllByText("Non renseigné").length).toBeGreaterThanOrEqual(3);
  });

  it("estimates the hours once the ranges are answered", () => {
    render(<UsageEntryTab usage={filed({ frequency: 1, duration: 2, who: 1 })} />);

    expect(screen.getByText("63,0 h/mois")).toBeInTheDocument();
  });

  it("lays a structured description out in its parts", () => {
    render(
      <UsageEntryTab
        usage={filed({
          description:
            "Le problème :\nOn recopie.\n\nSolutions envisagées :\n– un skill",
        })}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Solutions envisagées" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("listitem")).toHaveTextContent("un skill");
  });

  it("lets the super champion correct the answers in place", () => {
    render(<UsageEntryTab usage={filed({ frequency: 1, who: null })} editable />);

    expect(screen.getByDisplayValue("chaque jour")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Modifier" })).toBeInTheDocument();
  });

  it("reads the sheet as one list, without a common part beside the need", () => {
    render(<UsageEntryTab usage={filed({})} />);

    expect(screen.queryByText("Partie commune")).not.toBeInTheDocument();
  });
});
