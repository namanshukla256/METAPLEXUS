import { fireEvent, screen, waitFor } from "@testing-library/react";

import { renderRoute } from "../test/renderRoute";
import { UploadPage } from "./UploadPage";

const useDatabasesQuery = vi.fn();
const useRuntimeOptionsQuery = vi.fn();
const useCreateJobMutation = vi.fn();
const useBatchCreateMutation = vi.fn();
const useProjectsQuery = vi.fn();
const useCreateProjectMutation = vi.fn();

vi.mock("../hooks/queries", async () => {
  const actual = await vi.importActual("../hooks/queries");
  return {
    ...actual,
    useDatabasesQuery: () => useDatabasesQuery(),
    useRuntimeOptionsQuery: () => useRuntimeOptionsQuery(),
    useCreateJobMutation: () => useCreateJobMutation(),
    useBatchCreateMutation: () => useBatchCreateMutation(),
    useProjectsQuery: () => useProjectsQuery(),
    useCreateProjectMutation: () => useCreateProjectMutation(),
  };
});

describe("UploadPage", () => {
  let mutateAsync;

  beforeEach(() => {
    mutateAsync = vi.fn().mockResolvedValue({ id: "job-1" });
    useDatabasesQuery.mockReturnValue({
      isLoading: false,
      data: {
        items: [{ key: "k2_viral_20260226", label: "k2 viral 20260226" }],
        esviritu_available: true,
      },
    });
    useRuntimeOptionsQuery.mockReturnValue({
      isLoading: false,
      data: {
        default_config: { hardware_profile: "custom", cpu_cores: 8, memory_gb: null },
        presets: {
          low: { hardware_profile: "low", cpu_cores: 2, memory_gb: 4 },
          standard: { hardware_profile: "standard", cpu_cores: 4, memory_gb: 8 },
          high: { hardware_profile: "high", cpu_cores: 8, memory_gb: 16 },
          custom: { hardware_profile: "custom", cpu_cores: 8, memory_gb: null },
        },
      },
    });
    useCreateJobMutation.mockReturnValue({
      mutateAsync,
      isPending: false,
      isError: false,
      error: null,
    });
    useBatchCreateMutation.mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
      isError: false,
      error: null,
    });
    useCreateProjectMutation.mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
      isError: false,
      error: null,
    });
    useProjectsQuery.mockReturnValue({
      data: { items: [] },
    });
  });

  it("keeps submit disabled until the form is valid", () => {
    renderRoute(<UploadPage />, { route: "/upload", path: "/upload" });
    expect(screen.getByRole("button", { name: /submit analysis/i })).toBeDisabled();
  });

  it("shows validation messaging for unsupported files", () => {
    renderRoute(<UploadPage />, { route: "/upload", path: "/upload" });
    const fileInput = document.querySelector('input[type="file"]');
    fireEvent.change(fileInput, {
      target: {
        files: [new File(["bad"], "notes.txt", { type: "text/plain" })],
      },
    });
    expect(screen.getByText(/unsupported file type/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /submit analysis/i })).toBeDisabled();
  });

  it("applies runtime presets and switches to custom on manual override", () => {
    renderRoute(<UploadPage />, { route: "/upload", path: "/upload" });

    fireEvent.change(screen.getByLabelText(/hardware profile/i), {
      target: { value: "low" },
    });
    expect(screen.getByLabelText(/cpu cores/i)).toHaveValue(2);
    expect(screen.getByLabelText(/memory limit/i)).toHaveValue(4);

    fireEvent.change(screen.getByLabelText(/cpu cores/i), {
      target: { value: "6" },
    });
    expect(screen.getByLabelText(/hardware profile/i)).toHaveValue("custom");
    expect(screen.getByLabelText(/cpu cores/i)).toHaveValue(6);
  });

  it("serializes runtime_config_json on submit", async () => {
    renderRoute(<UploadPage />, { route: "/upload", path: "/upload" });

    const fileInput = document.querySelector('input[type="file"]');
    fireEvent.change(fileInput, {
      target: {
        files: [new File(["ACTG"], "sample_R1.fastq.gz", { type: "application/gzip" })],
      },
    });
    fireEvent.change(screen.getByLabelText(/sample name/i), {
      target: { value: "sample" },
    });
    fireEvent.change(screen.getByLabelText(/hardware profile/i), {
      target: { value: "high" },
    });

    fireEvent.click(screen.getByRole("button", { name: /submit analysis/i }));

    await waitFor(() => expect(mutateAsync).toHaveBeenCalledTimes(1));
    const submitted = mutateAsync.mock.calls[0][0];
    expect(JSON.parse(submitted.get("runtime_config_json"))).toEqual({
      hardware_profile: "high",
      cpu_cores: 8,
      memory_gb: 16,
    });
  });
});
