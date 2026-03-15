import { fireEvent, screen } from "@testing-library/react";

import { renderRoute } from "../test/renderRoute";
import { UploadPage } from "./UploadPage";

const useDatabasesQuery = vi.fn();
const useCreateJobMutation = vi.fn();

vi.mock("../hooks/queries", () => ({
  useDatabasesQuery: () => useDatabasesQuery(),
  useCreateJobMutation: () => useCreateJobMutation(),
}));

describe("UploadPage", () => {
  beforeEach(() => {
    useDatabasesQuery.mockReturnValue({
      isLoading: false,
      data: {
        items: [{ key: "k2_viral_20260226", label: "k2 viral 20260226" }],
      },
    });
    useCreateJobMutation.mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
      isError: false,
      error: null,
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
    expect(screen.getByRole("alert")).toHaveTextContent(/unsupported file type/i);
    expect(screen.getByRole("button", { name: /submit analysis/i })).toBeDisabled();
  });
});
