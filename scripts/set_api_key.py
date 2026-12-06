"""Save a replacement project secret from a private terminal prompt."""

from getpass import getpass
from pathlib import Path
import re

from dotenv import set_key


if __name__ == "__main__":
    key = getpass("Paste your new OpenAI secret key (input is hidden), then press Enter: ").strip()
    if not re.fullmatch(r"sk-[A-Za-z0-9_-]+", key):
        raise SystemExit("Expected the complete secret copied when the key was created.")
    set_key(str(Path(__file__).resolve().parents[1] / ".env"), "COURSEMATE_API_KEY", key)
    print("Replacement saved. Restart CourseMate to load it.")
