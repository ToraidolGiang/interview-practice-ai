"""Thư viện tài liệu và các tiện ích dùng chung cho build.py.

Gồm: truy vấn git (Repo), chép tài sản (Assets), dựng md -> html (render_markdown),
quét chuỗi giống bí mật (find_secrets), và gom thư viện md/PDF/PNG/docx theo config (collect).
"""
import fnmatch
import hashlib
import html as html_lib
import re
import subprocess
import unicodedata
from pathlib import Path

import fitz
import markdown

UP_TO_ROOT = "../../../../"  # từ docs/bao-ve/cong-hoc/dist/index.html về gốc repo

# Chuỗi có GIÁ TRỊ giống bí mật. Giá trị giữ chỗ (${VAR}, <...>, ***, {{...}}) không tính.
_PLACEHOLDER = r"(?!\$\{|<|\*|\{\{|%|\.\.\.|…)"
SECRET_VALUE = [
    ("khoá AWS (AKIA…)", re.compile(r"AKIA[0-9A-Z]{8,}")),
    ("mật khẩu", re.compile(r"(?i)(?<![A-Za-z])(?:password|passwd|pwd)[\"']?\s*[:=]\s*[\"']?" + _PLACEHOLDER + r"[^\s\"',;`)]{3,}")),
    ("khoá API", re.compile(r"(?i)api[_-]?key[\"']?\s*[:=]\s*[\"']?" + _PLACEHOLDER + r"[A-Za-z0-9_\-]{12,}")),
    ("token Bearer", re.compile(r"Bearer\s+[A-Za-z0-9._\-]{16,}")),
    ("khoá sk-…", re.compile(r"\bsk-[A-Za-z0-9]{20,}")),
]
# Nhắc tới đường dẫn file bí mật: chỉ áp cho bài và đoạn trích (nhãn "strict").
SECRET_PATH = [
    ("đường dẫn .env", re.compile(r"(?<!\w)\.env\b")),
    ("đường dẫn application-*.yml", re.compile(r"application-[\w.\-]*\.ya?ml")),
]
DENY_PATH = re.compile(r"(?:^|/)(?:\.env(?:\.[\w\-]+)?|application-[\w.\-]*\.ya?ml)$")


def find_secrets(text, extra=(), strict=False):
    """Trả danh sách (nhãn, chuỗi khớp rút gọn)."""
    found = []
    for label, rx in SECRET_VALUE + (SECRET_PATH if strict else []):
        m = rx.search(text)
        if m:
            found.append((label, m.group(0)[:40]))
    low = text.lower()
    for s in extra:
        if s and s.lower() in low:
            found.append(("chuỗi bị chặn trong config", s[:40]))
    return found


def slugify(value, sep="-"):
    s = value.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    return re.sub(r"[\s-]+", sep, s).strip(sep) or "muc"


def norm_text(text):
    """Bỏ dấu, hạ chữ thường, gộp khoảng trắng (dùng cho chỉ mục tìm kiếm)."""
    s = text.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def split_lines(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


class Repo:
    """Đọc git: nội dung tại HEAD, trạng thái thay đổi, commit."""

    def __init__(self, root):
        self.root = Path(root)
        self._blob = {}
        self._dirty = {}

    def _git(self, *args):
        res = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True)
        return res.stdout if res.returncode == 0 else None

    def head(self):
        out = self._git("rev-parse", "HEAD")
        return out.decode().strip() if out else ""

    def branch(self):
        out = self._git("rev-parse", "--abbrev-ref", "HEAD")
        return out.decode().strip() if out else ""

    def github_base(self):
        out = self._git("remote", "get-url", "origin")
        url = out.decode().strip() if out else ""
        m = re.match(r"(?:https://github\.com/|git@github\.com:)([^/]+/[^/]+?)(?:\.git)?$", url)
        return f"https://github.com/{m.group(1)}" if m else ""

    def blob(self, path):
        if path not in self._blob:
            data = self._git("show", f"HEAD:{path}")
            self._blob[path] = data
        return self._blob[path]

    def dirty(self, path):
        if path not in self._dirty:
            out = self._git("status", "--porcelain", "--", path)
            self._dirty[path] = bool(out and out.strip())
        return self._dirty[path]


