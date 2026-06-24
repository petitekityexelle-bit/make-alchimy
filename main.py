from gui import AlchemyApp
import sys


def venv_check():
    # if running in a virtual environment, sys.base_prefix will differ from sys.prefix
    try:
        in_venv = sys.prefix != getattr(sys, 'base_prefix', sys.prefix)
    except Exception:
        in_venv = False
    if not in_venv:
        print("[WARN] It looks like you're not running inside a virtual environment (venv).\nPlease activate your venv before running the app to ensure correct dependencies.")


if __name__ == "__main__":
    venv_check()
    AlchemyApp().run()
