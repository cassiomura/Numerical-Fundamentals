# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: run_app.py
# ==============================================================================
"""Opens Numerical Fundamentals without a terminal.

Two ways to use it:
  - double-click "Abrir Numerical Fundamentals.bat" (Windows);
  - open this file in VS Code and press Run (the triangle at the top right).

The first run installs what the app needs (NumPy, matplotlib, PySide6) into a private environment in
%LOCALAPPDATA%/NumericalFundamentals (a short path, outside OneDrive; ".venv" next to this file on other
systems): nothing is installed in your Python itself. It needs an internet connection and a few minutes,
once. The next runs open the window at once. To remove everything, delete that folder.
"""
import importlib
import importlib.util
import os
import subprocess
import sys
import traceback
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def private_environment() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if sys.platform == "win32" and base:
        return Path(base) / "NumericalFundamentals" / "venv"
    return ROOT / ".venv"

VENV = private_environment()
MODULES = ["numpy", "matplotlib", "PySide6"]           # what the window imports
LEAST_PYTHON = (3, 11)

def requirements() -> list[str]:
    """What pip installs: the dependencies of pyproject.toml, the one place where they are listed."""
    import tomllib                                     # Python 3.11: main checks the version before this is called
    with open(ROOT / "pyproject.toml", "rb") as file:
        return tomllib.load(file)["project"]["dependencies"]

def tell(title: str, message: str) -> None:
    print(f"{title}: {message}", file=sys.stderr)
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror(title, message)
        root.destroy()
    except Exception:
        pass

def has_modules() -> bool:
    return all(importlib.util.find_spec(name) is not None for name in MODULES)

def inside_venv() -> bool:
    return Path(sys.prefix).resolve() == VENV.resolve()

def from_the_store() -> bool:
    """The Python of the Microsoft Store keeps what it writes under %LOCALAPPDATA% in a private folder of its own, so
    long that the files of PySide6 pass the 260 characters Windows allows in a path: the installation stops half way."""
    return sys.platform == "win32" and "WindowsApps" in Path(sys.base_prefix).parts

def long_paths() -> bool:
    """Windows set to accept long paths (off unless someone turned it on): then the Store's Python installs too."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            return winreg.QueryValueEx(key, "LongPathsEnabled")[0] == 1
    except (OSError, ImportError):
        return False

def venv_executable(windowed: bool) -> Path:
    if sys.platform == "win32":
        return VENV / "Scripts" / ("pythonw.exe" if windowed else "python.exe")
    return VENV / "bin" / "python"

def install(python: str) -> None:
    print("Installing NumPy, matplotlib and PySide6 (first run only; this may take a few minutes)...")
    command = [python, "-m", "pip", "install", "--disable-pip-version-check", *requirements()]
    if subprocess.call(command) != 0:
        raise RuntimeError("The installation of the required packages failed. Check the internet connection and run again.")
    importlib.invalidate_caches()

def open_window() -> None:
    sys.path.insert(0, str(ROOT))
    from numerical_fundamentals.__main__ import main
    main()

def main() -> None:
    if sys.version_info < LEAST_PYTHON:
        tell("Numerical Fundamentals", f"Python {LEAST_PYTHON[0]}.{LEAST_PYTHON[1]} or newer is needed "
             f"(this is {sys.version_info[0]}.{sys.version_info[1]}). Install it from python.org.")
        return
    if has_modules():
        open_window()
        return
    if inside_venv():
        install(sys.executable)
        open_window()
        return
    if from_the_store() and not long_paths():
        tell("Numerical Fundamentals", "This Python came from the Microsoft Store: the folder where it keeps what it "
             "installs is too long for the libraries of the window (Windows allows 260 characters in a path). Install "
             f"Python {LEAST_PYTHON[0]}.{LEAST_PYTHON[1]} or newer from python.org and open this file again.")
        return
    if not venv_executable(windowed=False).exists():
        print(f"Creating the private environment {VENV} ...")
        venv.EnvBuilder(with_pip=True, clear=VENV.exists()).create(VENV)
    install(str(venv_executable(windowed=False)))
    subprocess.Popen([str(venv_executable(windowed=True)), str(Path(__file__).resolve())], cwd=str(ROOT))

if __name__ == "__main__":
    try:
        main()
    except Exception:
        tell("Numerical Fundamentals could not start", traceback.format_exc()[-1500:])
        sys.exit(1)
