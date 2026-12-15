"""Tự thử build.py trên repo giả (fixture) — một tập lệnh, không cần pytest.

Chạy: python scripts/hoc/selftest.py   (exit 0 = xanh)
Mỗi ca xấu: dựng bản đúng -> đo băm dist -> làm hỏng -> build phải exit != 0, in đúng nguyên nhân, dist y nguyên.
Template dùng ở đây là KHUNG TỐI THIỂU tạm của selftest (không phải template thật của WP T2).
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz

BUILD = Path(__file__).resolve().parent / "build.py"
CONTENT = "docs/bao-ve/cong-hoc/content/B0.md"
JAVA = "\n".join([
    "public class Demo {", "  int total(int a, int b) {", "    return a + b;", "  }", "  int grade(int s) {",
    "    if (s >= 3) return 3;", "    return 2;", "  }", "  int cap = 40;", "}", ""])
LESSON = """---
ma: B0
tieu_de: Bài thử
thu_tu: 1
---
# Bài thử

## Câu thầy hỏi

Tổng hai số là gì? Xem [[src src/Demo.java:2-4 hl="return a + b;"]] và [[doc docs/guide.md#phan-mot]].
Trang PDF: [[pdf docs/spec.pdf p=2 q="beta quote"]]. Liên kết [tốt](../../../guide.md) và [khác](../../../other.md#chu).

![[img docs/diagrams/export/x.png "Sơ đồ thử"]]

## Đọc code

:::doccode src/Demo.java 1-10
@@ 2-4
Nó làm gì: cộng hai số.
Vì sao: để minh hoạ.
Ví dụ vào-ra: 2 và 3 ra 5.
@@ 5-8
Nó làm gì: chấm bậc.
Vì sao: điểm từ 3 trở lên được giữ.
Ví dụ vào-ra: s=3 ra 3; s=1 ra 2.
:::
"""
CONFIG = """ten: "Thử"
nhom: ""
ngay_bao_ve: ""
thu_tu: [B0]
thu_muc_bai: docs/bao-ve/cong-hoc/content
chan_bi_mat: []
thu_vien:
  md_bao_gom: ["docs/**/*.md"]
  md_loai_tru: ["docs/bao-ve/cong-hoc/**"]
  pdf_bao_gom: ["docs/**/*.pdf"]
  anh_bao_gom: ["docs/diagrams/export/*.png"]
  ten_nhom_anh: {}
  docx: []
"""
TPL = "<!doctype html><html><head><style>{{STYLE}}</style></head><body><script type=\"application/json\" id=\"d\">{{DATA}}</script><script>{{SCRIPT}}</script></body></html>"


def sh(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True)


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def commit(root, msg="c"):
    sh(root, "git", "add", "-A")
    sh(root, "git", "commit", "-q", "-m", msg)


def make_fixture(base):
    fx = Path(tempfile.mkdtemp(dir=base, prefix="fx-"))
    sh(fx, "git", "init", "-q")
    sh(fx, "git", "config", "user.email", "t@t")
    sh(fx, "git", "config", "user.name", "t")
    write(fx, "src/Demo.java", JAVA)
    write(fx, "docs/guide.md", "# Hướng dẫn\n\n## Phần một\n\nNội dung. [qua](other.md)\n")
    write(fx, "docs/other.md", "# Khác\n\nchữ\n")
    write(fx, "docs/bao-ve/cong-hoc/config.yml", CONFIG)
    write(fx, CONTENT, LESSON)
    doc = fitz.open()
    for text in ("alpha first page", "beta quote second page"):
        doc.new_page().insert_text((72, 72), text)
    (fx / "docs").mkdir(exist_ok=True)
    doc.save(str(fx / "docs/spec.pdf"))
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 20, 20), False)
    pix.clear_with(200)
    (fx / "docs/diagrams/export").mkdir(parents=True)
    pix.save(str(fx / "docs/diagrams/export/x.png"))
    tpl = fx.parent / (fx.name + "-tpl")
    tpl.mkdir()
    write(tpl, "index.html.tpl", TPL)
    write(tpl, "style.css", "body{margin:0}")
    write(tpl, "app.js", "var x=1;")
    commit(fx)
    return fx, tpl


def build(fx, tpl, *extra):
    res = subprocess.run([sys.executable, str(BUILD), "--root", str(fx), "--template-dir", str(tpl), *extra],
                         capture_output=True, text=True, encoding="utf-8", env={"PYTHONIOENCODING": "utf-8", "PATH": __import__("os").environ["PATH"]})
    return res.returncode, res.stdout + res.stderr


def tree_hash(d):
    h = hashlib.sha1()
    if not Path(d).exists():
        return "none"
    for f in sorted(Path(d).rglob("*")):
        if f.is_file():
            h.update(f.relative_to(d).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()


results = []


def check(name, cond, info=""):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  [{info[:300]}]" if not cond and info else ""))


def bad_case(base, name, mutate, expect):
    fx, tpl = make_fixture(base)
    dist = fx / "docs/bao-ve/cong-hoc/dist"
    rc0, out0 = build(fx, tpl)
    before = tree_hash(dist)
    mutate(fx)
    rc, out = build(fx, tpl)
    check(f"{name}: exit != 0", rc != 0 and rc0 == 0, out0 + out)
    check(f"{name}: nêu nguyên nhân '{expect}'", expect in out, out)
    check(f"{name}: dist cũ còn nguyên, không có dist.tmp",
          before != "none" and tree_hash(dist) == before and not (fx / "docs/bao-ve/cong-hoc/dist.tmp").exists())


def edit(fx, rel, old, new, do_commit=False):
    p = fx / rel
    t = p.read_text(encoding="utf-8")
    assert old in t, (rel, old)
    p.write_text(t.replace(old, new, 1), encoding="utf-8", newline="\n")
    if do_commit:
        commit(fx)


def main():
    base = Path(tempfile.mkdtemp(prefix="hoc-selftest-"))
    try:
        fx, tpl = make_fixture(base)
        dist = fx / "docs/bao-ve/cong-hoc/dist"
        rc, out = build(fx, tpl)
        check("dựng bản đúng: exit 0", rc == 0, out)
        idx = dist / "index.html"
        html = idx.read_text(encoding="utf-8") if idx.exists() else ""
        check("có dist/index.html và assets/", idx.exists() and (dist / "assets").is_dir())
        check("không có tài nguyên http(s)/CDN trong src/href/url()", not re.search(r'(?:src|href)=["\']?https?:|url\(\s*["\']?https?:', html))
        m = re.search(r'<script type="application/json" id="d">(.*?)</script>', html, re.S)
        data = json.loads(m.group(1)) if m else {}
        check("JSON đúng hợp đồng (khoá, 5 loại trích dẫn)",
              {"commit", "built_from", "lessons", "citations", "library", "search", "config"} <= set(data)
              and {"src", "doc", "pdf", "doccode"} <= {c["kind"] for c in data.get("citations", {}).values()}
              and set(data["library"]) == {"md", "pdf", "img", "docx"}, str(list(data)))
        srcs = [c for c in data.get("citations", {}).values() if c["kind"] == "src"]
        check("src lấy nguyên văn từ nguồn", srcs and srcs[0]["text"] == "  int total(int a, int b) {\n    return a + b;\n  }")
        pdfs = [c for c in data.get("citations", {}).values() if c["kind"] == "pdf"]
        check("pdf có ảnh trang dự phòng", pdfs and (dist / pdfs[0]["page_img"]).is_file() and pdfs[0]["href_asset"].endswith("#page=2"))
        check("chỉ mục tìm kiếm không dấu", any("tong hai so" in s["text_norm"] for s in data.get("search", [])))
        h1 = tree_hash(dist)
        rc2, _ = build(fx, tpl)
        check("cùng nguồn -> cùng đầu ra", rc2 == 0 and tree_hash(dist) == h1)
        shutil.rmtree(dist)
        rc3, out3 = build(fx, tpl, "--check")
        check("--check: exit 0 và không ghi gì", rc3 == 0 and not dist.exists() and not (fx / "docs/bao-ve/cong-hoc/dist.tmp").exists(), out3)
        rc4, out4 = build(fx, tpl, "--only", "B0")
        check("--only B0 chạy được", rc4 == 0, out4)
        rc5, out5 = build(fx, tpl, "--check", "--only", "B9")
        check("--only mã không có -> lỗi", rc5 != 0 and "không có bài mã này" in out5, out5)

        bad_case(base, "sửa 1 ký tự nguồn (đã commit)", lambda f: edit(f, "src/Demo.java", "a + b", "a - b", True), "hl không nằm trong đoạn")
        bad_case(base, "nguồn sửa chưa commit", lambda f: edit(f, "src/Demo.java", "int cap = 40", "int cap = 41"), "chưa commit")
        bad_case(base, "src sai dòng", lambda f: edit(f, CONTENT, "src/Demo.java:2-4", "src/Demo.java:6-8"), "hl không nằm trong đoạn")
        bad_case(base, "src dòng vượt file", lambda f: edit(f, CONTENT, "src/Demo.java:2-4", "src/Demo.java:20-22"), "dòng vượt file")
        bad_case(base, "src thiếu hl", lambda f: edit(f, CONTENT, ' hl="return a + b;"', ""), "hl bắt buộc")
        bad_case(base, "pdf q sai trang", lambda f: edit(f, CONTENT, "p=2", "p=1"), "q không nằm trong văn bản trang")
        bad_case(base, "chuỗi AKIA… trong bài", lambda f: edit(f, CONTENT, "Tổng hai số", "Khoá AKIAIOSFODNN7EXAMPLE là Tổng hai số"), "K2")
        bad_case(base, "chuỗi AKIA… nằm trong đoạn trích", lambda f: edit(f, "src/Demo.java", "  }\n  int grade", "  } // AKIAIOSFODNN7EXAMPLE\n  int grade", True), "đoạn trích chứa chuỗi giống bí mật")
        bad_case(base, "liên kết tương đối chết", lambda f: edit(f, CONTENT, "../../../other.md#chu", "../../../khong-co.md"), "liên kết chết")
        bad_case(base, "doccode cụm chồng nhau", lambda f: edit(f, CONTENT, "@@ 5-8", "@@ 4-8"), "chồng")
        bad_case(base, "doccode thiếu nhãn", lambda f: edit(f, CONTENT, "Vì sao: để minh hoạ.\n", ""), "thiếu hoặc rỗng nhãn")
        bad_case(base, "ảnh nạp từ http(s)", lambda f: edit(f, CONTENT, "Tổng hai số", "![x](https://example.com/a.png) Tổng hai số"), "http(s)")
        bad_case(base, "cú pháp đã bỏ (num)", lambda f: edit(f, CONTENT, "Tổng hai số", "[[num 5]] Tổng hai số"), "cú pháp không có")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} đạt" + (f"; HỎNG: {failed}" if failed else " — XANH"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
