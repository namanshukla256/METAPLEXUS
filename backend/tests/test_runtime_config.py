import unittest

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.enums import InputType, JobStatus, RunnerMode
from app.db.models import Job
from app.services.jobs import build_job_detail
from app.services.runtime_config import get_default_runtime_config, resolve_runtime_config, validate_runtime_config_input


def make_settings(**updates):
    return Settings().model_copy(update=updates)


class RuntimeConfigTests(unittest.TestCase):
    def test_default_runtime_config_uses_existing_thread_setting(self):
        settings = make_settings(kraken2_threads=12)
        config = get_default_runtime_config(settings)
        self.assertEqual(config.hardware_profile.value, "custom")
        self.assertEqual(config.cpu_cores, 12)
        self.assertIsNone(config.memory_gb)

    def test_resolve_runtime_config_from_preset_and_override(self):
        settings = make_settings(kraken2_threads=12)

        low = resolve_runtime_config(settings, {"hardware_profile": "low"})
        self.assertEqual(low.hardware_profile.value, "low")
        self.assertEqual(low.cpu_cores, 2)
        self.assertEqual(low.memory_gb, 4)

        custom = resolve_runtime_config(
            settings,
            {"hardware_profile": "low", "cpu_cores": 6},
        )
        self.assertEqual(custom.hardware_profile.value, "custom")
        self.assertEqual(custom.cpu_cores, 6)
        self.assertEqual(custom.memory_gb, 4)

    def test_invalid_runtime_config_raises_api_error(self):
        with self.assertRaises(ApiError):
            validate_runtime_config_input({"cpu_cores": 0})

    def test_legacy_jobs_serialize_with_inferred_runtime_defaults(self):
        settings = make_settings(kraken2_threads=10)
        job = Job(
            id="job-1",
            sample_name="demo",
            sample_type="Control",
            host_label="None",
            notes=None,
            database_key="db",
            analysis_tools=["kraken2"],
            runtime_config=None,
            attempt_count=0,
            input_type=InputType.SINGLE_END,
            status=JobStatus.QUEUED,
            runner_mode=RunnerMode.MOCK,
            original_input_dir="/tmp/input",
            output_dir="/tmp/output",
            log_dir="/tmp/logs",
        )
        job.files = []
        job.steps = []
        job.artifacts = []
        job.results = []

        detail = build_job_detail(job, settings)

        self.assertEqual(detail.runtime_config.hardware_profile.value, "custom")
        self.assertEqual(detail.runtime_config.cpu_cores, 10)
        self.assertIsNone(detail.runtime_config.memory_gb)


if __name__ == "__main__":
    unittest.main()
