from enum import Enum


class JobStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    PARSING = "parsing"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELED = "canceled"


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"
    SKIPPED = "skipped"


class InputType(str, Enum):
    SINGLE_END = "single_end"
    PAIRED_END = "paired_end"
    LONG_READ = "long_read"


class AnalysisTool(str, Enum):
    KRAKEN2 = "kraken2"
    ESVIRITU = "esviritu"


class HardwareProfile(str, Enum):
    LOW = "low"
    STANDARD = "standard"
    HIGH = "high"
    CUSTOM = "custom"


class FileRole(str, Enum):
    READ_1 = "read_1"
    READ_2 = "read_2"
    REPORT = "report"
    OUTPUT = "output"
    LOG = "log"
    DERIVED_JSON = "derived_json"
    ESVIRITU_REPORT = "esviritu_report"
    ESVIRITU_OUTPUT = "esviritu_output"
    OTHER = "other"


class ArtifactType(str, Enum):
    REPORT = "report"
    OUTPUT = "output"
    LOG = "log"
    DERIVED_JSON = "derived_json"
    ESVIRITU_REPORT = "esviritu_report"
    ESVIRITU_OUTPUT = "esviritu_output"
    OTHER = "other"


class RunnerMode(str, Enum):
    MOCK = "mock"
    KRAKEN2 = "kraken2"


class StepName(str, Enum):
    UPLOAD = "upload"
    QUEUE = "queue"
    KRAKEN2 = "kraken2"
    PARSE = "parse"
    ESVIRITU = "esviritu"
    PARSE_ESVIRITU = "parse_esviritu"
    PUBLISH = "publish"
