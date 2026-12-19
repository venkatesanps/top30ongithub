#!/bin/bash
# PostToolUse (Edit|Write): the edit already happened, so this can't undo it. Exit 2 shows stderr to
# Claude, which then fixes the file. Checks what has a right answer: syntax and broken placeholders.
input=$(cat)
file=$(printf '%s' "$input" | grep -o '"file_path"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*:[[:space:]]*"//; s/"$//')
[ -n "$file" ] && [ -f "$file" ] || exit 0
problem=""
case "$file" in
  *.sh)   bash -n "$file" 2>/tmp/post-tool-use.$$ || problem=$(cat /tmp/post-tool-use.$$) ;;
  *.json) python3 -m json.tool "$file" >/dev/null 2>/tmp/post-tool-use.$$ || problem=$(cat /tmp/post-tool-use.$$) ;;
  *.py)   python3 -m py_compile "$file" 2>/tmp/post-tool-use.$$ || problem=$(cat /tmp/post-tool-use.$$) ;;
  *.md)   grep -nE '\[(TODO|TBD|citation needed)\]|lorem ipsum' "$file" >/tmp/post-tool-use.$$ && problem="Unfinished placeholders: $(head -3 /tmp/post-tool-use.$$)" ;;
esac
rm -f /tmp/post-tool-use.$$
if [ -n "$problem" ]; then
  echo "post-tool-use check failed for $file: $problem" >&2
  exit 2
fi
exit 0
