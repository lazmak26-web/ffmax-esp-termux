import importlib
import pkgutil


def available():
    return sorted(m.name for m in pkgutil.iter_modules(__path__))


def load(name: str):
    builds = available()
    if name not in builds:
        raise SystemExit(
            f"build غير معروف: {name}\nالمتاح: {', '.join(builds) or 'والو'}"
        )
    return importlib.import_module(f"offsets.{name}")
