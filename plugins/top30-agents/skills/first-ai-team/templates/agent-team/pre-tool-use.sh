#!/bin/bash
# PreToolUse (Bash): exit 2 blocks the command and Claude reads stderr as the reason.
# Second layer behind the deny rules in settings.json: catches risky shapes the rules can't spell.
input=$(cat)
block() { echo "Blocked by .claude/hooks/pre-tool-use.sh: $1. Ask the user first, or do it another way." >&2; exit 2; }

echo "$input" | grep -Eq 'rm +-[a-zA-Z]*r[a-zA-Z]*f? +(/|~|\$HOME)([" ]|$)'      && block "recursive delete of / or home"
echo "$input" | grep -Eq '(curl|wget)[^|]*\|[[:space:]]*(ba|z)?sh'                 && block "piping a download into a shell"
echo "$input" | grep -Eq 'git +push[^"]*(--force|-f( |"|$))'                         && block "force push"
echo "$input" | grep -Eq '(npm|pnpm|yarn) +publish|twine +upload|gh +release +create' && block "publishing a package or release"
echo "$input" | grep -Eiq '(post|publish|tweet|send)[_-]?(to)?[_-]?(x|twitter|linkedin|instagram|slack|email)' \
  && block "posting or sending outside this folder"
exit 0
