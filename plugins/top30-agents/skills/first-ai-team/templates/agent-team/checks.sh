#!/bin/bash
# What "done" means for this team. The stop hook and the reviewer run it. Exit 1 on any failure.
cd "$(dirname "$0")/.." || exit 1
fail=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }

check "memory file exists"           '[ -f memory/MEMORY.md ]'
check "memory under 200 lines"       '[ "$(wc -l < memory/MEMORY.md)" -le 200 ]'
check "drafts have no placeholders"  '! grep -rnE "\[(TODO|TBD|citation needed)\]" drafts 2>/dev/null'
check "every draft has a source link" '( for f in drafts/*.md; do [ -e "$f" ] || continue; grep -q "https\?://" "$f" || exit 1; done )'
# Add your own, e.g.: check "post under 2200 chars" '[ "$(wc -c < drafts/post.md)" -le 2200 ]'

exit $fail
