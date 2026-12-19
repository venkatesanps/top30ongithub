# Review instructions

Failure in this repo means [the worst thing a bug can do here, e.g. "a pipeline silently loads
wrong numbers" or "a user sees another user's data"]. Anything that can cause that is Important.

- Every claim about behaviour needs a file and line as evidence.
- If a bug is one case of a pattern, say so, so every case gets fixed.
- When [this area] changes, check [what broke there before].
- Skip lockfiles, generated code and anything CI already checks.
- Style and naming are Nits. Report five Nits at most.
