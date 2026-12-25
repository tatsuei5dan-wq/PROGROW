"""Create a release from application files only, without local history or credentials."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
files = [root / name for name in (
    "app.py", "wsgi.py", "learning.py", "problems.py", "rating.py", "requirements.txt"
)]
for pattern in ("templates/*.html", "static/*.css", "static/*.js", "static/*.mp3"):
    files.extend(sorted(root.glob(pattern)))
output = root / "instance" / "progrow-public.zip"
output.parent.mkdir(exist_ok=True)
with ZipFile(output, "w", ZIP_DEFLATED) as release:
    for path in files:
        if path.is_symlink() or path.resolve().parent not in (root, root / "templates", root / "static"):
            raise ValueError(path)
        release.write(path, path.relative_to(root))
print(output)
