"""Build a small, reproducible allowlisted submission without local secrets."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ["app", "scripts", "tests", "data", "artifacts", "docs"]
FILES = ["README.md", "requirements.txt", "requirements-dev.txt", "main.py", "vercel.json",
         ".env.example", ".gitignore", ".vercelignore", ".python-version", "pytest.ini", "run.ps1"]

if __name__ == "__main__":
    output = ROOT / "dist" / "ITA203-Orderly.zip"
    output.parent.mkdir(exist_ok=True)
    paths = [ROOT / filename for filename in FILES]
    for folder in FOLDERS:
        paths.extend(p for p in (ROOT / folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    paths = sorted(set(paths))
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in paths:
            if path.name == ".env" or path.suffix in {".db", ".pyc", ".pdf"}:
                raise RuntimeError(f"Refusing unexpected file: {path.name}")
            archive.write(path, "ITA203-Orderly/" + path.relative_to(ROOT).as_posix())
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert not any(name.endswith("/.env") or "/.venv/" in name for name in archive.namelist())
    assert output.stat().st_size < 50_000_000
    print(f"Created {output.name}: {len(paths)} files, {output.stat().st_size:,} bytes; ZIP integrity OK.")
