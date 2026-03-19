import os
import difflib
import chardet
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB max

BINARY_EXTENSIONS = {
    ".exe", ".dll", ".so", ".dylib", ".bin", ".dat", ".zip", ".tar",
    ".gz", ".bz2", ".7z", ".rar", ".png", ".jpg", ".jpeg", ".gif",
    ".bmp", ".ico", ".mp3", ".mp4", ".avi", ".mov", ".pdf", ".doc",
    ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".class", ".pyc",
}

EXTENSION_TO_LANGUAGE = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".jsx": "jsx", ".tsx": "tsx", ".html": "html", ".htm": "html",
    ".css": "css", ".scss": "scss", ".less": "less",
    ".json": "json", ".xml": "xml", ".yaml": "yaml", ".yml": "yaml",
    ".md": "markdown", ".sql": "sql", ".sh": "bash", ".bash": "bash",
    ".ps1": "powershell", ".bat": "batch", ".cmd": "batch",
    ".java": "java", ".c": "c", ".cpp": "cpp", ".h": "c", ".hpp": "cpp",
    ".cs": "csharp", ".go": "go", ".rs": "rust", ".rb": "ruby",
    ".php": "php", ".swift": "swift", ".kt": "kotlin",
    ".r": "r", ".R": "r", ".txt": "plaintext", ".log": "plaintext",
    ".ini": "ini", ".toml": "toml", ".cfg": "ini", ".conf": "ini",
    ".dockerfile": "dockerfile", ".tf": "hcl", ".vue": "vue",
    ".svelte": "svelte", ".lua": "lua", ".perl": "perl", ".pl": "perl",
}


def detect_encoding(raw_bytes):
    result = chardet.detect(raw_bytes)
    return result.get("encoding") or "utf-8"


def read_upload_safe(file_storage):
    """Read an uploaded file in-memory, auto-detecting encoding."""
    filename = file_storage.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext in BINARY_EXTENSIONS:
        return None, "binary"

    raw = file_storage.read()
    if b"\x00" in raw[:8192]:
        return None, "binary"

    encoding = detect_encoding(raw)
    try:
        text = raw.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        text = raw.decode("utf-8", errors="replace")

    return text, "text"


def compute_char_diff(old_line, new_line):
    """Return character-level diff segments for a changed line pair."""
    sm = difflib.SequenceMatcher(None, old_line, new_line)
    left_segments = []
    right_segments = []

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            left_segments.append({"type": "equal", "text": old_line[i1:i2]})
            right_segments.append({"type": "equal", "text": new_line[j1:j2]})
        elif tag == "delete":
            left_segments.append({"type": "delete", "text": old_line[i1:i2]})
        elif tag == "insert":
            right_segments.append({"type": "insert", "text": new_line[j1:j2]})
        elif tag == "replace":
            left_segments.append({"type": "delete", "text": old_line[i1:i2]})
            right_segments.append({"type": "insert", "text": new_line[j1:j2]})

    return left_segments, right_segments


def build_diff(left_text, right_text):
    """Build a structured side-by-side diff."""
    left_lines = left_text.splitlines(keepends=False)
    right_lines = right_text.splitlines(keepends=False)

    sm = difflib.SequenceMatcher(None, left_lines, right_lines)
    opcodes = sm.get_opcodes()

    rows = []
    diff_regions = []
    region_idx = 0

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            for k in range(i2 - i1):
                rows.append({
                    "type": "equal",
                    "left_num": i1 + k + 1,
                    "right_num": j1 + k + 1,
                    "left_text": left_lines[i1 + k],
                    "right_text": right_lines[j1 + k],
                })
        elif tag == "delete":
            region_start = len(rows)
            for k in range(i2 - i1):
                rows.append({
                    "type": "delete",
                    "left_num": i1 + k + 1,
                    "right_num": None,
                    "left_text": left_lines[i1 + k],
                    "right_text": None,
                    "region": region_idx,
                })
            diff_regions.append({"start": region_start, "end": len(rows) - 1})
            region_idx += 1
        elif tag == "insert":
            region_start = len(rows)
            for k in range(j2 - j1):
                rows.append({
                    "type": "insert",
                    "left_num": None,
                    "right_num": j1 + k + 1,
                    "left_text": None,
                    "right_text": right_lines[j1 + k],
                    "region": region_idx,
                })
            diff_regions.append({"start": region_start, "end": len(rows) - 1})
            region_idx += 1
        elif tag == "replace":
            region_start = len(rows)
            max_len = max(i2 - i1, j2 - j1)
            for k in range(max_len):
                left_k = i1 + k if k < (i2 - i1) else None
                right_k = j1 + k if k < (j2 - j1) else None
                left_line = left_lines[left_k] if left_k is not None else None
                right_line = right_lines[right_k] if right_k is not None else None

                row = {
                    "type": "modify",
                    "left_num": (left_k + 1) if left_k is not None else None,
                    "right_num": (right_k + 1) if right_k is not None else None,
                    "left_text": left_line,
                    "right_text": right_line,
                    "region": region_idx,
                }

                if left_line is not None and right_line is not None:
                    left_segs, right_segs = compute_char_diff(left_line, right_line)
                    row["left_segments"] = left_segs
                    row["right_segments"] = right_segs

                rows.append(row)
            diff_regions.append({"start": region_start, "end": len(rows) - 1})
            region_idx += 1

    total_left = len(left_lines)
    total_right = len(right_lines)
    added = sum(1 for r in rows if r["type"] == "insert")
    deleted = sum(1 for r in rows if r["type"] == "delete")
    modified = sum(1 for r in rows if r["type"] == "modify")
    unchanged = sum(1 for r in rows if r["type"] == "equal")

    stats = {
        "total_left": total_left,
        "total_right": total_right,
        "added": added,
        "deleted": deleted,
        "modified": modified,
        "unchanged": unchanged,
        "regions": len(diff_regions),
        "identical": len(diff_regions) == 0,
    }

    return {"rows": rows, "regions": diff_regions, "stats": stats}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/compare", methods=["POST"])
def compare():
    try:
        left_file = request.files.get("left_file")
        right_file = request.files.get("right_file")
        left_text_input = request.form.get("left_text", "")
        right_text_input = request.form.get("right_text", "")

        left_name = "Left"
        right_name = "Right"
        left_lang = "plaintext"
        right_lang = "plaintext"

        if left_file and left_file.filename:
            left_name = secure_filename(left_file.filename)
            ext = os.path.splitext(left_name)[1].lower()
            left_lang = EXTENSION_TO_LANGUAGE.get(ext, "plaintext")
            left_text, ftype = read_upload_safe(left_file)
            if ftype == "binary":
                return jsonify({"error": "Left file appears to be binary."}), 400
        else:
            left_text = left_text_input

        if right_file and right_file.filename:
            right_name = secure_filename(right_file.filename)
            ext = os.path.splitext(right_name)[1].lower()
            right_lang = EXTENSION_TO_LANGUAGE.get(ext, "plaintext")
            right_text, ftype = read_upload_safe(right_file)
            if ftype == "binary":
                return jsonify({"error": "Right file appears to be binary."}), 400
        else:
            right_text = right_text_input

        diff = build_diff(left_text, right_text)
        diff["left_name"] = left_name
        diff["right_name"] = right_name
        diff["left_lang"] = left_lang
        diff["right_lang"] = right_lang
        return jsonify(diff)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug, host="0.0.0.0", port=port)
