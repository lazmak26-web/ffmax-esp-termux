cat > offsets/__init__.py <<'EOF'
"""تحميل ملفات الـoffsets حسب الـbuild."""
import importlib
import pkgutil

__all__ = ["available", "load"]


def available():
    return sorted(n for _, n, _ in pkgutil.iter_modules(__path__) if n.startswith("ffmax_"))


def load(name):
    builds = available()
    if name not in builds:
        raise SystemExit("[!] build ماشي معروف: %s\nالمتوفر: %s"
                         % (name, ", ".join(builds) or "والو"))
    return importlib.import_module("%s.%s" % (__name__, name))
EOF
