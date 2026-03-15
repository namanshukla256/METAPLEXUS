import { screen } from "@testing-library/react";

import { renderRoute } from "../test/renderRoute";
import { JobResultsPage } from "./JobResultsPage";
import { JobsPage } from "./JobsPage";
import { UploadPage } from "./UploadPage";

const useDatabasesQuery = vi.fn();
const useCreateJobMutation = vi.fn();
const useJobsQuery = vi.fn();
const useCancelJobMutation = vi.fn();
const useRetryJobMutation = vi.fn();
const useJobDetailQuery = vi.fn();
const useResultsSummaryQuery = vi.fn();
const useResultsTableQuery = vi.fn();

vi.mock("../hooks/queries", () => ({
  ACTIVE_JOB_STATUSES: new Set(["pending", "queued", "running", "parsing"]),
  useDatabasesQuery: () => useDatabasesQuery(),
  useCreateJobMutation: () => useCreateJobMutation(),
  useJobsQuery: () => useJobsQuery(),
  useCancelJobMutation: () => useCancelJobMutation(),
  useRetryJobMutation: () => useRetryJobMutation(),
  useJobDetailQuery: () => useJobDetailQuery(),
  useResultsSummaryQuery: () => useResultsSummaryQuery(),
  useResultsTableQuery: () => useResultsTableQuery(),
}));

describe("responsive page checks", () => {
  beforeEach(() => {
    window.innerWidth = 768;
    window.dispatchEvent(new Event("resize"));
    useDatabasesQuery.mockReturnValue({
      isLoading: false,
      data: { items: [{ key: "k2_viral_20260226", label: "k2 viral 20260226" }] },
    });
    useCreateJobMutation.mockReturnValue({ mutateAsync: vi.fn(), isPending: false, isError: false });
    useJobsQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: {
        items: [
          {
            id: "job-1",
            sample_name: "alpha_sample",
            sample_type: "Control",
            host_label: "None",
            database_key: "k2_viral_20260226",
            created_at: "2026-03-14T08:00:00Z",
            classified_percent: 85.2,
            status: "complete",
          },
        ],
      },
    });
    useCancelJobMutation.mockReturnValue({ mutate: vi.fn() });
    useRetryJobMutation.mockReturnValue({ mutate: vi.fn() });
    useJobDetailQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: {
        id: "job-1",
        sample_name: "alpha_sample",
        sample_type: "Control",
        host_label: "None",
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
        hierarchy_flow: [],
        artifact_links: [],
      },
    });
    useResultsTableQuery.mockReturnValue({ isLoading: false, data: { total: 0, items: [] } });
  });

  it("renders upload, jobs, and results content at tablet width", () => {
    renderRoute(<UploadPage />, { route: "/upload", path: "/upload" });
    expect(screen.getByText(/submission preview/i)).toBeInTheDocument();

    renderRoute(<JobsPage />, { route: "/jobs", path: "/jobs" });
    expect(screen.getByText("alpha_sample")).toBeInTheDocument();

    renderRoute(<JobResultsPage />, { route: "/jobs/job-1", path: "/jobs/:id" });
    expect(screen.getByText(/most classified reads map to/i)).toBeInTheDocument();
  });
});
