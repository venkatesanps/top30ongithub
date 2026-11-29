"""Build index.html: inline the minGPT gpt-nano sorting weights and a reference sample for the self-test."""
import base64, json, numpy as np
w = json.load(open("gpt-nano-sort-model.json"))
ref = json.load(open("gpt-nano-sort-t0-partials.json")) if __import__("os").path.exists("gpt-nano-sort-t0-partials.json") else None
dec = lambda t: np.frombuffer(base64.b64decode(t["data"]), dtype=np.float32).reshape(t["shape"])
r = {"idx": [int(v) for v in dec(ref["idx"])[0]], "logits": dec(ref["lm_head"])[0].astype(float).round(6).tolist()}
html = open("template.html").read()
html = html.replace("__WEIGHTS__", json.dumps(w, separators=(",", ":")).replace("</", "<\\/")).replace("__REF__", json.dumps(r, separators=(",", ":")))
open("index.html", "w").write(html)
print(len(html), "bytes")
