# Playbook: product

Repeat job: one small product change (a page, a feature, a fix) from a request.

- **Input:** the request and who it's for.
- **Steps:** planner -> researcher (only if facts are missing) -> builder (code + test) -> reviewer.
- **Done when:** checks.sh passes, the new test fails without the change, the reviewer passes it.
- **Needs approval:** deploying, merging to main, anything that charges money.
