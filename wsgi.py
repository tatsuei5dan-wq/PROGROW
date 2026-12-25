"""Public WSGI entry point. Keep persistent data outside the source tree."""
import os
from pathlib import Path

data = Path.home() / ".progrow"
data.mkdir(mode=0o700, exist_ok=True)
os.environ["PROGROW_PUBLIC"] = "1"
os.environ["PROGROW_DATABASE"] = str(data / "public.sqlite3")

from app import app as application
