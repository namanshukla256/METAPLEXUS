from app.core.config import get_settings
from app.services.worker import run_worker_loop


def main() -> None:
    run_worker_loop(get_settings())
