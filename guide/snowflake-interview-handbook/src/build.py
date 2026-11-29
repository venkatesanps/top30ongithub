"""Build index.html from template.html + handbook.json."""
import json, sys
pdf = sys.argv[1] if len(sys.argv) > 1 else "snowflake-interview-handbook-v6.pdf"
data = json.dumps(json.load(open("handbook.json")), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
html = open("template.html").read().replace("__DATA__", data).replace("__PDF__", pdf)
open("index.html", "w").write(html)
print(len(html), "bytes")
