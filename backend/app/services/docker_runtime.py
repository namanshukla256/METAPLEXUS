from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
import os

import docker
from docker.errors import DockerException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError, JobCanceledError
from app.db.models import Job


def _join_host_path(base: str, relative_path: str) -> str:
    if not relative_path:
        return base
    if ":" in base or "\\" in base:
        trimmed = base.rstrip("\\/")
        return trimmed + "\\" + relative_path.replace("/", "\\")
    trimmed = base.rstrip("/")
    return trimmed + "/" + relative_path


def _translate_bind_sources(
    client: docker.DockerClient,
    volumes: dict[str, dict[str, str]],
) -> dict[str, dict[str, str]]:
    container_id = os.environ.get("HOSTNAME")
    if not container_id:
        return volumes
    try:
        current = client.containers.get(container_id)
        mounts = current.attrs.get("Mounts", [])
    except DockerException:
        return volumes

    translated: dict[str, dict[str, str]] = {}
    for source, config in volumes.items():
        host_source = source
        normalized_source = source.rstrip("/")
        for mount in mounts:
            destination = str(mount.get("Destination", "")).rstrip("/")
            mount_source = str(mount.get("Source", ""))
            if not destination or not mount_source:
                continue
            if normalized_source == destination:
                host_source = mount_source
                break
            prefix = destination + "/"
            if normalized_source.startswith(prefix):
                relative_path = normalized_source[len(prefix):]
                host_source = _join_host_path(mount_source, relative_path)
                break
        translated[host_source] = config
    return translated


def run_container_job(
    *,
    session: Session,
    job: Job,
    settings: Settings,
    log_path: Path,
    image: str,
    command: list[str],
    volumes: dict[str, dict[str, str]],
    description: str,
    platform: str | None = None,
    environment: dict[str, str] | None = None,
    cpu_cores: int | None = None,
    memory_gb: int | None = None,
    error_label: str,
    cancel_message: str,
    on_started: Callable[[int | None], None] | None = None,
) -> None:
    try:
        client = docker.from_env()
    except DockerException as exc:
        raise ApiError(
            status_code=500,
            code="docker_unavailable",
            message=f"Docker is not available for {description}.",
            details={"error": str(exc)},
        ) from exc

    container = None
    with log_path.open("w", encoding="utf-8") as log_handle:
        log_handle.write(f"Executing {description} via Docker SDK\n")
        log_handle.write(f"image={image}\n")
        log_handle.write(f"command={' '.join(command)}\n\n")
        try:
            translated_volumes = _translate_bind_sources(client, volumes)
            run_kwargs = {
                "image": image,
                "command": command,
                "detach": True,
                "remove": False,
                "volumes": translated_volumes,
                "stdout": True,
                "stderr": True,
            }
            if platform:
                run_kwargs["platform"] = platform
            if environment:
                run_kwargs["environment"] = environment
            if cpu_cores is not None:
                run_kwargs["nano_cpus"] = int(cpu_cores * 1_000_000_000)
                log_handle.write(f"cpu_cores={cpu_cores}\n")
            if memory_gb is not None:
                run_kwargs["mem_limit"] = f"{memory_gb}g"
                log_handle.write(f"memory_gb={memory_gb}\n")
            log_handle.write("\n")

            container = client.containers.run(**run_kwargs)
            container.reload()
            if on_started is not None:
                on_started(container.attrs.get("State", {}).get("Pid"))

            while True:
                container.reload()
                status = container.status
                if status in {"exited", "dead"}:
                    break
                session.expire_all()
                cancel_requested_at = session.execute(
                    select(Job.cancel_requested_at).where(Job.id == job.id)
                ).scalar_one()
                if cancel_requested_at is not None:
                    container.stop(timeout=5)
                    raise JobCanceledError(cancel_message)
                time.sleep(settings.worker_heartbeat_seconds)

            logs = container.logs(stdout=True, stderr=True)
            if logs:
                log_handle.write(logs.decode("utf-8", errors="replace"))
            result = container.wait()
            status_code = int(result.get("StatusCode", 1))
            if status_code != 0:
                raise ApiError(
                    status_code=500,
                    code="runner_failed",
                    message=f"{error_label} exited with code {status_code}.",
                    details={"job_id": job.id, "log_path": str(log_path)},
                )
        except DockerException as exc:
            raise ApiError(
                status_code=500,
                code="docker_unavailable",
                message=f"Docker is not available for {description}.",
                details={"error": str(exc), "job_id": job.id, "log_path": str(log_path)},
            ) from exc
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except DockerException:
                    pass
            client.close()
