"""Business definitions for one subject area ("domain pack"): table and column descriptions,
metric definitions, modelling rules and example queries, sent to Claude with the schema.

Without them the model guesses what "volume" or "chargeback rate" means and usually gets a
plausible, wrong number (refunds counted as sales, approval rate from settled rows only). A pack
is a folder under domains/ with a domain.json; {table} placeholders are filled with the real
table names of the connected database, so one pack works for SQLite and Snowflake.

Only definitions are sent, never data values.
"""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

DOMAINS = Path(__file__).resolve().parent.parent / "domains"
_PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")


@dataclass
class Domain:
    name: str
    title: str = ""
    description: str = ""
    folder: Path = None
    sample_db: str = ""
    tables: dict = field(default_factory=dict)
    sensitive: list = field(default_factory=list)
    metrics: list = field(default_factory=list)
    rules: list = field(default_factory=list)
    examples: list = field(default_factory=list)

    def table_names(self):
        return set(self.tables)

    def apply(self, schema):
        """Attach descriptions and extra personal-column flags to a Schema read from the database."""
        for key in schema.tables:
            bare = key.split(".")[-1]
            spec = self.tables.get(bare)
            if not spec:
                continue
            if spec.get("about"):
                schema.notes[key] = spec["about"]
            for col, text in spec.get("columns", {}).items():
                schema.notes[f"{key}.{col}"] = text
        for s in self.sensitive:
            t, c = s.lower().rsplit(".", 1)
            for key in schema.tables:
                if key.split(".")[-1] == t:
                    schema.sensitive.add(f"{key}.{c}")
        return schema

    def render(self, text, schema):
        """Fill {table} placeholders with the connected database's table names."""
        names = {k.split(".")[-1]: k for k in schema.tables}

        def sub(m):
            t = m.group(1)
            if t not in names:
                raise KeyError(f"domain {self.name} refers to {t}, which isn't in the connected schema")
            return names[t]
        return _PLACEHOLDER.sub(sub, text)

    def missing_tables(self, schema):
        have = {k.split(".")[-1] for k in schema.tables}
        return sorted(self.table_names() - have)

    def context_text(self, schema):
        """The business-definitions block sent to the model (definitions only, no data)."""
        out = [f"Subject area: {self.title or self.name}. {self.description}".strip(), "", "Metric definitions:"]
        for m in self.metrics:
            aka = f" (also: {', '.join(m['aka'])})" if m.get("aka") else ""
            out.append(f"- {m['name']}{aka}: {self.render(m['definition'], schema)}")
        if self.rules:
            out += ["", "Rules:"] + [f"- {self.render(r, schema)}" for r in self.rules]
        if self.examples:
            out += ["", "Worked examples:"]
            for ex in self.examples:
                out += [f"Q: {ex['question']}", f"SQL: {self.render(ex['sql'], schema)}"]
        return "\n".join(out)


def load(name_or_path):
    p = Path(name_or_path)
    if not p.exists():
        p = DOMAINS / str(name_or_path)
    if p.is_dir():
        p = p / "domain.json"
    if not p.is_file():
        known = sorted(d.name for d in DOMAINS.iterdir() if (d / "domain.json").is_file()) if DOMAINS.is_dir() else []
        raise FileNotFoundError(f"no domain pack {name_or_path!r} (have: {', '.join(known) or 'none'})")
    d = json.loads(p.read_text())
    return Domain(name=d["name"], title=d.get("title", ""), description=d.get("description", ""), folder=p.parent,
                  sample_db=d.get("sample_db", ""), tables=d.get("tables", {}), sensitive=d.get("sensitive", []),
                  metrics=d.get("metrics", []), rules=d.get("rules", []), examples=d.get("examples", []))