class Assets:
    """Kế hoạch chép tài sản vào dist/assets; chỉ chép khi ghi thật."""

    def __init__(self, root):
        self.root = Path(root)
        self.copies = {}      # dest_rel -> src abs
        self.pages = {}       # dest_rel -> (pdf abs, page index 0-based)

    def add(self, kind, rel_path):
        p = Path(rel_path)
        h = hashlib.sha1(rel_path.encode("utf-8")).hexdigest()[:6]
        dest = f"assets/{kind}/{slugify(p.stem)[:40]}-{h}{p.suffix.lower()}"
        self.copies[dest] = self.root / rel_path
        return dest

    def add_page(self, rel_pdf, page):
        h = hashlib.sha1(rel_pdf.encode("utf-8")).hexdigest()[:6]
        dest = f"assets/pages/{slugify(Path(rel_pdf).stem)[:40]}-{h}-p{page}.png"
        self.pages[dest] = (self.root / rel_pdf, page - 1)
        return dest

    def planned_bytes(self):
        return sum(s.stat().st_size for s in self.copies.values() if s.exists())


def render_markdown(text, prefix=""):
    """md -> (html, headings[{id,slug,text,level}]). Mã đề mục có tiền tố để không trùng giữa các bài."""
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": lambda v, s: prefix + slugify(v, s)}},
    )
    out = md.convert(text)
    heads = []

    def walk(tokens):
        for t in tokens:
            heads.append({"id": t["id"], "slug": t["id"][len(prefix):], "text": t["name"], "level": t["level"]})
            walk(t.get("children", []))

    walk(md.toc_tokens)
    return out, heads


_LINK = re.compile(r'(<a\s[^>]*?href=")([^"]*)(")')
_IMG = re.compile(r'(<img\s[^>]*?src=")([^"]*)(")')
_EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.\-]*:|#|//)", re.I)


def rewrite_links(html, base_dir, root, lib_md, assets):
    """Viết lại liên kết tương đối. Trả (html, dead[(href, nguyên nhân)], external_imgs[href])."""
    dead, ext_imgs = [], []

    def target(href):
        path_part = href.split("#", 1)[0].split("?", 1)[0]
        anchor = href.split("#", 1)[1] if "#" in href else ""
        try:
            rel = (Path(base_dir) / path_part).resolve().relative_to(Path(root).resolve())
        except ValueError:
            return None, anchor
        return rel.as_posix(), anchor

    def fix_link(m):
        href = m.group(2)
        if not href or _EXTERNAL.match(href) or href.startswith("assets/"):
            return m.group(0)
        rel, anchor = target(href)
        if rel is None or not (Path(root) / rel).exists():
            dead.append((href, "đích không tồn tại"))
            return m.group(0)
        if rel in lib_md:
            return f'{m.group(1)}#" data-doc="{html_lib.escape(rel)}" data-anchor="{html_lib.escape(anchor)}{m.group(3)}'
        return f"{m.group(1)}{UP_TO_ROOT}{html_lib.escape(rel)}{('#' + anchor) if anchor else ''}{m.group(3)}"

    def fix_img(m):
        src = m.group(2)
        if re.match(r"^https?:", src, re.I):
            ext_imgs.append(src)
            return m.group(0)
        if not src or _EXTERNAL.match(src) or src.startswith("assets/"):
            return m.group(0)
        rel, _ = target(src)
        if rel is None or not (Path(root) / rel).is_file():
            dead.append((src, "ảnh không tồn tại"))
            return m.group(0)
        if Path(rel).suffix.lower() not in (".png", ".jpg", ".jpeg"):
            dead.append((src, "ảnh không phải png/jpg"))
            return m.group(0)
        return f"{m.group(1)}{assets.add('img', rel)}{m.group(3)}"

    return _IMG.sub(fix_img, _LINK.sub(fix_link, html)), dead, ext_imgs


