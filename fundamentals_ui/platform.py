# ==============================================================================
#                        CASSIO MURAKAMI - FEM SOLVER
#                          Project: Fundamentals UI
#                             Title: platform.py
# ==============================================================================
"""
What each application asks of the system: its taskbar identity on Windows and the language of its first run.
"""
import sys

from PySide6.QtCore import QLocale

def set_windows_app_id(app_id: str) -> None:
    """On Windows the taskbar shows the icon of the process (python.exe) unless the application has an ID of its own
    ("CAEFundamentals.App", "NumericalFundamentals.App": one taskbar entry each)."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)

def system_language() -> str:
    """The language of the first run: Portuguese on a Portuguese system, English on any other."""
    return "pt_BR" if QLocale.system().name().startswith("pt") else "en"
