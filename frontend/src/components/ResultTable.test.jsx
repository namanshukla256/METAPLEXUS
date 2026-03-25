import { fireEvent, screen } from "@testing-library/react";
import { useState } from "react";

import { renderRoute } from "../test/renderRoute";
import { ResultTable } from "./ResultTable";

const allRows = [
  { taxon_id: 562, taxon_name: "Escherichia coli", normalized_rank: "species", reads_clade: 400, reads_direct: 120, percent_of_reads: 40.0, depth: 1, display_order: 1 },
  { taxon_id: 1224, taxon_name: "Proteobacteria", normalized_rank: "phylum", reads_clade: 600, reads_direct: 40, percent_of_reads: 60.0, depth: 0, display_order: 2 },
];

function ResultTableHarness() {
  const [search, setSearch] = useState("");
  const [rank, setRank] = useState("");
  const rows = allRows.filter((row) => {
    const matchesSearch = search ? row.taxon_name.toLowerCase().includes(search.toLowerCase()) : true;
    const matchesRank = rank ? row.normalized_rank === rank : true;
    return matchesSearch && matchesRank;
  });
  return (
    <ResultTable
      items={rows}
      loading={false}
      search={search}
      rank={rank}
      page={1}
      pageSize={25}
      total={rows.length}
      onSearchChange={setSearch}
      onRankChange={setRank}
      onPageChange={() => {}}
    />
  );
}

describe("ResultTable", () => {
  it("supports search and rank filtering controls", () => {
    renderRoute(<ResultTableHarness />);
    expect(screen.getByText("Escherichia coli")).toBeInTheDocument();
    expect(screen.getByText("Proteobacteria")).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText(/type to filter results/i), {
      target: { value: "escherichia" },
    });
    expect(screen.getByText("Escherichia coli")).toBeInTheDocument();
    expect(screen.queryByText("Proteobacteria")).not.toBeInTheDocument();

    fireEvent.change(screen.getByRole("combobox"), {
      target: { value: "species" },
    });
    expect(screen.getByText("Escherichia coli")).toBeInTheDocument();
  });
});
