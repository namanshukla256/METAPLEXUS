import { fireEvent, screen, waitFor } from "@testing-library/react";

import { renderRoute } from "../test/renderRoute";
import { JobsPage } from "./JobsPage";

const useJobsQuery = vi.fn();
const useCancelJobMutation = vi.fn();
const useRetryJobMutation = vi.fn();
const useDeleteJobMutation = vi.fn();
const useProjectsQuery = vi.fn();

vi.mock("../hooks/queries", async () => {
  const actual = await vi.importActual("../hooks/queries");
  return {
    ...actual,
    ACTIVE_JOB_STATUSES: new Set(["pending", "queued", "running", "parsing"]),
    useJobsQuery: (options) => useJobsQuery(options),
    useCancelJobMutation: () => useCancelJobMutation(),
    useRetryJobMutation: () => useRetryJobMutation(),
    useDeleteJobMutation: () => useDeleteJobMutation(),
    useProjectsQuery: () => useProjectsQuery(),
  };
});

const jobsPayload = {
  items: [
    {
      id: "job-1",
      sample_name: "alpha_sample",
      sample_type: "Control",
      host_label: "None",
      database_key: "k2_viral_20260226",
      created_at: "2026-03-14T08:00:00Z",
      classified_percent: 78.3,
      status: "running",
    },
    {
      id: "job-2",
      sample_name: "beta_sample",
      sample_type: "Virome",
      host_label: "Human",
      database_key: "k2_viral_20260226",
      created_at: "2026-03-14T09:00:00Z",
      classified_percent: 91.2,
      status: "complete",
    },
  ],
};

describe("JobsPage", () => {
  beforeEach(() => {
    useJobsQuery.mockReturnValue({
      isLoading: false,
      isError: false,
      data: jobsPayload,
    });
    useCancelJobMutation.mockReturnValue({ mutate: vi.fn() });
    useRetryJobMutation.mockReturnValue({ mutate: vi.fn() });
    useDeleteJobMutation.mockReturnValue({ mutate: vi.fn() });
    useProjectsQuery.mockReturnValue({ data: { items: [] } });
  });

  it("filters jobs by search and status chips", async () => {
    renderRoute(<JobsPage />, { route: "/jobs", path: "/jobs" });
    fireEvent.change(screen.getByPlaceholderText(/search sample name, database, host, or status/i), {
      target: { value: "beta" },
    });
    await waitFor(() => expect(screen.queryByText("alpha_sample")).not.toBeInTheDocument());
    expect(screen.getByText("beta_sample")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "complete" }));
    expect(screen.getByText("beta_sample")).toBeInTheDocument();
  });

  it("requests polling only when active jobs are present", () => {
    renderRoute(<JobsPage />, { route: "/jobs", path: "/jobs" });
    const options = useJobsQuery.mock.calls[0][0];
    expect(options.refetchInterval({ state: { data: jobsPayload } })).toBe(3000);
    expect(
      options.refetchInterval({
        state: {
          data: {
            items: [{ ...jobsPayload.items[1], status: "complete" }],
          },
        },
      }),
    ).toBe(false);
  });
});
