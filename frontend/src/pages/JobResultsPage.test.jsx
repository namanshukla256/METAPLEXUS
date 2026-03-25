import { fireEvent, screen } from "@testing-library/react";

import { renderRoute } from "../test/renderRoute";
import { JobResultsPage } from "./JobResultsPage";

const useJobDetailQuery = vi.fn();
const useResultsSummaryQuery = vi.fn();
const useResultsTableQuery = vi.fn();
const useRetryJobMutation = vi.fn();
const useDeleteJobMutation = vi.fn();
const useCancelJobMutation = vi.fn();

vi.mock("../hooks/queries", async () => {
  const actual = await vi.importActual("../hooks/queries");
  return {
    ...actual,
    ACTIVE_JOB_STATUSES: new Set(["pending", "queued", "running", "parsing"]),
    useJobDetailQuery: (jobId, options) => useJobDetailQuery(jobId, options),
    useResultsSummaryQuery: (jobId, options) => useResultsSummaryQuery(jobId, options),
    useResultsTableQuery: (params, options) => useResultsTableQuery(params, options),
    useRetryJobMutation: () => useRetryJobMutation(),
    useDeleteJobMutation: () => useDeleteJobMutation(),
    useCancelJobMutation: () => useCancelJobMutation(),
  };
});

describe("JobResultsPage", () => {
  beforeEach(() => {
    useRetryJobMutation.mockReturnValue({ mutate: vi.fn() });
    useDeleteJobMutation.mockReturnValue({ mutate: vi.fn() });
    useCancelJobMutation.mockReturnValue({ mutate: vi.fn() });
  });

  it("renders the not-ready state for running jobs", () => {
    useJobDetailQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: {
        id: "job-1",
        sample_name: "alpha_sample",
        sample_type: "Control",
        database_key: "k2_viral_20260226",
        status: "running",
        steps: [{ step_name: "kraken2", status: "running", message: "Runner started." }],
        log_summary: ["worker started"],
      },
    });
    renderRoute(<JobResultsPage />, { route: "/jobs/job-1", path: "/jobs/:id" });
    expect(screen.getByText(/results are not ready yet/i)).toBeInTheDocument();
    expect(screen.getByText(/worker started/i)).toBeInTheDocument();
  });

  it("renders summary charts and table for completed jobs", () => {
    useJobDetailQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: {
        id: "job-1",
        sample_name: "beta_sample",
        sample_type: "Virome",
        host_label: "Human",
        database_key: "k2_viral_20260226",
        status: "complete",
      },
    });
    useResultsSummaryQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: {
        classification_overview: "Most classified reads map to Escherichia coli.",
        summary_metrics: {
          total_reads: 1000,
          classified_reads: 800,
          unclassified_reads: 200,
          classified_percent: 80,
          top_taxon_name: "Escherichia coli",
          top_taxon_percent: 43.2,
        },
        phylum_distribution: [{ taxon_name: "Proteobacteria", percent_of_reads: 43.2 }],
        kingdom_distribution: [],
        hierarchy_flow: [{ taxon_id: 1, parent_taxon_id: null, taxon_name: "Bacteria", normalized_rank: "domain", reads_clade: 800, percent_of_reads: 80, depth: 0 }],
        artifact_links: [{ id: 1, label: "Kraken2 report", artifact_type: "report", size_bytes: 1024, download_path: "/api/v1/jobs/job-1/artifacts/1/download" }],
      },
    });
    useResultsTableQuery.mockReturnValue({
      isLoading: false,
      data: {
        total: 1,
        items: [{ taxon_id: 562, taxon_name: "Escherichia coli", normalized_rank: "species", reads_clade: 432, reads_direct: 120, percent_of_reads: 43.2, depth: 1, display_order: 1 }],
      },
    });

    renderRoute(<JobResultsPage />, { route: "/jobs/job-1", path: "/jobs/:id" });
    expect(screen.getByText(/total reads/i)).toBeInTheDocument();
    expect(screen.getAllByText("Escherichia coli")).toHaveLength(2);
    expect(screen.getByText(/complete result table/i)).toBeInTheDocument();
  });

  it("renders retry controls for failed jobs", () => {
    const retry = vi.fn();
    useRetryJobMutation.mockReturnValue({ mutate: retry });
    useJobDetailQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: {
        id: "job-9",
        sample_name: "gamma_sample",
        database_key: "k2_viral_20260226",
        status: "failed",
        error_message: "Runner failed.",
        steps: [{ step_name: "kraken2", status: "failed", message: "Runner failed." }],
      },
    });
    renderRoute(<JobResultsPage />, { route: "/jobs/job-9", path: "/jobs/:id" });
    fireEvent.click(screen.getByRole("button", { name: /retry job/i }));
    expect(retry).toHaveBeenCalledWith("job-9");
  });
});
