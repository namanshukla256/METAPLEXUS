import { analyseSelectedFiles, detectFastqExtension, inferReadRole } from "./upload";

describe("upload helpers", () => {
  it("accepts supported FASTQ extensions", () => {
    expect(detectFastqExtension("sample_R1.fastq.gz")).toBe(".fastq.gz");
    expect(detectFastqExtension("sample_2.fq")).toBe(".fq");
  });

  it("infers read roles from standard filenames", () => {
    expect(inferReadRole("sample_R1.fastq.gz")).toBe("read_1");
    expect(inferReadRole("sample_2.fq.gz")).toBe("read_2");
  });

  it("validates paired files and flags mismatches", () => {
    const files = [
      new File(["A"], "sample_R1.fastq.gz"),
      new File(["B"], "other_R2.fastq.gz"),
    ];
    const analysis = analyseSelectedFiles(files);
    expect(analysis.canSubmit).toBe(false);
    expect(analysis.errors).toContain("Paired FASTQ files must describe the same sample.");
  });
});
