"""Checks the top30-aieng plugin: every script against its examples, with known answers.

python3 tests/aieng_kit/test_aieng.py   (no dependencies, no network)
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
P = ROOT / "plugins/top30-aieng"
SK = P / "skills"


def run(script, *args):
    r = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def js(script, *args):
    code, out, err = run(script, *args, "--json")
    try:
        return code, json.loads(out)
    except json.JSONDecodeError:
        raise AssertionError(f"{script.name} {args}: not JSON\n{out}\n{err}")


def rules(findings, key="rule"):
    return {f[key] for f in findings}


def main():
    fails = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    tmp = Path(tempfile.mkdtemp())

    # ------------------------------------------------------------ llm-judge
    J = SK / "llm-judge/scripts/judge.py"
    ex = SK / "llm-judge/examples"
    code, d = js(J, "lint", ex / "bad-judge.md")
    check(code == 1, "judge lint: bad prompt should exit 1")
    check({"J01", "J02", "J03", "J04", "J05", "J09", "J10"} <= rules(d["findings"]),
          f"judge lint: missing rules {rules(d['findings'])}")
    code, d = js(J, "lint", ex / "good-judge.md")
    check(code == 0 and not d["findings"], f"judge lint: good prompt should be clean, got {d['findings']}")
    # kappa on a hand-checked table: po=0.8, pe=0.5 -> 0.6
    lab = tmp / "k.csv"
    rows = [("pass", "pass")] * 40 + [("fail", "fail")] * 40 + [("pass", "fail")] * 10 + [("fail", "pass")] * 10
    with open(lab, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["human", "judge"])
        w.writerows(rows)
    code, d = js(J, "calibrate", lab, "--human", "human", "--judge", "judge", "--positive", "pass", "--min-kappa", "0.7")
    check(abs(d["kappa"] - 0.6) < 1e-9, f"judge calibrate: kappa {d['kappa']} != 0.6")
    check(abs(d["prf"]["precision"] - 0.8) < 1e-9 and abs(d["prf"]["recall"] - 0.8) < 1e-9, "judge calibrate: p/r")
    check(code == 1, "judge calibrate: kappa below --min-kappa should exit 1")
    code, d = js(J, "calibrate", ex / "labels.csv", "--human", "human", "--judge", "judge", "--segment", "segment",
                 "--human2", "human2", "--positive", "pass")
    check(d["n"] == 60 and set(d["segments"]) == {"accounts", "refunds", "shipping"}, "judge calibrate: example")
    check(d["segments"]["accounts"]["kappa"] < d["segments"]["refunds"]["kappa"], "judge: accounts should be weakest")
    # perfect separation -> AUROC 1
    sc = tmp / "s.csv"
    with open(sc, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["human", "score"])
        w.writerows([("pass", 0.9), ("pass", 0.8), ("fail", 0.2), ("fail", 0.1)])
    code, d = js(J, "auroc", sc, "--human", "human", "--score", "score")
    check(abs(d["auroc"] - 1.0) < 1e-9, f"judge auroc: {d['auroc']}")
    cases = tmp / "cases.jsonl"
    run(J, "swap", ex / "pairs.jsonl", "--out", cases)
    cs = [json.loads(x) for x in cases.read_text().splitlines()]
    check(len(cs) == 6 and cs[1]["first"] == cs[0]["second"], "judge swap: both orders")
    res = tmp / "res.jsonl"
    res.write_text("\n".join(json.dumps(x) for x in [
        {"case_id": "p1#ab", "winner": "second"}, {"case_id": "p1#ba", "winner": "first"},
        {"case_id": "p2#ab", "winner": "first"}, {"case_id": "p2#ba", "winner": "first"},
        {"case_id": "p3#ab", "winner": "first"}, {"case_id": "p3#ba", "winner": "second"}]))
    code, d = js(J, "position", cases, res, "--min-consistency", "0.9")
    check(abs(d["consistency"] - 2 / 3) < 1e-9 and d["flipped_pairs"] == ["p2"] and code == 1, f"judge position: {d}")
    rp = tmp / "runs.csv"
    rp.write_text("id,judge\na,pass\na,pass\na,fail\nb,pass\nb,pass\n")
    code, d = js(J, "repeat", rp, "--id", "id", "--judge", "judge")
    check(d["all_runs_agree"] == 0.5 and "a" in d["unstable"], "judge repeat")

    # ------------------------------------------------------------ rag-eval
    R = SK / "rag-eval/scripts/rag_eval.py"
    ex = SK / "rag-eval/examples"
    code, d = js(R, "gold", ex / "gold.jsonl", ex / "chunks.jsonl")
    check(code == 0 and not d["unknown_chunk_ids"], "rag gold: example should pass")
    code, d = js(R, "retrieval", ex / "gold.jsonl", ex / "run.jsonl", "--k", "1,3", "--min-recall", "3=0.9")
    check(code == 1 and d["miss_at_max_k"] == ["q4"], f"rag retrieval: {d['miss_at_max_k']}")
    check(abs(d["at_k"]["1"]["recall"] - 0.3) < 1e-9 and abs(d["mrr"] - (1 + 0.5 + 1 + 0 + 1 / 3) / 5) < 1e-9,
          f"rag retrieval metrics {d['at_k']['1']} mrr {d['mrr']}")
    code, d = js(R, "chunks", ex / "chunks.jsonl", "--min-tokens", "5")
    check(d["exact_duplicate_groups"] == [["shipping#0", "shipping#1"]] and d["no_source"] == 1, f"rag chunks {d}")
    code, d = js(R, "answers", ex / "answers.jsonl", "--judge-out", tmp / "jc.jsonl")
    check(d["abstained"] == ["q5"] and d["numbers_not_in_context"][0][0] == "q4", "rag answers")
    check(len((tmp / "jc.jsonl").read_text().splitlines()) == 15, "rag answers: 3 judge cases per answer")
    code, d = js(R, "diagnose", ex / "gold.jsonl", ex / "run.jsonl", ex / "verdicts.jsonl", "--k", "3")
    cells = d["cells"]
    check(any(v == ["q4"] for k, v in cells.items() if k.startswith("RETRIEVAL")) and
          any(v == ["q5"] for k, v in cells.items() if k.startswith("GENERATION")), f"rag diagnose {cells}")

    # ------------------------------------------------------------ context-audit
    C = SK / "context-audit/scripts/ctx_audit.py"
    ex = SK / "context-audit/examples"
    code, d = js(C, "audit", ex / "requests.jsonl", "--stale-after", "2")
    got = rules(d["findings"])
    check(code == 1 and {"C01", "C02", "C03", "C05", "C07", "C08", "C10b", "C10c", "C12"} <= got,
          f"context audit: rules {got}")
    check(d["summary"]["measured_cache_hit"] == 0.0, "context audit: measured cache hit")
    code, d = js(C, "audit", ex / "requests-clean.jsonl")
    check(code == 0 and not d["findings"], f"context audit: clean log has findings {d['findings']}")
    code, d = js(C, "budget", ex / "requests.jsonl")
    check(max(d["tokens"], key=d["tokens"].get) == "tool results", "context budget: tool results dominate")
    # append-only log reuses its whole prefix
    base = {"system": "s", "tools": [], "messages": [{"role": "user", "content": "x" * 400}]}
    nxt = dict(base, messages=base["messages"] + [{"role": "assistant", "content": "y" * 40}])
    lg = tmp / "a.jsonl"
    lg.write_text(json.dumps(base) + "\n" + json.dumps(nxt) + "\n")
    code, d = js(C, "audit", lg)
    check(d["summary"]["est_prefix_reuse"] > 0.8 and not d["findings"], f"context audit append-only {d}")

    # ------------------------------------------------------------ agent-memory-audit
    M = SK / "agent-memory-audit/scripts/memlint.py"
    ex = SK / "agent-memory-audit/examples"
    code, d = js(M, "lint", ex / "memories.jsonl", "--now", "2026-12-16")
    got = rules(d["findings"])
    check(code == 1 and {"M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M11"} <= got,
          f"memory lint: rules {got}")
    check(sum(1 for f in d["findings"] if f["rule"] == "M07") == 2, "memory lint: email and Luhn card")
    code, d = js(M, "lint", ex / "memories-clean.jsonl", "--now", "2026-12-16")
    check(code == 0 and not d["findings"], f"memory lint clean: {d['findings']}")
    code, d = js(M, "rank", ex / "memories.jsonl", "--query", "where does the user live", "--user", "u1",
                 "--now", "2026-12-16")
    check({r["id"] for r in d["blended"]} == {"m1", "m2"}, f"memory rank: {d['blended']}")
    code, d = js(M, "consolidate", ex / "memories-clean.jsonl", ex / "incoming.jsonl")
    ops = {o["incoming"]: o["op"] for o in d["ops"]}
    check(ops == {"n1": "UPDATE", "n2": "CORROBORATE", "n3": "CREATE", "n4": "REVIEW", "n5": "REJECT"},
          f"memory consolidate: {ops}")

    # ------------------------------------------------------------ finetune-planner
    F = SK / "finetune-planner/scripts/ft_plan.py"
    code, d = js(F, "memory", "--params", "13B", "--mode", "inference")
    check(d["total_gb"] == 31.2, f"ft memory inference 13B: {d['total_gb']}")  # Huyen's worked example
    code, d = js(F, "memory", "--params", "13B", "--mode", "full", "--no-mixed-precision", "--optimizer", "adam",
                 "--act", "0")
    check(abs(d["parts_gb"]["gradients"] + d["parts_gb"]["optimizer states"] - 78) < 0.01, "ft memory: 78 GB grads+Adam")
    code, d = js(F, "memory", "--params", "8B", "--mode", "lora", "--hidden", "4096", "--layers", "32", "--rank", "16")
    check(d["fits_single_gpu"] and d["fits_single_gpu"][0].startswith("24 GB"), f"ft lora 8B fits: {d}")
    code, d = js(F, "memory", "--params", "70B", "--mode", "qlora", "--hidden", "8192", "--layers", "80")
    check(d["fits_single_gpu"] and d["fits_single_gpu"][0].startswith("80 GB"), f"ft qlora 70B fits: {d}")
    code, d = js(F, "decide", "--need", "facts,format", "--labeled", "800", "--changes-often")
    check([s["step"] for s in d["plan"]] == ["prompt", "rag", "finetune-lora"], f"ft decide: {d['plan']}")
    code, d = js(F, "decide", "--need", "style", "--labeled", "50", "--baseline-tried", "prompt")
    check("preference" not in [s["step"] for s in d["plan"]], "ft decide: no preference tuning without SFT data")
    ex = SK / "finetune-planner/examples"
    code, d = js(F, "data", ex / "train.jsonl", "--eval", ex / "eval.jsonl", "--label-field", "label")
    check(code == 1 and d["train_eval_overlap"] == 1 and len(d["errors"]) == 2, f"ft data: {d['errors']}")

    # ------------------------------------------------------------ ml-data-check
    Lk = SK / "ml-data-check/scripts/leak.py"
    ex = SK / "ml-data-check/examples"
    code, d = js(Lk, "split", ex / "train.csv", ex / "test.csv", "--target", "is_fraud", "--id", "txn_id",
                 "--time", "txn_date", "--group", "merchant_id")
    got = rules(d["findings"])
    check(code == 1 and {"L01", "L02", "L03", "L04", "L05", "L06", "L07"} <= got, f"leak split: {got}")
    leaky = {f["message"].split("'")[1] for f in d["findings"] if f["rule"] == "L05"}
    check(leaky == {"chargeback_flag", "dispute_reason"}, f"leak split: L05 columns {leaky}")
    check(not any("amount" in f["message"] for f in d["findings"] if f["rule"] == "L05"), "leak: amount is not a leak")
    code, d = js(Lk, "drift", ex / "reference.csv", ex / "current.csv", "--cols", "amount,mcc,country,card_present")
    check(code == 1 and set(d["failed"]) == {"amount", "mcc"}, f"leak drift: {d['failed']}")
    same = js(Lk, "drift", ex / "reference.csv", ex / "reference.csv")[1]
    check(not same["failed"] and all((c["psi"] or 0) < 1e-6 for c in same["columns"]), "leak drift: self PSI 0")

    # ------------------------------------------------------------ mcp-server-lint
    S = SK / "mcp-server-lint/scripts/mcp_lint.py"
    ex = SK / "mcp-server-lint/examples"
    code, d = js(S, ex / "bad")
    got = rules(d["findings"])
    check(code == 1 and {"S02", "S03", "S05", "S06", "S07", "S09", "S10", "S11", "S12", "S13"} <= got,
          f"mcp lint bad: {got}")
    check(any(f["file"].endswith(".ts") and f["rule"] == "S07" for f in d["findings"]), "mcp lint: TS console.log")
    code, d = js(S, ex / "good")
    check(code == 0 and not d["findings"] and d["capabilities"] == {"tool": 2, "resource": 1, "prompt": 0},
          f"mcp lint good: {d}")

    # ------------------------------------------------------------ plugin wiring
    pj = json.loads((P / ".claude-plugin/plugin.json").read_text())
    mk = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    entry = next((p for p in mk["plugins"] if p["name"] == "top30-aieng"), None)
    check(entry and entry["version"] == pj["version"], "marketplace entry missing or version differs")
    for sk in SK.iterdir():
        text = (sk / "SKILL.md").read_text()
        check(f"name: {sk.name}" in text, f"{sk.name}: frontmatter name")
        for ref in __import__("re").findall(r"\]\((references/[^)]+)\)", text):
            check((sk / ref).exists(), f"{sk.name}: broken link {ref}")
    for ag in (P / "agents").glob("*.md"):
        head = ag.read_text().split("---")[1]
        check("tools: Read, Glob, Grep, Bash" in head, f"{ag.name}: should be read-only tools")
        for ref in __import__("re").findall(r"skills/([\w-]+)/scripts/(\w+\.py)", ag.read_text()):
            check((SK / ref[0] / "scripts" / ref[1]).exists(), f"{ag.name}: missing {ref}")

    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("ok: top30-aieng scripts, examples and wiring")


if __name__ == "__main__":
    main()
