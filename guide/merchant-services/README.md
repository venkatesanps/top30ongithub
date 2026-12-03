# Merchant services guide page

The web front door for [`merchant-services-guide/`](../../merchant-services-guide/): the two money
flows as a scroll scene (sale amount from issuer to merchant, fees back the other way), the four
parts, the $100 worked example, the merchant hierarchy and the ways to read it (Built to Settle,
Confluence versions, diagrams). Every fact on it comes from the guide's README; the guide links the
public sources. Published at https://venkatesanps.github.io/top30ongithub/merchant-services/.

Same design as the [home page](../home/) (site study of zeromark.io, our own accent and copy).
Check after an edit:

```bash
python3 plugins/top30-ui/skills/site-study/scripts/study_report.py lint guide/merchant-services/index.html examples/site-study-zeromark/design.json
python3 tests/site_study/test_site_study.py
```
