"""Make project root importable so tests work without setting PYTHONPATH.
Cho phép import module ở thư mục gốc, không cần đặt PYTHONPATH.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
