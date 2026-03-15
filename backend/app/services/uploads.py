import re
import shutil
from pathlib import Path

from fastapi import UploadFile

from app.core.errors import ApiError


VALID_FASTQ_EXTENSIONS = (".fastq.gz", ".fq.gz", ".fastq", ".fq")


def detect_fastq_extension(filename: str) -> str:
    lower = filename.lower()
    for extension in VALID_FASTQ_EXTENSIONS:
        if lower.endswith(extension):
            return extension
    raise ApiError(
        status_code=400,
        code="unsupported_file_type",
        message=f"Unsupported FASTQ file extension for '{filename}'.",
        details={"allowed_extensions": list(VALID_FASTQ_EXTENSIONS)},
    )


def is_gzipped_filename(filename: str) -> bool:
    return detect_fastq_extension(filename).endswith(".gz")


def pairing_signature(filename: str) -> tuple[str, int]:
    extension = detect_fastq_extension(filename)
    stem = filename[: -len(extension)]
    patterns = (
        r"^(?P<prefix>.+?)_R(?P<read>[12])(?P<suffix>(?:[_-].+)?)?$",
        r"^(?P<prefix>.+?)_(?P<read>[12])(?P<suffix>(?:[_-].+)?)?$",
    )
    for pattern in patterns:
        match = re.match(pattern, stem)
        if match:
            prefix = match.group("prefix")
            suffix = match.group("suffix") or ""
            return (f"{prefix}{suffix}", int(match.group("read")))
    raise ApiError(
        status_code=400,
        code="pairing_error",
        message=f"Could not infer read direction from '{filename}'.",
        details={"supported_patterns": ["_R1/_R2", "_1/_2"]},
    )


def validate_paired_filenames(read_1_name: str, read_2_name: str) -> None:
    signature_1, read_1_direction = pairing_signature(read_1_name)
    signature_2, read_2_direction = pairing_signature(read_2_name)
    if read_1_direction != 1:
        raise ApiError(
            status_code=400,
            code="pairing_error",
            message="`read_1` filename does not look like an R1 file.",
            details={"filename": read_1_name},
        )
    if read_2_direction != 2:
        raise ApiError(
            status_code=400,
            code="pairing_error",
            message="`read_2` filename does not look like an R2 file.",
            details={"filename": read_2_name},
        )
    if signature_1 != signature_2:
        raise ApiError(
            status_code=400,
            code="pairing_error",
            message="Paired FASTQ filenames do not describe the same sample.",
            details={"read_1": read_1_name, "read_2": read_2_name},
        )
    if is_gzipped_filename(read_1_name) != is_gzipped_filename(read_2_name):
        raise ApiError(
            status_code=400,
            code="compression_mismatch",
            message="Paired FASTQ files must both be gzipped or both be uncompressed.",
            details={"read_1": read_1_name, "read_2": read_2_name},
        )


def build_stored_name(role: str, original_name: str) -> str:
    return f"{role}{detect_fastq_extension(original_name)}"


def save_upload(upload: UploadFile, destination: Path) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    upload.file.seek(0)
    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload.file, buffer)
    return destination.stat().st_size

