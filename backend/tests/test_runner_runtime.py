import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.core.config import Settings
from app.core.enums import FileRole, InputType, JobStatus, RunnerMode
from app.db.models import Job, JobFile

try:
    from app.services.docker_runtime import run_container_job
    from app.services.esviritu_runner import build_esviritu_command
    from app.services.runner import build_kraken2_command
    DOCKER_IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    run_container_job = None
    build_esviritu_command = None
    build_kraken2_command = None
    DOCKER_IMPORT_ERROR = exc


def make_settings(**updates):
    return Settings().model_copy(update=updates)


@unittest.skipIf(run_container_job is None, f"docker dependency unavailable: {DOCKER_IMPORT_ERROR}")
class RunnerRuntimeTests(unittest.TestCase):
    def test_kraken2_command_uses_job_cpu_cores(self):
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            db_root = root / "db-root"
            db_path = db_root / "db1"
            db_path.mkdir(parents=True)
            (db_path / "hash.k2d").write_text("marker", encoding="utf-8")
            settings = make_settings(kraken2_db_root=db_root, kraken2_threads=12)
            job = Job(
                id="job-1",
                sample_name="demo",
                sample_type="Control",
                host_label="None",
                notes=None,
                database_key="db1",
                analysis_tools=["kraken2"],
                runtime_config={"hardware_profile": "custom", "cpu_cores": 6, "memory_gb": 12},
                input_type=InputType.SINGLE_END,
                status=JobStatus.QUEUED,
                runner_mode=RunnerMode.KRAKEN2,
                original_input_dir=str(root / "input"),
                output_dir=str(root / "output"),
                log_dir=str(root / "logs"),
            )
            read_files = [
                JobFile(
                    role=FileRole.READ_1,
                    stored_name="demo_R1.fastq.gz",
                    original_name="demo_R1.fastq.gz",
                    stored_path=str(root / "input" / "demo_R1.fastq.gz"),
                    extension=".fastq.gz",
                    is_gzipped=True,
                    size_bytes=10,
                )
            ]

            _, command, _ = build_kraken2_command(settings, job, read_files)

            self.assertIn("--threads", command)
            self.assertEqual(command[command.index("--threads") + 1], "6")

    def test_esviritu_command_does_not_add_thread_flags(self):
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            esv_db = root / "esviritu-db"
            esv_db.mkdir()
            settings = make_settings(esviritu_db_path=esv_db)
            job = Job(
                id="job-2",
                sample_name="demo",
                sample_type="Virome",
                host_label="None",
                notes=None,
                database_key="",
                analysis_tools=["esviritu"],
                runtime_config={"hardware_profile": "custom", "cpu_cores": 6, "memory_gb": 12},
                input_type=InputType.SINGLE_END,
                status=JobStatus.QUEUED,
                runner_mode=RunnerMode.KRAKEN2,
                original_input_dir=str(root / "input"),
                output_dir=str(root / "output"),
                log_dir=str(root / "logs"),
            )
            read_files = [
                JobFile(
                    role=FileRole.READ_1,
                    stored_name="demo_R1.fastq.gz",
                    original_name="demo_R1.fastq.gz",
                    stored_path=str(root / "input" / "demo_R1.fastq.gz"),
                    extension=".fastq.gz",
                    is_gzipped=True,
                    size_bytes=10,
                )
            ]

            _, command, _, _ = build_esviritu_command(settings, job, read_files)

            self.assertNotIn("--threads", command)

    @patch("app.services.docker_runtime.docker.from_env")
    def test_run_container_job_passes_cpu_and_memory_limits(self, from_env):
        fake_container = SimpleNamespace(
            status="exited",
            attrs={"State": {"Pid": 1234}},
            reload=lambda: None,
            logs=lambda stdout=True, stderr=True: b"",
            wait=lambda: {"StatusCode": 0},
            remove=lambda force=True: None,
        )
        fake_client = MagicMock()
        fake_client.containers.run.return_value = fake_container
        from_env.return_value = fake_client

        with TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "runner.log"
            run_container_job(
                session=MagicMock(),
                job=SimpleNamespace(id="job-3"),
                settings=make_settings(),
                log_path=log_path,
                image="example/image:latest",
                command=["echo", "hello"],
                volumes={tmpdir: {"bind": "/data", "mode": "rw"}},
                description="Example",
                cpu_cores=6,
                memory_gb=12,
                error_label="Example",
                cancel_message="Canceled.",
            )

        run_kwargs = fake_client.containers.run.call_args.kwargs
        self.assertEqual(run_kwargs["nano_cpus"], 6_000_000_000)
        self.assertEqual(run_kwargs["mem_limit"], "12g")


if __name__ == "__main__":
    unittest.main()
