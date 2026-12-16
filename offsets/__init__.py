import importlib
import pkgutil


def load(name: str):
    try:
        return importlib.import_module(f"offsets.{name}")
    except ModuleNotFoundError:
        raise SystemExit(
            f"build غير معروف: {name}\nالمتاح: {', '.join(available())}"
        )


def available():
    return sorted(m.name for m in pkgutil.iter_modules(__path__))
