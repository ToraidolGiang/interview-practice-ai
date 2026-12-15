"""Dựng cổng học tập: bài md + thư viện tài liệu -> docs/bao-ve/cong-hoc/dist/index.html (độc lập) + assets/.

Dùng:  python scripts/hoc/build.py [--only B4,B5] [--check] [--root R] [--config C] [--template-dir T] [--out O]
  --check  chỉ kiểm, không ghi gì.
  --only   chỉ dựng/kiểm các bài có mã đã nêu (thư viện vẫn nạp đủ).
Lỗi in thành bảng, exit 1, dist cũ không bị đụng (ghi vào dist.tmp rồi đổi tên).

Năm cú pháp trong bài md (đường dẫn từ gốc repo, dòng đánh số từ 1):
  [[src path:L1-L2 hl="..."]]          đoạn nguyên văn từ git (HEAD), tối đa 40 dòng, hl bắt buộc và phải nằm trong đoạn
  [[doc path#slug]] | [[doc path:L1-L2]]   md trong thư viện (allowlist theo config)
  [[pdf path p=7 q="..."]]             trang PDF; q phải nằm trong văn bản trang p
  ![[img path "chú thích"]]            ảnh png/jpg
  :::doccode path L1-L2 ... :::        khối đọc code, cụm "@@ a-b" + nhãn Nó làm gì / Vì sao / Ví dụ vào-ra

Lớp HTML do build sinh ra (template/CSS dựa vào):
  a.cite[data-cite=<id>][data-kind=src|doc|pdf|doccode]  (doc có thêm data-doc, data-anchor)
  figure.fig > a.zoom > img[data-src-path] + figcaption
  div.doccode[data-cite] > div.doccode-head, pre.doccode-code > code > span.cl[data-n][data-cum] > i.ln,
                           div.doccode-notes > div.cum[data-l1][data-l2][data-cum] > p > strong
Mã neo tiêu đề của bài có tiền tố "<mã bài>-".

Template: scripts/hoc/template/{index.html.tpl,style.css,app.js}. Chỗ nhúng: {{STYLE}}, {{DATA}}, {{SCRIPT}}
(nếu token nằm trong <style>/<script> sẵn thì chỉ thay phần ruột; thiếu token thì chèn trước </head> / </body>).
"""
import argparse
import hashlib
import html as html_lib
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

import fitz
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import library  # noqa: E402

# Ngưỡng (chỉ lập trình viên sửa)
MAX_SRC_LINES = 40
MAX_CUM_LINES = 12
MAX_CODE_BLOCKS = 60
MAX_TOTAL_BYTES = 60 * 1024 * 1024
PAGE_DPI = 110
ALLOWED_IMG = (".png", ".jpg", ".jpeg")
SECTION_LABELS = (
    ("Nó làm gì", re.compile(r"^Nó làm gì\s*:\s*(.*)$")),
    ("Vì sao", re.compile(r"^Vì sao\s*:\s*(.*)$")),
    ("Ví dụ vào-ra", re.compile(r"^Ví dụ vào\s*[-/–]?\s*ra\s*:\s*(.*)$")),
)

_Q = r'"(?:[^"\\]|\\.)*"'
MACRO = re.compile(r"(!?)\[\[(\w+)\b((?:" + _Q + r'|[^\]"]|\](?!\]))*)\]\]')
ARG = re.compile(r"(?:(\w+)=)?(" + _Q + r'|[^\s"]+)')
RANGE = re.compile(r"^(.*?):L?(\d+)(?:-L?(\d+))?$")
HEAD_DOCCODE = re.compile(r"^:::doccode\s+(.+?)\s*$")
RAW_FORBIDDEN = re.compile(r"<\s*(?:script|iframe|object|embed)\b|javascript:|\son\w+\s*=", re.I)


class Err:
    def __init__(self, code, where, syntax, cause, detail=""):
        self.code, self.where, self.syntax, self.cause, self.detail = code, where, syntax, cause, detail


