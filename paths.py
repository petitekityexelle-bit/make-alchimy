import os
import sys


def resource_path(*parts):
    """Return a path usable both from source and from a PyInstaller bundle."""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, *parts)
