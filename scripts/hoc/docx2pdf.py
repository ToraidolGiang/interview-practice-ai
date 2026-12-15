"""Đổi các docx trong config sang PDF bằng LibreOffice (chạy một lần, kết quả để trong tai-lieu-pdf/).

Dùng: python scripts/hoc/docx2pdf.py [--root R] [--config C] [--out DIR]
Tên PDF = tên docx bỏ dấu, chữ thường, nối bằng "-". In bảng: docx, số trang, tỉ lệ chữ PDF/docx.
Tỉ lệ < 0.7 hoặc 0 trang = nghi vỡ bố cục -> ghi "VO", exit != 0.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

import fitz
import yaml

SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"
MIN_RATIO = 0.7
TIMEOUT_S = 240


def slug(name: str) -> str:
    s = name.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def docx_words(path: Path) -> int:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    text = re.sub(r"<[^>]+>", " ", xml)
    return len(text.split())


def pdf_info(path: Path) -> tuple[int, int]:
    with fitz.open(path) as doc:
        return doc.page_count, sum(len(p.get_text().split()) for p in doc)


def convert(src: Path, out_dir: Path) -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        stage = tmp_dir / (slug(src.stem) + ".docx")
        shutil.copyfile(src, stage)
        profile = (tmp_dir / "profile").as_uri()
        cmd = [SOFFICE, f"-env:UserInstallation={profile}", "--headless", "--convert-to", "pdf",
               "--outdir", str(tmp_dir), str(stage)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S)
        produced = stage.with_suffix(".pdf")
        if res.returncode != 0 or not produced.exists():
            raise RuntimeError(f"soffice lỗi: {res.stderr.strip() or res.stdout.strip()}")
        out_dir.mkdir(parents=True, exist_ok=True)
        dest = out_dir / produced.name
        shutil.copyfile(produced, dest)
        return dest


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(here.parent.parent))
    ap.add_argument("--config")
    ap.add_argument("--out")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    cfg_path = Path(args.config) if args.config else root / "docs/bao-ve/cong-hoc/config.yml"
    out_dir = Path(args.out) if args.out else root / "docs/bao-ve/cong-hoc/tai-lieu-pdf"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    bad = 0
    print(f"{'docx':<60} {'trang':>5} {'ti le chu':>9}  ket qua")
    for item in cfg["thu_vien"]["docx"]:
        src = root / item["path"]
        try:
            pdf = convert(src, out_dir)
            pages, pw = pdf_info(pdf)
            dw = docx_words(src)
            ratio = pw / dw if dw else 0.0
            ok = pages > 0 and ratio >= MIN_RATIO
            verdict = "ok" if ok else "VO"
            print(f"{item['path']:<60} {pages:>5} {ratio:>9.2f}  {verdict} -> {pdf.name}")
            bad += 0 if ok else 1
        except (RuntimeError, OSError, subprocess.TimeoutExpired, zipfile.BadZipFile) as exc:
            print(f"{item['path']:<60} {'-':>5} {'-':>9}  LOI {exc}")
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