class Ctx:
    """Trạng thái một lần dựng."""

    def __init__(self, root, cfg, repo, assets, lib, check):
        self.root, self.cfg, self.repo, self.assets, self.lib = root, cfg, repo, assets, lib
        self.check = check
        self.errors = []
        self.citations = {}
        self.cite_where = {}
        self.lib_md = {m["path"]: m for m in lib["md"]}
        self.gh = repo.github_base()
        self.commit = repo.head()
        self._pdf_text = {}
        self.code_blocks = 0

    def err(self, code, where, syntax, cause, detail=""):
        self.errors.append(Err(code, where, syntax, cause, detail))

    # ---- nguồn từ git ----
    def source_lines(self, path, where, syntax):
        """Dòng của file tại HEAD; None nếu lỗi (đã ghi lỗi)."""
        if path.startswith("/") or ".." in path.split("/") or ":" in path:
            self.err("K1", where, syntax, "đường dẫn phải tính từ gốc repo, không có .. hay :")
            return None
        if library.DENY_PATH.search(path):
            self.err("K2", where, syntax, "không được trích file bí mật (.env, application-*.yml)")
            return None
        data = self.repo.blob(path)
        if data is None:
            why = "file chưa commit (không có trong git HEAD)" if (self.root / path).is_file() else "file không có"
            self.err("K1", where, syntax, why, path)
            return None
        if self.repo.dirty(path):
            self.err("K1", where, syntax, "file có thay đổi chưa commit", path)
            return None
        try:
            return library.split_lines(data.decode("utf-8"))
        except UnicodeDecodeError:
            self.err("K1", where, syntax, "file không phải UTF-8", path)
            return None

    def add_cite(self, key, record, where):
        cid = "c" + hashlib.sha1(json.dumps(key, ensure_ascii=False).encode("utf-8")).hexdigest()[:8]
        if cid not in self.citations:
            self.citations[cid] = record
            self.cite_where[cid] = where
        return cid

    def href_pair(self, path, l1, l2):
        rel = library.UP_TO_ROOT + path
        gh = f"{self.gh}/blob/{self.commit}/{path}" if self.gh and self.commit else ""
        if gh and l1:
            gh += f"#L{l1}" + (f"-L{l2}" if l2 and l2 != l1 else "")
        return rel, gh

    # ---- 5 cú pháp ----
    def cite_src(self, path, l1, l2, hl, where, syntax):
        lines = self.source_lines(path, where, syntax)
        if lines is None:
            return None
        if l1 < 1 or l2 < l1:
            self.err("K1", where, syntax, "khoảng dòng không hợp lệ", f"{l1}-{l2}")
            return None
        if l2 > len(lines):
            self.err("K1", where, syntax, f"dòng vượt file (file có {len(lines)} dòng)", f"{path}:{l1}-{l2}")
            return None
        if l2 - l1 + 1 > MAX_SRC_LINES:
            self.err("K1", where, syntax, f"đoạn trích quá {MAX_SRC_LINES} dòng", f"{l2 - l1 + 1} dòng")
            return None
        text = "\n".join(lines[l1 - 1:l2])
        if hl is not None:
            if hl == "":
                self.err("K1", where, syntax, "hl rỗng")
                return None
            if hl not in text:
                self.err("K1", where, syntax, "hl không nằm trong đoạn dòng này",
                         f"{hl[:60]!r} → {text.replace(chr(10), ' ⏎ ')[:80]!r}")
                return None
        rel, gh = self.href_pair(path, l1, l2)
        rec = {"kind": "src", "path": path, "l1": l1, "l2": l2, "text": text, "hl": hl or "",
               "href_rel": rel, "href_gh": gh, "page_img": ""}
        return self.add_cite(["src", path, l1, l2, hl], rec, where)

    def cite_doc(self, path, anchor, l1, l2, where, syntax):
        item = self.lib_md.get(path)
        if item is None:
            self.err("K1", where, syntax, "md không thuộc allowlist thư viện (config.thu_vien.md_bao_gom)", path)
            return None
        text = ""
        if anchor and anchor not in {h["slug"] for h in item["headings"]}:
            sample = ", ".join(h["slug"] for h in item["headings"][:5])
            self.err("K1", where, syntax, "slug không có trong md", f"{anchor} (có: {sample})")
            return None
        if l1:
            lines = library.split_lines((self.root / path).read_text(encoding="utf-8", errors="replace"))
            if l1 < 1 or l2 < l1 or l2 > len(lines):
                self.err("K1", where, syntax, f"dòng vượt file (file có {len(lines)} dòng)", f"{l1}-{l2}")
                return None
            text = "\n".join(lines[l1 - 1:l2])
        rel, gh = self.href_pair(path, l1, l2)
        rec = {"kind": "doc", "path": path, "l1": l1 or 0, "l2": l2 or 0, "text": text, "hl": "", "anchor": anchor or "",
               "title": item["title"], "href_rel": rel, "href_gh": gh, "page_img": ""}
        return self.add_cite(["doc", path, anchor, l1, l2], rec, where)

    def pdf_pages(self, path):
        if path not in self._pdf_text:
            with fitz.open(self.root / path) as doc:
                self._pdf_text.setdefault(path, [re.sub(r"\s+", " ", p.get_text()).casefold() for p in doc])
        return self._pdf_text[path]

    def cite_pdf(self, path, page, q, where, syntax):
        if not path.lower().endswith(".pdf") or not (self.root / path).is_file() or ".." in path.split("/"):
            self.err("K1", where, syntax, "file PDF không có", path)
            return None
        if library.DENY_PATH.search(path):
            self.err("K2", where, syntax, "không được trích file bí mật")
            return None
        pages = self.pdf_pages(path)
        if page < 1 or page > len(pages):
            self.err("K1", where, syntax, f"trang vượt file (PDF có {len(pages)} trang)", f"p={page}")
            return None
        needle = re.sub(r"\s+", " ", q).casefold().strip()
        if not needle:
            self.err("K1", where, syntax, "q rỗng")
            return None
        if needle not in pages[page - 1]:
            found = [i + 1 for i, t in enumerate(pages) if needle in t]
            self.err("K1", where, syntax, "q không nằm trong văn bản trang này",
                     f"p={page}; q có ở trang: {found[:5] if found else 'không trang nào'}")
            return None
        asset = self.assets.add("pdf", path)
        img = self.assets.add_page(path, page)
        rel, _ = self.href_pair(path, 0, 0)
        rec = {"kind": "pdf", "path": path, "l1": page, "l2": page, "page": page, "text": q, "hl": q,
               "href_rel": rel, "href_gh": "", "href_asset": f"{asset}#page={page}", "page_img": img}
        return self.add_cite(["pdf", path, page, q], rec, where)

    def cite_img(self, path, caption, where, syntax):
        if Path(path).suffix.lower() not in ALLOWED_IMG:
            self.err("K1", where, syntax, "ảnh phải là png/jpg", path)
            return None
        if ".." in path.split("/") or not (self.root / path).is_file():
            self.err("K1", where, syntax, "file ảnh không có", path)
            return None
        if library.DENY_PATH.search(path):
            self.err("K2", where, syntax, "không được dùng file bí mật")
            return None
        if not caption.strip():
            self.err("K1", where, syntax, "thiếu chú thích ảnh")
            return None
        asset = self.assets.add("img", path)
        rel, _ = self.href_pair(path, 0, 0)
        rec = {"kind": "img", "path": path, "l1": 0, "l2": 0, "text": caption, "hl": "",
               "href_rel": rel, "href_gh": "", "href_asset": asset, "page_img": ""}
        return self.add_cite(["img", path], rec, where), asset


