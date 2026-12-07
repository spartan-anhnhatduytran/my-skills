"""Zero-dependency test runner: python3 run_tests.py (pytest also works if installed)."""
import inspect
import sys
import tempfile
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
failed = 0
for mod_name in ["test_af", "test_report"]:
    mod = __import__(mod_name)
    for name, fn in inspect.getmembers(mod, inspect.isfunction):
        if not name.startswith("test_") or fn.__module__ != mod_name:
            continue
        try:
            if "tmp_path" in inspect.signature(fn).parameters:
                with tempfile.TemporaryDirectory() as d:
                    fn(Path(d))
            else:
                fn()
            print(f"PASS {mod_name}.{name}")
        except Exception:
            failed += 1
            print(f"FAIL {mod_name}.{name}\n{traceback.format_exc()}")
print(f"{'FAILED' if failed else 'OK'}: {failed} failing")
sys.exit(1 if failed else 0)
