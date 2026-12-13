"""check-sync: so version, hash system prompt và hash nội dung các file Java nguồn với SOURCE_PIN.md.

Giới hạn (nêu rõ khi lệch/khớp):
- Hash file chỉ báo "file đã đổi", không phân biệt sửa logic hay sửa comment.
- Không phát hiện sửa logic mà nội dung file không đổi (không tồn tại), và Python port KHÔNG tự đổi
  theo Java: khi lệch phải đối chiếu tay rồi chạy write_pin để chốt bản mới.
"""
import hashlib
import re
from pathlib import Path

from evalkit.port import prompt as port_prompt
from evalkit.port import versions

EXIT_OK = 0
EXIT_ERROR = 2
EXIT_DRIFT = 3

JAVA_BASE = Path("backend/src/main/java/com/example/interviewpractice")
SOURCE_FILES = (
    "service/ai/PromptBuilder.java",
    "service/ai/GeminiLlmClient.java",
    "service/ai/GroqChat.java",
    "service/scoring/CorrectnessCalculator.java",
    "service/scoring/ScoreCalculator.java",
    "service/scoring/RubricConfig.java",
    "service/scoring/QuoteValidator.java",
    "service/ai/LlmScorer.java",
    "service/scoring/ReferencePoints.java",
    "service/ai/LlmResultValidator.java",
    "service/ai/GeminiKnowledgeErrorDetector.java",
)
PROMPT_BUILDER = "service/ai/PromptBuilder.java"
DEFAULT_PIN = Path(__file__).resolve().parent.parent / "SOURCE_PIN.md"
DEFAULT_REPO = Path(__file__).resolve().parent.parent.parent.parent

_PIN_LINE = re.compile(r"^- `([^`]+)`: (\S+)\s*$")
LIMITS = ("Giới hạn: hash chỉ phát hiện file đổi, không phát hiện sửa logic khi nội dung file không đổi; "
          "Python port không tự đổi theo Java, lệch thì đối chiếu tay rồi chốt bản mới bằng write_pin.")


class SyncError(Exception):
    """Lỗi vận hành (thiếu file, pin hỏng), khác với lệch nguồn."""


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_hash(path):
    data = Path(path).read_bytes().decode("utf-8")
    return sha256_text(data.replace("\r\n", "\n").replace("\r", "\n"))