def unquote(v):
    if v.startswith('"') and v.endswith('"') and len(v) >= 2:
        return re.sub(r"\\(.)", r"\1", v[1:-1])
    return v


def parse_args(argstr):
    pos, kv = [], {}
    for m in ARG.finditer(argstr):
        if m.group(1):
            kv[m.group(1)] = unquote(m.group(2))
        else:
            pos.append(unquote(m.group(2)))
    return pos, kv


def parse_range(spec):
    m = RANGE.match(spec)
    if not m:
        return None
    l1 = int(m.group(2))
    return m.group(1), l1, int(m.group(3)) if m.group(3) else l1


def esc(s):
    return html_lib.escape(s, quote=True)


def chip(cid, kind, label, extra=""):
    return f'<a class="cite" href="#c-{cid}" data-cite="{cid}" data-kind="{kind}"{extra}>{esc(label)}</a>'


def inline_markup(text):
    """Lời giải thích trong khối doccode: escape, `code` -> <code>."""
    parts = re.split(r"(`[^`]*`)", text)
    return "".join(f"<code>{esc(p[1:-1])}</code>" if p.startswith("`") and p.endswith("`") and len(p) > 1 else esc(p)
                   for p in parts)


def build_doccode(ctx, lines, start, where_prefix, offset, stash_fn):
    """lines[start] là dòng ':::doccode ...'. Trả (chỉ số dòng kế tiếp, token | None)."""
    i = start + 1
    body = []
    while i < len(lines) and lines[i].strip() != ":::":
        body.append((i, lines[i]))
        i += 1
    end = i + 1  # bỏ dòng :::
    where = f"{where_prefix}:{start + 1 + offset}"
    syntax = "doccode"
    if i >= len(lines):
        ctx.err("CUPHAP", where, syntax, "khối doccode thiếu dòng ':::' kết thúc")
        return len(lines), None
    spec = HEAD_DOCCODE.match(lines[start]).group(1) if HEAD_DOCCODE.match(lines[start]) else ""
    m = re.match(r"^(\S+)\s+L?(\d+)-L?(\d+)$", spec) or re.match(r"^(\S+?):L?(\d+)-L?(\d+)$", spec)
    if not m:
        ctx.err("CUPHAP", where, syntax, "dòng mở phải là ':::doccode <path> <L1>-<L2>'", lines[start][:60])
        return end, None
    path, l1, l2 = m.group(1), int(m.group(2)), int(m.group(3))
    src_lines = ctx.source_lines(path, where, syntax)
    if src_lines is None:
        return end, None
    if l1 < 1 or l2 < l1 or l2 > len(src_lines):
        ctx.err("K1", where, syntax, f"dòng vượt file (file có {len(src_lines)} dòng)", f"{l1}-{l2}")
        return end, None
    if l2 - l1 + 1 > MAX_SRC_LINES:
        ctx.err("K1", where, syntax, f"khối quá {MAX_SRC_LINES} dòng", f"{l2 - l1 + 1} dòng")
        return end, None
    # tách cụm
    groups, cur = [], None
    for idx, raw in body:
        mm = re.match(r"^@@\s*(\d+)-(\d+)\s*$", raw.strip())
        if mm:
            cur = {"a": int(mm.group(1)), "b": int(mm.group(2)), "line": idx + 1, "labels": {}, "last": None}
            groups.append(cur)
        elif cur is None:
            if raw.strip():
                ctx.err("CUPHAP", f"{where_prefix}:{idx + 1 + offset}", syntax, "nội dung đứng trước cụm '@@ a-b'")
        else:
            for name, rx in SECTION_LABELS:
                lm = rx.match(raw.strip())
                if lm:
                    cur["labels"][name] = lm.group(1).strip()
                    cur["last"] = name
                    break
            else:
                if raw.strip() and cur["last"]:
                    cur["labels"][cur["last"]] += " " + raw.strip()
                elif raw.strip():
                    ctx.err("CUPHAP", f"{where_prefix}:{idx + 1 + offset}", syntax, "dòng không thuộc nhãn nào")
    if not groups:
        ctx.err("K1", where, syntax, "khối doccode chưa có cụm '@@ a-b'")
        return end, None
    ok = True
    prev_b = None
    for g in sorted(groups, key=lambda g: g["a"]):
        gw = f"{where_prefix}:{g['line'] + offset}"
        if g["a"] < l1 or g["b"] > l2 or g["a"] > g["b"]:
            ctx.err("K1", gw, syntax, f"cụm {g['a']}-{g['b']} ngoài đoạn {l1}-{l2}")
            ok = False
        elif g["b"] - g["a"] + 1 > MAX_CUM_LINES:
            ctx.err("K1", gw, syntax, f"cụm quá {MAX_CUM_LINES} dòng", f"{g['b'] - g['a'] + 1} dòng")
            ok = False
        if prev_b is not None and g["a"] <= prev_b:
            ctx.err("K1", gw, syntax, "cụm chồng lên cụm trước", f"{g['a']} ≤ {prev_b}")
            ok = False
        prev_b = max(prev_b or 0, g["b"])
        for name, _ in SECTION_LABELS:
            if not g["labels"].get(name):
                ctx.err("K1", gw, syntax, f"thiếu hoặc rỗng nhãn '{name}'")
                ok = False
    if not ok:
        return end, None
    ctx.code_blocks += 1
    text = "\n".join(src_lines[l1 - 1:l2])
    rel, gh = ctx.href_pair(path, l1, l2)
    cid = ctx.add_cite(["doccode", path, l1, l2], {"kind": "doccode", "path": path, "l1": l1, "l2": l2, "text": text,
                                                   "hl": "", "href_rel": rel, "href_gh": gh, "page_img": ""}, where)
    cum_of = {}
    ordered = sorted(groups, key=lambda g: g["a"])
    for n, g in enumerate(ordered, 1):
        for ln in range(g["a"], g["b"] + 1):
            cum_of[ln] = n
    code = []
    for ln in range(l1, l2 + 1):
        cum = f' data-cum="{cum_of[ln]}"' if ln in cum_of else ""
        code.append(f'<span class="cl" data-n="{ln}"{cum}><i class="ln">{ln}</i>{esc(src_lines[ln - 1])}</span>')
    notes = []
    for n, g in enumerate(ordered, 1):
        paras = "".join(f"<p><strong>{name}:</strong> {inline_markup(g['labels'][name])}</p>" for name, _ in SECTION_LABELS)
        notes.append(f'<div class="cum" data-cum="{n}" data-l1="{g["a"]}" data-l2="{g["b"]}" tabindex="0" role="button">'
                     f'<h4>Dòng {g["a"]}–{g["b"]}</h4>{paras}</div>')
    out = (f'<div class="doccode" data-cite="{cid}"><div class="doccode-head">{chip(cid, "doccode", f"{Path(path).name}:{l1}-{l2}")}</div>'
           f'<pre class="doccode-code"><code>{chr(10).join(code)}</code></pre>'
           f'<div class="doccode-notes">{"".join(notes)}</div></div>')
    return end, stash_fn(out)


