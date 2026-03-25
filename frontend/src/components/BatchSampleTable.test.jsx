import { useState } from "react";
import { fireEvent, screen } from "@testing-library/react";

import { renderRoute } from "../test/renderRoute";
import { BatchSampleTable } from "./BatchSampleTable";

function BatchHarness() {
  const [metadata, setMetadata] = useState([
    {
      sample_name: "sample_a",
      sample_type: "WGS",
      host_label: "None",
      database_key: "db1",
      analysis_tools: ["kraken2"],
      runtime_config: { hardware_profile: "custom", cpu_cores: 8, memory_gb: null },
      read_1_filename: "sample_a_R1.fastq.gz",
      read_2_filename: "sample_a_R2.fastq.gz",
    },
    {
      sample_name: "sample_b",
      sample_type: "WGS",
      host_label: "None",
      database_key: "db1",
      analysis_tools: ["kraken2"],
      runtime_config: { hardware_profile: "custom", cpu_cores: 8, memory_gb: null },
      read_1_filename: "sample_b_R1.fastq.gz",
      read_2_filename: "sample_b_R2.fastq.gz",
    },
  ]);
  const [sharedDefaults, setSharedDefaults] = useState({
    sample_type: "WGS",
    host_label: "None",
    database_key: "db1",
    analysis_tools: ["kraken2"],
    runtime_config: { hardware_profile: "custom", cpu_cores: 8, memory_gb: null },
  });

  return (
    <>
      <BatchSampleTable
        pairs={[
          { name: "sample_a", r1: { name: "sample_a_R1.fastq.gz" }, r2: { name: "sample_a_R2.fastq.gz" } },
          { name: "sample_b", r1: { name: "sample_b_R1.fastq.gz" }, r2: { name: "sample_b_R2.fastq.gz" } },
        ]}
        metadata={metadata}
        onChange={setMetadata}
        sharedDefaults={sharedDefaults}
        onSharedChange={setSharedDefaults}
        databases={[{ key: "db1", label: "Database 1" }]}
        runtimeOptions={{
          presets: {
            low: { hardware_profile: "low", cpu_cores: 2, memory_gb: 4 },
            standard: { hardware_profile: "standard", cpu_cores: 4, memory_gb: 8 },
            high: { hardware_profile: "high", cpu_cores: 8, memory_gb: 16 },
            custom: { hardware_profile: "custom", cpu_cores: 8, memory_gb: null },
          },
        }}
      />
      <pre data-testid="metadata">{JSON.stringify(metadata)}</pre>
    </>
  );
}

describe("BatchSampleTable", () => {
  it("applies shared runtime settings to all rows", () => {
    renderRoute(<BatchHarness />, { route: "/upload", path: "/upload" });

    fireEvent.change(screen.getByLabelText(/batch hardware profile/i), {
      target: { value: "low" },
    });
    fireEvent.click(screen.getByRole("button", { name: /set runtime/i }));

    expect(screen.getByTestId("metadata")).toHaveTextContent('"hardware_profile":"low"');
    expect(screen.getByTestId("metadata")).toHaveTextContent('"cpu_cores":2');
    expect(screen.getByTestId("metadata")).toHaveTextContent('"memory_gb":4');
  });
});
