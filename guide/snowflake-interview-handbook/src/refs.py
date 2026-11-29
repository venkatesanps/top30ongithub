"""Rebuild the Appendix B and C reference lists from the layout text (URLs wrap across lines in the PDF)."""
import json, re
lay = open("layout.txt").read()
def items(start, end):
    seg = lay[lay.index(start):lay.index(end) if end else len(lay)]
    out = []
    for line in seg.splitlines():
        if re.match(r"^\s*(Snowflake Interview Handbook •|SNOWFLAKE INTERVIEW HANDBOOK)", line) or not line.strip():
            continue
        m = re.match(r"^\uf0b7\s+(\S.*?) — (https?://\S+)\s*$", line)
        if m:
            out.append([m.group(1).strip(), m.group(2)]); continue
        if out and re.match(r"^ {4,}\S", line) and "—" not in line:
            out[-1][1] += line.strip()
    return out
B = items("Appendix B. Official source references\nTechnical", "Scope and quality note")
C = items("Appendix C. 2026 release-sensitive official references\n", "Appendix D. Version\n")
ch = json.load(open("handbook.json"))
for c in ch:
    if c["id"] in ("Appendix B", "Appendix C"):
        refs = B if c["id"] == "Appendix B" else C
        keep, done = [], False
        for b in c["blocks"]:
            if b["type"] == "li" or (b["type"] == "para" and " — http" in b["text"]):
                if not done: keep.append({"type": "refs", "items": refs}); done = True
                continue
            keep.append(b)
        c["blocks"] = keep
json.dump(ch, open("handbook.json", "w"), indent=1, ensure_ascii=False)
print(len(B), len(C)); print(B[3], C[:2], C[-1])