def process_lesson(ctx, ma, body, offset):
    """Thay 5 cú pháp bằng token, dựng md, thay token bằng HTML. Trả (html, headings)."""
    lines = body.split("\n")
    stash = {}

    def stash_fn(htm):
        tok = f"ZZSTASH{len(stash)}ZZ"
        stash[tok] = htm
        return tok

    out, i, in_fence = [], 0, False
    while i < len(lines):
        ln = lines[i]
        where = f"{ma}:{offset + i + 1}"
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(ln)
            i += 1
            continue
        if in_fence:
            out.append(ln)
            i += 1
            continue
        if ln.startswith(":::doccode"):
            nxt, tok = build_doccode(ctx, lines, i, ma, offset, stash_fn)
            out.append(f"\n{tok}\n" if tok else "")
            i = nxt
            continue
        parts = re.split(r"(`[^`]*`)", ln)
        for k in range(0, len(parts), 2):
            parts[k] = replace_macros(ctx, parts[k], where, stash_fn)
        out.append("".join(parts))
        i += 1
    html, heads = library.render_markdown("\n".join(out), prefix=f"{ma}-")
    for tok, htm in stash.items():
        html = html.replace(f"<p>{tok}</p>", htm).replace(tok, htm)
    return html, heads


def replace_macros(ctx, text, where, stash_fn):
    def sub(m):
        bang, name, argstr = m.group(1), m.group(2), m.group(3)
        syntax = f"{bang}[[{name} …]]"
        pos, kv = parse_args(argstr)
        if name not in ("src", "doc", "pdf", "img"):
            ctx.err("CUPHAP", where, syntax, "cú pháp không có (chỉ: src, doc, pdf, img, doccode)", m.group(0)[:60])
            return ""
        if (name == "img") != (bang == "!"):
            ctx.err("CUPHAP", where, syntax, "img phải viết ![[img ...]]; src/doc/pdf viết [[...]] không có !")
            return ""
        if not pos:
            ctx.err("CUPHAP", where, syntax, "thiếu đường dẫn", m.group(0)[:60])
            return ""
        if name == "src":
            r = parse_range(pos[0])
            if not r or "hl" not in kv:
                ctx.err("CUPHAP", where, syntax, "cần dạng [[src path:L1-L2 hl=\"...\"]] (hl bắt buộc)", m.group(0)[:60])
                return ""
            cid = ctx.cite_src(r[0], r[1], r[2], kv["hl"], where, syntax)
            return chip(cid, "src", f"{Path(r[0]).name}:{r[1]}" + (f"-{r[2]}" if r[2] != r[1] else "")) if cid else ""
        if name == "doc":
            spec = pos[0]
            anchor, l1, l2, path = "", 0, 0, spec
            if "#" in spec:
                path, anchor = spec.split("#", 1)
            elif parse_range(spec):
                path, l1, l2 = parse_range(spec)
            cid = ctx.cite_doc(path, anchor, l1, l2, where, syntax)
            if not cid:
                return ""
            label = ctx.lib_md[path]["title"] + (f" › {anchor}" if anchor else (f" :{l1}-{l2}" if l1 else ""))
            return chip(cid, "doc", label, f' data-doc="{esc(path)}" data-anchor="{esc(anchor)}"')
        if name == "pdf":
            if "p" not in kv or "q" not in kv or not kv["p"].isdigit():
                ctx.err("CUPHAP", where, syntax, "cần dạng [[pdf path p=7 q=\"...\"]]", m.group(0)[:60])
                return ""
            cid = ctx.cite_pdf(pos[0], int(kv["p"]), kv["q"], where, syntax)
            return chip(cid, "pdf", f"{Path(pos[0]).name} tr.{kv['p']}") if cid else ""
        # img
        if len(pos) < 2:
            ctx.err("CUPHAP", where, syntax, "thiếu chú thích: ![[img path \"chú thích\"]]", m.group(0)[:60])
            return ""
        res = ctx.cite_img(pos[0], pos[1], where, syntax)
        if not res or not res[0]:
            return ""
        cid, asset = res
        return stash_fn(f'<figure class="fig"><a class="zoom" href="{asset}" data-cite="{cid}">'
                        f'<img src="{asset}" alt="{esc(pos[1])}" data-src-path="{esc(pos[0])}" loading="lazy"></a>'
                        f'<figcaption>{esc(pos[1])}</figcaption></figure>')

    text = MACRO.sub(sub, text)
    if "[[" in text:
        ctx.err("CUPHAP", where, "[[ …", "còn '[[' không đúng cú pháp (thiếu ]] hoặc sai tên)", text.strip()[:60])
    return text


