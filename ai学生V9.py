"""Typlore V9 modern desktop entry point."""

from __future__ import annotations

import sys
import tkinter as tk

from ai_student.cli import main as data_main
from ai_student.ui.v9_app import V9App


APP_NAME = "AI学生 V9"
APP_VERSION = "9.0.0"


def main(argv=None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["--data"]:
        return data_main(arguments[1:])
    if "--version" in arguments:
        print("AI学生 V" + APP_VERSION)
        return 0
    if "--selftest" in arguments:
        import ai_student_legacy as legacy

        return legacy.main(["--selftest"])
    smoke = "--smoke" in arguments
    root = tk.Tk()
    app = V9App(root)
    if smoke:
        root.withdraw()
        root.after(1800, app.close)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
