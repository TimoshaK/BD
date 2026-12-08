# -*- coding: utf-8 -*-
"""Точка входа приложения «IT-Школа».

Запуск:
    py "путь\\к\\itschool_app\\run.py"
"""

import os
import sys

# Чтобы модули приложения (config/db/queries/...) находились при любом способе запуска.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import App  # noqa: E402


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
