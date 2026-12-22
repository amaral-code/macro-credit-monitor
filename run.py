"""One command for the whole project: python run.py

Updates the data from the Central Bank, repeats the study and rebuilds the dashboard.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = ["extract.bcb", "analysis.run", "dashboard.build"]

if __name__ == "__main__":
    for step in STEPS:
        print(f"== {step}", flush=True)
        subprocess.run([sys.executable, "-X", "utf8", "-m", step], cwd=ROOT, check=True)
