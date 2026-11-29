"""Extract the Snowflake Interview Handbook PDF into structured JSON (chapters -> blocks)."""
import json, re, sys
import pymupdf

SRC = sys.argv[1] if len(sys.argv) > 1 else "handbook.pdf"
doc = pymupdf.open(SRC)
TAGS = ("CORE", "HANDS-ON", "SCENARIO", "ARCHITECT", "LEADERSHIP")
HEADER = re.compile(r"^(SNOWFLAKE INTERVIEW HANDBOOK|Snowflake Interview Handbook\s+•\s+\d+)")


def kind(span):
    f, s, c = span["font"], round(span["size"], 1), span["color"]
    if "Mono" in f:
        return "code"
    if f.startswith("Carlito-Bold") and s >= 17:
        return "h1"
    if f.startswith("Carlito-Bold") and s >= 11:
        return "h2"
    if f.startswith("Carlito-Bold"):
        return "h3"
    if f == "Inter-Bold" and c == 0x176B87:
        return "tag"
    if f == "Inter-Bold" and c == 0x4F81BD:
        return "header"
    if f == "OpenSymbol":
        return "bullet"
    if f == "Inter-Bold":
        return "bold"
    return "text"


lines = []  # (page, kind_of_first_meaningful_span, text, spans)
tables = []  # (page, y0, rows)
for pno, page in enumerate(doc):
    if pno < 2:
        continue  # cover and contents
    tbs = page.find_tables().tables
    boxes = []
    for t in tbs:
        rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in t.extract()]
        tables.append((pno, t.bbox[1], rows))
        boxes.append(t.bbox)
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            x0, y0, x1, y1 = l["bbox"]
            if any(bx[0] - 2 <= x0 and y0 >= bx[1] - 2 and y1 <= bx[3] + 2 for bx in boxes):
                continue
            spans = [s for s in l["spans"] if s["text"].strip() or "Mono" in s["font"]]
            if not spans:
                continue
            text = "".join(s["text"] for s in spans)
            if HEADER.match(text.strip()):
                continue
            k = [kind(s) for s in spans]
            lines.append({"p": pno, "y": y0, "x": x0, "k": k, "t": text, "spans": spans})

# merge tables into the line stream by (page, y)
stream = [("line", l["p"], l["y"], l) for l in lines] + [("table", p, y, rows) for p, y, rows in tables]
stream.sort(key=lambda e: (e[1], e[2]))

chapters, cur, blk = [], None, None


def flush():
    global blk
    if blk and cur is not None:
        if blk["type"] in ("para", "answer", "li", "follow"):
            blk["text"] = re.sub(r"\s+", " ", blk["text"]).strip()
        cur["blocks"].append(blk)
    blk = None


def join(a, b):
    if not a:
        return b
    return a + ("" if a.endswith("-") and not a.endswith(" -") else " ") + b


