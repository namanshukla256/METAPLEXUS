export const VALID_FASTQ_EXTENSIONS = [".fastq.gz", ".fq.gz", ".fastq", ".fq"];

export function detectFastqExtension(filename) {
  const lower = filename.toLowerCase();
  const extension = VALID_FASTQ_EXTENSIONS.find((candidate) => lower.endsWith(candidate));
  if (!extension) {
    throw new Error("Unsupported file type. Use .fastq, .fq, .fastq.gz, or .fq.gz.");
  }
  return extension;
}

export function inferReadRole(filename) {
  const extension = detectFastqExtension(filename);
  const stem = filename.slice(0, -extension.length);
  const match = stem.match(/(.+?)_(R?[12])(?:[_-].+)?$/i);
  if (!match) {
    return null;
  }
  const token = match[2].toUpperCase();
  return token.endsWith("1") ? "read_1" : "read_2";
}

export function buildPairSignature(filename) {
  const extension = detectFastqExtension(filename);
  const stem = filename.slice(0, -extension.length);
  const match = stem.match(/^(?<prefix>.+?)_(?<token>R?[12])(?<suffix>(?:[_-].+)?)?$/i);
  if (!match) {
    return null;
  }
  return `${match.groups.prefix}${match.groups.suffix || ""}`;
}

export function analyseSelectedFiles(fileList) {
  const files = Array.from(fileList || []);
  const items = files.map((file) => {
    try {
      const extension = detectFastqExtension(file.name);
      return {
        id: `${file.name}-${file.size}`,
        file,
        name: file.name,
        size: file.size,
        extension,
        isGzipped: extension.endsWith(".gz"),
        role: inferReadRole(file.name),
        pairSignature: buildPairSignature(file.name),
        state: "valid",
        message: null,
      };
    } catch (error) {
      return {
        id: `${file.name}-${file.size}`,
        file,
        name: file.name,
        size: file.size,
        extension: null,
        isGzipped: false,
        role: null,
        pairSignature: null,
        state: "error",
        message: error.message,
      };
    }
  });
  const errors = [];
  const validItems = items.filter((item) => item.state === "valid");
  if (files.length > 2) {
    errors.push("Submit one single-end file or one paired-end R1/R2 set at a time.");
  }
  if (validItems.length === 1 && validItems[0].role === "read_2") {
    errors.push("A single upload cannot be an R2 file by itself.");
  }
  if (validItems.length === 2) {
    const roles = validItems.map((item) => item.role);
    const signatures = validItems.map((item) => item.pairSignature);
    if (roles.includes(null)) {
      errors.push("Paired uploads must use _R1/_R2 or _1/_2 naming.");
    } else if (new Set(roles).size !== 2) {
      errors.push("One file must be R1 and the other must be R2.");
    }
    if (signatures.some((signature) => signature === null) || new Set(signatures).size !== 1) {
      errors.push("Paired FASTQ files must describe the same sample.");
    }
    if (validItems[0].isGzipped !== validItems[1].isGzipped) {
      errors.push("Paired FASTQ files must both be gzipped or both be uncompressed.");
    }
  }
  const fileMap = Object.fromEntries(validItems.map((item) => [item.role || "read_1", item.file]));
  const sampleNameSuggestion =
    validItems[0]?.pairSignature ||
    validItems[0]?.name.replace(/\.(fastq|fq)(\.gz)?$/i, "") ||
    "";
  return {
    items,
    errors,
    canSubmit: validItems.length > 0 && validItems.length <= 2 && errors.length === 0 && items.every((item) => item.state !== "error"),
    inputType: validItems.length === 2 ? "paired_end" : validItems.length === 1 ? "single_end" : null,
    fileMap,
    sampleNameSuggestion,
  };
}

export function analyseBatchFiles(fileList) {
  const files = Array.from(fileList || []);
  const validFiles = [];
  const invalidFiles = [];
  const errors = [];

  for (const file of files) {
    try {
      const extension = detectFastqExtension(file.name);
      validFiles.push({
        file,
        name: file.name,
        extension,
        isGzipped: extension.endsWith(".gz"),
        role: inferReadRole(file.name),
        pairSignature: buildPairSignature(file.name),
      });
    } catch {
      invalidFiles.push(file);
    }
  }

  if (invalidFiles.length) {
    errors.push(`${invalidFiles.length} file(s) have unsupported extensions.`);
  }

  // Group by pair signature
  const groups = new Map();
  const ungrouped = [];
  for (const item of validFiles) {
    if (!item.pairSignature) {
      ungrouped.push(item);
      continue;
    }
    if (!groups.has(item.pairSignature)) {
      groups.set(item.pairSignature, { r1: null, r2: null });
    }
    const g = groups.get(item.pairSignature);
    if (item.role === "read_1") g.r1 = item;
    else if (item.role === "read_2") g.r2 = item;
    else ungrouped.push(item);
  }

  const pairs = [];
  const unpaired = [...ungrouped.map((u) => u.file)];
  for (const [sig, g] of groups) {
    if (g.r1) {
      pairs.push({
        name: sig,
        r1: g.r1.file,
        r2: g.r2?.file || null,
      });
    } else if (g.r2) {
      unpaired.push(g.r2.file);
    }
  }

  return { pairs, unpaired, invalidFiles, errors };
}