def _match_any(rel, patterns):
    return any(fnmatch.fnmatch(rel, p) for p in patterns)


def _glob(root, includes, excludes, skip=()):
    found = set()
    for pat in includes:
        for p in Path(root).glob(pat):
            if p.is_file():
                rel = p.relative_to(root).as_posix()
                if not _match_any(rel, excludes) and not any(rel == k or rel.startswith(k + "/") for k in skip):
                    found.add(rel)
    return sorted(found)


def collect(root, cfg, assets, warnings, skip=()):
    """Gom thư viện. md bị loại (có bí mật/script) hoặc liên kết chết đều ghi vào `warnings`."""
    root = Path(root)
    tv = cfg.get("thu_vien", {})
    extra = cfg.get("chan_bi_mat") or []
    titles = tv.get("tieu_de") or {}
    lib = {"md": [], "pdf": [], "img": [], "docx": []}

    md_paths = _glob(root, tv.get("md_bao_gom", []), tv.get("md_loai_tru", []), skip)
    kept = []
    for rel in md_paths:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        bad = find_secrets(text, extra)
        if re.search(r"<\s*script|javascript:", text, re.I):
            bad.append(("script trong md", ""))
        if bad:
            warnings.append(f"thư viện bỏ {rel}: {bad[0][0]}")
            continue
        kept.append((rel, text))
    lib_md = {rel for rel, _ in kept}
    for i, (rel, text) in enumerate(kept):
        html, heads = render_markdown(text, prefix=f"d{i}-")
        html, dead, _ = rewrite_links(html, (root / rel).parent, root, lib_md, assets)
        for href, why in dead:
            warnings.append(f"thư viện {rel}: liên kết chết {href} ({why})")
        m = re.search(r"^#\s+(.+?)\s*$", text, re.M)
        title = titles.get(rel) or (m.group(1) if m else Path(rel).stem)
        lib["md"].append({"path": rel, "title": title, "html": html, "headings": heads})

    docx_titles = {}
    for item in tv.get("docx", []):
        rel = item["path"]
        docx_titles[slugify(Path(rel).stem)] = item["title"]
        entry = {"path": rel, "title": item["title"], "asset": None, "pdf": None}
        if (root / rel).is_file():
            entry["asset"] = assets.add("docx", rel)
        else:
            warnings.append(f"thư viện: docx không có {rel}")
        lib["docx"].append(entry)

    for rel in _glob(root, tv.get("pdf_bao_gom", []), tv.get("pdf_loai_tru", []), skip):
        with fitz.open(root / rel) as doc:
            pages = doc.page_count
        stem_slug = slugify(Path(rel).stem)
        converted = "/tai-lieu-pdf/" in f"/{rel}"
        title = titles.get(rel) or docx_titles.get(stem_slug) or Path(rel).stem
        group = "Tài liệu dự án (PDF chuyển từ Word)" if converted else "PDF khác"
        asset = assets.add("pdf", rel)
        lib["pdf"].append({"path": rel, "title": title, "asset": asset, "pages": pages, "group": group})
        for d in lib["docx"]:
            if slugify(Path(d["path"]).stem) == stem_slug and converted:
                d["pdf"] = asset

    names = tv.get("ten_nhom_anh") or {}
    for rel in _glob(root, tv.get("anh_bao_gom", []), [], skip):
        stem = Path(rel).stem
        prefix = stem.split("-", 1)[0]
        lib["img"].append({"path": rel, "title": titles.get(rel) or stem,
                           "asset": assets.add("img", rel), "group": names.get(prefix, prefix)})
    return lib