CH = re.compile(r"^(\d{1,2})\.\s+(.+)$|^(Appendix [A-D])\.\s+(.+)$")
prev_code_y = None
for typ, p, y, obj in stream:
    if typ == "table":
        flush()
        if cur is not None:
            cur["blocks"].append({"type": "table", "rows": obj})
        continue
    l = obj
    k0 = l["k"][0]
    t = l["t"]
    if k0 == "h1":
        m = CH.match(t.strip())
        if m:
            flush()
            if blk is None and cur and cur.get("_pending_title"):
                pass
            num = m.group(1) or m.group(3)
            title = m.group(2) or m.group(4)
            cur = {"id": num, "title": title.strip(), "blocks": []}
            chapters.append(cur)
            continue
        if cur is not None and chapters and not cur["blocks"]:
            cur["title"] = (cur["title"] + " " + t.strip()).strip()  # wrapped chapter title
            continue
        flush(); cur and cur["blocks"].append({"type": "h2", "text": t.strip()}); continue
    if cur is None:
        continue
    if k0 == "h2":
        flush(); cur["blocks"].append({"type": "h2", "text": t.strip()}); continue
    if k0 == "h3":
        flush(); cur["blocks"].append({"type": "h3", "text": t.strip()}); continue
    if k0 == "code":
        if not blk or blk["type"] != "code":
            flush(); blk = {"type": "code", "lines": []}
        blk["lines"].append(t.rstrip())
        continue
    if k0 == "tag":
        flush()
        tag = l["spans"][0]["text"].strip().strip("[]")
        q = "".join(s["text"] for s in l["spans"][1:]).strip()
        blk = {"type": "q", "tag": tag, "q": q, "_qopen": True}
        continue
    if blk and blk["type"] == "q" and blk.get("_qopen") and k0 == "bold":
        blk["q"] = join(blk["q"], t.strip()); continue
    if blk and blk["type"] == "q":
        blk.pop("_qopen", None)
        flush()
        blk = {"type": "answer", "text": t.strip()}
        continue
    if t.strip().startswith("Follow-up:"):
        flush(); blk = {"type": "follow", "text": t.strip()[len("Follow-up:"):].strip()}; continue
    if k0 == "bullet":
        flush(); blk = {"type": "li", "text": "".join(s["text"] for s in l["spans"][1:]).strip()}; continue
    m = re.match(r"^(\d{1,2})\.\s+\S", t.strip())
    midsentence = blk is not None and blk["type"] in ("para", "answer", "li", "follow") and not re.search(r"[.:;!?)\]]$", blk["text"].strip())
    if m and k0 in ("text", "bold") and not midsentence and l["x"] < 80:
        flush(); blk = {"type": "li", "num": int(m.group(1)), "text": t.strip()[len(m.group(0)) - 1:].strip()}; continue
    if k0 == "bold" and all(x == "bold" for x in l["k"]) and (not blk or blk["type"] not in ("para", "answer", "li", "follow")):
        flush(); blk = {"type": "para", "text": t.strip(), "bold": True}; continue
    if blk and blk["type"] in ("para", "answer", "li", "follow"):
        # same paragraph if the gap is small (wrapped line)
        if y - blk.get("_y", y) < 16 and p == blk.get("_p", p):
            blk["text"] = join(blk["text"], t.strip()); blk["_y"] = y; continue
        if p != blk.get("_p", p) and not t[:1].isupper():
            blk["text"] = join(blk["text"], t.strip()); blk["_y"] = y; blk["_p"] = p; continue
    flush()
    blk = {"type": "para", "text": t.strip(), "_y": y, "_p": p}
    continue
flush()

# questions: attach answer parts (text, code, list) in order, then follow-up
for ch in chapters:
    out = []
    for b in ch["blocks"]:
        for k in ("_y", "_p", "_qopen"):
            b.pop(k, None)
        q = out[-1] if out and out[-1]["type"] == "q" and "f" not in out[-1] else None
        if q is not None and b["type"] in ("answer", "para", "code", "li") and not b.get("bold"):
            part = {"code": "\n".join(b["lines"])} if b["type"] == "code" else ({"li": b["text"]} if b["type"] == "li" else {"p": b["text"]})
            q.setdefault("parts", []).append(part); continue
        if b["type"] == "follow" and out and out[-1]["type"] == "q":
            out[-1]["f"] = b["text"]; continue
        out.append(b)
    ch["blocks"] = out

json.dump(chapters, open("handbook.json", "w"), indent=1, ensure_ascii=False)
qs = [b for c in chapters for b in c["blocks"] if b["type"] == "q"]
print(len(chapters), "chapters", len(qs), "questions", sum(1 for q in qs if "parts" not in q), "without answer",
      sum(1 for q in qs if "f" not in q), "without follow-up")
for c in chapters:
    n = sum(1 for b in c["blocks"] if b["type"] == "q")
    print(c["id"], c["title"][:60], n, {t: sum(1 for b in c["blocks"] if b["type"] == t) for t in ("para", "li", "code", "table", "h2", "h3")})

# one table splits across a page break (22.2 caches): stitch it back together
for ch in chapters:
    bl = ch["blocks"]
    for i in range(len(bl) - 2):
        if bl[i]["type"] == "table" and bl[i + 1]["type"] == "para" and bl[i + 2]["type"] == "table" and bl[i + 2]["rows"][0][0] == "":
            cont = bl[i + 2]["rows"]
            if bl[i + 1]["text"].startswith("Warehouse data cache"):
                bl[i]["rows"].append(["Warehouse data cache", "Table data blocks read by a running " + cont[0][1],
                                      "Suspending warehouse drops local cache; " + cont[0][2]])
                bl[i]["rows"].extend(cont[1:])
                del bl[i + 1:i + 3]
                break
json.dump(chapters, open("handbook.json", "w"), indent=1, ensure_ascii=False)
