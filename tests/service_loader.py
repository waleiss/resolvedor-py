"""Helper for importing individual microservice FastAPI apps in tests without `app` package collisions."""
import importlib
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_service_module(service_folder: str, module_name: str = "main"):
    """
    Loads `services/<service_folder>/app/<module_name>.py` under an isolated
    synthetic package name so multiple microservices can be imported in the same
    pytest process without colliding on the `app` package name.
    """
    pkg_name = f"svc_{service_folder.replace('-', '_')}"
    app_dir = ROOT / "services" / service_folder / "app"

    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(app_dir)]
        sys.modules[pkg_name] = pkg

    return importlib.import_module(f"{pkg_name}.{module_name}")
