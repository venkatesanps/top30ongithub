# Playbook: content

Repeat job: one researched piece (post, article, script) on a topic.

- **Input:** topic, audience, format (from the run.sh argument and memory/MEMORY.md).
- **Steps:** planner -> researcher (research/<slug>.md) -> builder (drafts/<slug>.md) -> reviewer
  -> builder fixes -> reviewer passes.
- **Done when:** `bash playbooks/checks.sh` passes and the reviewer's verdict is pass.
- **Needs approval:** publishing or scheduling the piece. Stop at the draft.
