"""Convenience entry point: `python run.py` launches the Streamlit app.

Equivalent to `streamlit run app/frontend.py`, provided so the README's
"Running locally" instructions have a single obvious command.
"""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    frontend = Path(__file__).parent / "app" / "frontend.py"
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(frontend)])
