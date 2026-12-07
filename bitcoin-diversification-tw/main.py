"""執行現階段已實作的 00 初始化入口。"""

from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    run_path(str(Path(__file__).parent / "scripts/00_setup_project.py"), run_name="__main__")