def extract_java_system_prompt(java_text, rubric_version=None):
    """Mô phỏng text block Java của SYSTEM_PROMPT (bỏ thụt chung, cắt khoảng trắng cuối dòng,
    escape) rồi .formatted(RUBRIC_VERSION). Trả None nếu không tìm thấy khai báo."""
    java_text = java_text.replace("\r\n", "\n").replace("\r", "\n")
    m = re.search(r'SYSTEM_PROMPT\s*=\s*"""[ \t]*\n', java_text)
    if not m:
        return None
    end = java_text.find('"""', m.end())
    if end < 0:
        return None
    lines = java_text[m.end():end].split("\n")
    # dòng cuối là phần trước """ đóng: nếu chỉ khoảng trắng thì tham gia tính thụt lề
    significant = [ln for ln in lines[:-1] if ln.strip()]
    significant.append(lines[-1])
    indent = min(len(ln) - len(ln.lstrip(" \t")) for ln in significant)
    stripped = [ln[indent:].rstrip(" \t") if ln.strip() else "" for ln in lines]
    raw = "\n".join(stripped)
    out = []
    i = 0
    simple = {"n": "\n", "t": "\t", "s": " ", '"': '"', "'": "'", "\\": "\\", "r": "\r", "b": "\b", "f": "\f"}
    while i < len(raw):
        c = raw[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        nxt = raw[i + 1] if i + 1 < len(raw) else ""
        if nxt == "\n":
            i += 2
        elif nxt in simple:
            out.append(simple[nxt])
            i += 2
        else:
            raise SyncError("escape Java không hỗ trợ trong text block: \\" + nxt)
    text = "".join(out)
    return text.replace("%s", rubric_version or versions.RUBRIC_VERSION)


def compute_state(repo_root, files=SOURCE_FILES):
    """Trả về dict trạng thái hiện tại. Thiếu file Java -> SyncError."""
    base = Path(repo_root) / JAVA_BASE
    missing = [f for f in files if not (base / f).is_file()]
    if missing:
        raise SyncError("thiếu file Java nguồn: " + ", ".join(missing))
    return {
        "PROMPT_VERSION": versions.PROMPT_VERSION,
        "RUBRIC_VERSION": versions.RUBRIC_VERSION,
        "SYSTEM_PROMPT_SHA256": sha256_text(port_prompt.SYSTEM_PROMPT),
        "files": {f: file_hash(base / f) for f in files},
    }


def render_pin(state):
    lines = [
        "# SOURCE_PIN",
        "",
        "Bản Java nguồn đã port sang evalkit (R-I8). Chốt bằng `write_pin` khi người dùng duyệt bản mới;",
        "`check-sync` chỉ đọc, không bao giờ ghi đè file này. " + LIMITS,
        "",
        f"- PROMPT_VERSION: {state['PROMPT_VERSION']}",
        f"- RUBRIC_VERSION: {state['RUBRIC_VERSION']}",
        f"- SYSTEM_PROMPT_SHA256: {state['SYSTEM_PROMPT_SHA256']}",
        "",
        "## Java files (SHA-256 nội dung, CRLF chuẩn hóa thành LF)",
        "",
    ]
    lines += [f"- `{f}`: {h}" for f, h in state["files"].items()]
    return "\n".join(lines) + "\n"


def write_pin(repo_root, pin_path=DEFAULT_PIN, files=SOURCE_FILES):
    """Tạo/cập nhật SOURCE_PIN.md từ working tree hiện tại. Chỉ gọi khi người dùng chủ động chốt bản mới."""
    state = compute_state(repo_root, files)
    Path(pin_path).write_text(render_pin(state), encoding="utf-8", newline="\n")
    return state


def read_pin(pin_path):
    p = Path(pin_path)
    if not p.is_file():
        raise SyncError(f"không có {p}; chạy write_pin để chốt bản nguồn trước")
    state = {"files": {}}
    for line in p.read_text(encoding="utf-8").splitlines():
        m = _PIN_LINE.match(line)
        if m:
            state["files"][m.group(1)] = m.group(2)
            continue
        for key in ("PROMPT_VERSION", "RUBRIC_VERSION", "SYSTEM_PROMPT_SHA256"):
            if line.startswith(f"- {key}: "):
                state[key] = line.split(": ", 1)[1].strip()
    for key in ("PROMPT_VERSION", "RUBRIC_VERSION", "SYSTEM_PROMPT_SHA256"):
        if key not in state:
            raise SyncError(f"{p} thiếu mục {key}")
    return state


def diff_states(pinned, current, java_prompt_matches=None):
    """Danh sách mô tả ngắn các điểm lệch (không in nội dung dài)."""
    out = []
    for key in ("PROMPT_VERSION", "RUBRIC_VERSION", "SYSTEM_PROMPT_SHA256"):
        if pinned[key] != current[key]:
            out.append(f"{key} lệch (pin={pinned[key][:16]}, hiện tại={current[key][:16]})")
    for f in sorted(set(pinned["files"]) | set(current["files"])):
        if pinned["files"].get(f) != current["files"].get(f):
            out.append(f"file Java lệch: {f}")
    if java_prompt_matches is False:
        out.append("SYSTEM_PROMPT trích từ PromptBuilder.java khác bản Python (prompt.py)")
    return out


def _safe_print(msg):
    """In được cả khi console không phải UTF-8 (ký tự lạ thành ?)."""
    enc = getattr(__import__("sys").stdout, "encoding", None) or "utf-8"
    print(msg.encode(enc, errors="replace").decode(enc, errors="replace"))


def run_check(repo_root=DEFAULT_REPO, pin_path=DEFAULT_PIN, files=SOURCE_FILES, out=_safe_print):
    """Trả mã thoát: 0 khớp, 3 lệch, 2 lỗi vận hành. Không ghi file."""
    try:
        pinned = read_pin(pin_path)
        current = compute_state(repo_root, files)
        java_ok = None
        if PROMPT_BUILDER in files:
            java_text = (Path(repo_root) / JAVA_BASE / PROMPT_BUILDER).read_bytes().decode("utf-8")
            extracted = extract_java_system_prompt(java_text)
            if extracted is not None:
                java_ok = extracted == port_prompt.SYSTEM_PROMPT
    except SyncError as exc:
        out(f"check-sync LỖI: {exc}")
        return EXIT_ERROR
    drift = diff_states(pinned, current, java_ok)
    if drift:
        out("check-sync: LỆCH nguồn Java/pin:")
        for d in drift:
            out("  - " + d)
        out(LIMITS)
        return EXIT_DRIFT
    out("check-sync: khớp SOURCE_PIN.md. " + LIMITS)
    return EXIT_OK
