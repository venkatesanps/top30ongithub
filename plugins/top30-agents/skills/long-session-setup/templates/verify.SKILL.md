---
name: verify
description: How to check a change by really running this project, from a fresh clone, headless, with test data only. Use before committing or reporting a change as done.
---

# Verify a change by running it

1. Install: `[exact command]`
2. Start what it needs: `[e.g. service postgresql start; make seed-test-data]`
3. Run it the way a user or downstream job would: `[e.g. make run-local, dbt build --target ci,
   curl localhost:8080/health]`
4. Go through the part that changed, then try one thing that should fail and confirm it does.
5. Show the output (or a screenshot path) in your report. Test data only; never real credentials.

Known slow or flaky steps: [list them, or "none"].