class _Indexer(HTMLParser):
    BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "blockquote", "figcaption", "tr", "div"}

    def __init__(self, ma):
        super().__init__(convert_charrefs=True)
        self.ma, self.anchor, self.buf, self.pre, self.entries = ma, "", [], 0, []

    def flush(self):
        text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        self.buf = []
        if len(text) >= 3:
            self.entries.append({"lesson": self.ma, "anchor": self.anchor, "text_norm": library.norm_text(text),
                                 "snippet": text[:160]})

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.flush()
            self.pre += 1
        elif tag in self.BLOCK:
            self.flush()
            if tag[0] == "h" and len(tag) == 2:
                self.anchor = dict(attrs).get("id", self.anchor)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.pre = max(0, self.pre - 1)
        elif tag in self.BLOCK:
            self.flush()

    def handle_data(self, data):
        if not self.pre:
            self.buf.append(data)


def search_index(ma, html):
    ix = _Indexer(ma)
    ix.feed(html)
    ix.flush()
    return ix.entries


def split_front_matter(text):
    if text.startswith("---\n") or text.startswith("---\r\n"):
        m = re.match(r"^---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
        if m:
            meta = yaml.safe_load(m.group(1)) or {}
            return meta, text[m.end():], text[:m.end()].count("\n")
    return {}, text, 0


def lint_lesson_text(ctx, ma, body, offset):
    """K2 trên nguồn bài (số dòng thật), cú pháp bị chặn, và liên kết http(s) nạp tài nguyên (K3)."""
    in_fence = False
    extra = ctx.cfg.get("chan_bi_mat") or []
    for i, ln in enumerate(body.split("\n")):
        where = f"{ma}:{offset + i + 1}"
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
        for label, frag in library.find_secrets(ln, extra, strict=True):
            ctx.err("K2", where, "văn bản bài", f"chuỗi giống bí mật: {label}", frag if not frag.lower().startswith("akia") else frag[:8] + "…")
        if not in_fence and RAW_FORBIDDEN.search(ln):
            ctx.err("CUPHAP", where, "html thô", "không cho phép script/iframe/object/embed/javascript:/onXxx=", ln.strip()[:60])
        if re.search(r'(?:src|srcset)\s*=\s*["\']?https?:|!\[[^\]]*\]\(\s*https?:', ln, re.I):
            ctx.err("K3", where, "ảnh/tài nguyên", "không nạp tài nguyên http(s) (trang phải chạy offline)", ln.strip()[:60])


def lint_lesson_links(ctx, ma, html, body, offset, base_dir):
    html, dead, _ = library.rewrite_links(html, base_dir, ctx.root, ctx.lib_md, ctx.assets)
    lines = body.split("\n")
    for href, why in dead:
        n = next((i + 1 for i, ln in enumerate(lines) if href in ln), 0)
        ctx.err("K3", f"{ma}:{offset + n}" if n else ma, "liên kết", f"liên kết chết: {why}", href)
    return html


def read_template(tdir):
    names = ("index.html.tpl", "style.css", "app.js")
    missing = [n for n in names if not (tdir / n).is_file()]
    if missing:
        raise SystemExit(f"Thiếu template ({tdir}): {', '.join(missing)} — do WP T2 tạo.")
    return [(tdir / n).read_text(encoding="utf-8") for n in names]


def lint_template(ctx, tpl, css, js):
    for name, text in (("index.html.tpl", tpl), ("style.css", css), ("app.js", js)):
        for rx, why in ((r'(?:src|srcset)\s*=\s*["\']?https?:', "src http(s)"), (r"url\(\s*[\"']?https?:", "url(http)"),
                        (r"@import", "@import"), (r"<link[^>]+href\s*=\s*[\"']?https?:", "<link http>"),
                        (r"\bfetch\s*\(", "fetch()"), (r"XMLHttpRequest", "XMLHttpRequest")):
            m = re.search(rx, text, re.I)
            if m:
                ctx.err("K3", f"template/{name}", "template", f"không được nạp tài nguyên ngoài/fetch: {why}", m.group(0)[:50])
    if "</script" in js.lower():
        ctx.err("K3", "template/app.js", "template", "app.js chứa '</script' (vỡ khi nhúng)")


def embed(tpl, css, js, data_json):
    safe = data_json.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")

    def put(text, token, tag, inner, attrs=""):
        rx = re.compile(r"(<" + tag + r"[^>]*>\s*)\{\{" + token + r"\}\}(\s*</" + tag + r">)")
        if rx.search(text):
            return rx.sub(lambda m: m.group(1) + inner + m.group(2), text, count=1)
        full = f"<{tag}{attrs}>{inner}</{tag}>"
        if "{{" + token + "}}" in text:
            return text.replace("{{" + token + "}}", full, 1)
        anchor = "</head>" if tag == "style" else "</body>"
        return text.replace(anchor, full + "\n" + anchor, 1) if anchor in text else text + full

    # Tên token khớp template của T2: {{CSS}}, {{DATA_JSON}}, {{JS}}, {{TITLE}} (vẫn nhận tên cũ STYLE/DATA/SCRIPT)
    css_tok = "CSS" if "{{CSS}}" in tpl else "STYLE"
    data_tok = "DATA_JSON" if "{{DATA_JSON}}" in tpl else "DATA"
    js_tok = "JS" if "{{JS}}" in tpl else "SCRIPT"
    out = tpl.replace("{{TITLE}}", "Cổng học tập bảo vệ InterviewAI")
    out = put(out, css_tok, "style", css)
    out = put(out, data_tok, "script", safe, ' type="application/json" id="data"')
    out = put(out, js_tok, "script", js)
    return out


def table(errors):
    rows = [("LOI-" + e.code, e.where, e.syntax, e.cause, e.detail) for e in errors]
    head = ("LOI", "bài:dòng", "cú pháp", "nguyên nhân", "dòng cũ → nội dung mới")
    cap = (9, 14, 20, 60, 70)
    cells = [head] + [tuple((c if len(c) <= cap[i] else c[:cap[i] - 1] + "…") for i, c in enumerate(r)) for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(5)]
    lines = [" | ".join(c.ljust(widths[i]) for i, c in enumerate(r)).rstrip() for r in cells]
    lines.insert(1, "-+-".join("-" * w for w in widths))
    return "\n".join(lines)


def write_dist(out_dir, assets, index_html, data_fn):
    tmp = out_dir.with_name(out_dir.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    (tmp / "assets").mkdir(parents=True)
    for dest, src in sorted(assets.copies.items()):
        (tmp / dest).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, tmp / dest)
    for dest, (pdf, idx) in sorted(assets.pages.items()):
        (tmp / dest).parent.mkdir(parents=True, exist_ok=True)
        with fitz.open(pdf) as doc:
            doc[idx].get_pixmap(dpi=PAGE_DPI).save(str(tmp / dest))
    assets_bytes = sum(f.stat().st_size for f in (tmp / "assets").rglob("*") if f.is_file())
    html = index_html(data_fn(assets_bytes))
    (tmp / "index.html").write_text(html, encoding="utf-8", newline="\n")
    total = assets_bytes + len(html.encode("utf-8"))
    if total > MAX_TOTAL_BYTES:
        shutil.rmtree(tmp)
        raise SystemExit(f"LOI-DUNG-LUONG: dist {total / 1048576:.1f} MB vượt {MAX_TOTAL_BYTES // 1048576} MB")
    old = out_dir.with_name(out_dir.name + ".old")
    if old.exists():
        shutil.rmtree(old)
    if out_dir.exists():
        out_dir.rename(old)
    tmp.rename(out_dir)
    if old.exists():
        shutil.rmtree(old)
    return total, assets_bytes


def main(argv=None):
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(here.parent.parent))
    ap.add_argument("--config")
    ap.add_argument("--template-dir")
    ap.add_argument("--out")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    cfg_path = Path(args.config) if args.config else root / "docs/bao-ve/cong-hoc/config.yml"
    out_dir = Path(args.out) if args.out else root / "docs/bao-ve/cong-hoc/dist"
    tdir = Path(args.template_dir) if args.template_dir else here / "template"
    if not cfg_path.is_file():
        raise SystemExit(f"Không thấy config: {cfg_path}")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}

    repo = library.Repo(root)
    if not repo.head():
        raise SystemExit(f"{root} không phải repo git có commit")
    assets = library.Assets(root)
    warnings = []
    skip = []
    for d in (out_dir, out_dir.with_name(out_dir.name + ".tmp"), out_dir.with_name(out_dir.name + ".old")):
        try:
            skip.append(d.resolve().relative_to(root).as_posix())
        except ValueError:
            pass
    lib = library.collect(root, cfg, assets, warnings, skip)
    ctx = Ctx(root, cfg, repo, assets, lib, args.check)

    tpl = css = js = ""
    if not args.check:
        tpl, css, js = read_template(tdir)
        lint_template(ctx, tpl, css, js)

    only = {s.strip().lower() for s in args.only.split(",") if s.strip()}
    content_dir = root / cfg.get("thu_muc_bai", "docs/bao-ve/cong-hoc/content")
    lessons, search, seen = [], [], set()
    for f in sorted(content_dir.glob("*.md")) if content_dir.is_dir() else []:
        text = f.read_text(encoding="utf-8")
        meta, body, offset = split_front_matter(text)
        ma = str(meta.get("ma") or f.stem)
        if only and ma.lower() not in only:
            continue
        if ma in seen:
            ctx.err("CUPHAP", f"{ma}", "front-matter", f"trùng mã bài {ma}", f.name)
            continue
        seen.add(ma)
        lint_lesson_text(ctx, ma, body, offset)
        html, heads = process_lesson(ctx, ma, body, offset)
        html = lint_lesson_links(ctx, ma, html, body, offset, f.parent)
        lessons.append({"ma": ma, "title": str(meta.get("tieu_de") or ma), "order": 0, "_thu_tu": meta.get("thu_tu", 9999),
                        "html": html, "toc": [{"id": h["id"], "text": h["text"]} for h in heads if h["level"] in (2, 3)]})
        search.extend(search_index(ma, html))
    if only and not (only <= {x["ma"].lower() for x in lessons}):
        for miss in sorted(only - {x["ma"].lower() for x in lessons}):
            ctx.err("CUPHAP", miss, "--only", "không có bài mã này", str(content_dir))

    order = [str(x) for x in cfg.get("thu_tu", [])]
    lessons.sort(key=lambda x: (order.index(x["ma"]) if x["ma"] in order else len(order), x["_thu_tu"], x["ma"]))
    for n, x in enumerate(lessons, 1):
        x["order"] = n
        del x["_thu_tu"]

    # K2 trên đoạn trích
    extra = cfg.get("chan_bi_mat") or []
    for cid, rec in ctx.citations.items():
        for label, frag in library.find_secrets(rec["text"], extra, strict=True):
            ctx.err("K2", ctx.cite_where[cid], rec["kind"], f"đoạn trích chứa chuỗi giống bí mật: {label}", rec["path"])
    if ctx.code_blocks > MAX_CODE_BLOCKS:
        ctx.err("DUNG-LUONG", "toàn trang", "doccode", f"quá {MAX_CODE_BLOCKS} khối code", str(ctx.code_blocks))

    kinds = {}
    for rec in ctx.citations.values():
        kinds[rec["kind"]] = kinds.get(rec["kind"], 0) + 1
    summary = (f"{len(lessons)} bài; trích dẫn {len(ctx.citations)} {dict(sorted(kinds.items()))}; "
               f"thư viện md {len(lib['md'])}, pdf {len(lib['pdf'])}, ảnh {len(lib['img'])}, docx {len(lib['docx'])}")
    for w in warnings:
        print("CANH-BAO:", w)
    if ctx.errors:
        print(summary)
        print(f"\n{len(ctx.errors)} LỖI — dist không bị ghi.\n")
        print(table(ctx.errors))
        return 1
    if args.check:
        print(f"{summary}\nKIỂM XONG: 0 lỗi (không ghi gì). Tài sản dự kiến {assets.planned_bytes() / 1048576:.1f} MB (chưa gồm ảnh trang PDF).")
        return 0

    def data_for(assets_bytes):
        data = {"commit": ctx.commit, "built_from": repo.branch(), "lessons": lessons, "citations": ctx.citations,
                "library": lib, "search": search,
                "config": {"ten": cfg.get("ten", ""), "nhom": cfg.get("nhom", ""), "ngay_bao_ve": cfg.get("ngay_bao_ve", ""),
                           "thu_tu": order, "assets_mb": round(assets_bytes / 1048576, 1)}}
        return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    total, assets_bytes = write_dist(out_dir, assets, lambda j: embed(tpl, css, js, j), data_for)
    print(f"{summary}\nĐÃ DỰNG {out_dir} — tổng {total / 1048576:.1f} MB (assets {assets_bytes / 1048576:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
