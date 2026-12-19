# Playbook: assess a legacy data component

For: deciding whether and how to modernise one pipeline, mart or report set. Type: `assessment`.

1. discovery: inventory, rules and lineage into `changes/<ID>/discovery.md`.
2. planner: `plan.md` with `Type: assessment`: options (lift and shift, re-platform, rebuild in
   the target pattern, retire) with effort, risk, consumers affected and the rules each must keep.
3. risk-reviewer: verdict on data, reporting and operational risk.
4. documenter: `risk-review.md`, summary in `change-record.md`.
5. Person: approvals, then `python3 controls/verify.py evidence <ID>`.

Done when: evidence for the assessment is COMPLETE and the recommendation lists its open questions.
