---
name: legacy-discovery
description: Inventory a legacy data component (PL/SQL packages, ETL mappings, stored procedures, SQL scripts, report definitions) and extract business rules with file:line plus column-level lineage for critical data elements. Use when starting a change or when a rule or number's origin is unclear.
---

# Legacy discovery

1. List the objects: `find <legacy path> -type f | head -500` and `wc -l` on entry points.
   Check: the entry points are named in discovery.md Scope.
2. Follow the logic, by stack:
   PL/SQL `grep -niE "procedure|function|cursor|insert into|update |merge into|delete from|execute immediate" file`;
   ETL mapping XML `grep -oE 'TRANSFORMATION [^>]*NAME="[^"]*"|SOURCE NAME="[^"]*"|TARGET NAME="[^"]*"' file`;
   report definitions: the data source queries, computed fields and filters.
   Check: every object in the inventory has upstream and downstream filled in.
3. Lineage: for each critical data element in team.json, source column → each transformation
   (file:line) → target column → report field. Check: no hop without a reference; dynamic SQL
   (`EXECUTE IMMEDIATE`) hops are listed under Unknowns.
4. Rules: one numbered sentence each with `file:line`. Watch for implicit rules: NVL/COALESCE
   defaults, TRUNC on dates, ROUND vs TRUNC on amounts, ORDER BY that later steps rely on,
   DISTINCT hiding duplicates, outer joins that drop rows through a WHERE clause.
5. Unknowns: runtime parameters, lookup tables maintained by hand, tribal knowledge.

## When it fails

| Symptom | Fix |
|---|---|
| Legacy folder outside the repo is blocked | The person sets team.json `legacy.path` (read-only) |
| Dynamic SQL hides the lineage | Record the template and the parameter sources; list the hop as Unknown |
| A file or query result shows live-looking data and the hook flags it | Stop and tell the person the source; it needs masking before use |
