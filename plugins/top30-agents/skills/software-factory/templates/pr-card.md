## What changed
<one or two sentences a reviewer can check against the diff>

## Why
<the order or issue this answers>

## Proof
- New test: `<tests/test_file.py::test_name>`
- Red on main for the right reason: `<the failing line from before.log>`
- Green with the change, rest of the suite green: `<PROVED line>`

## Risk
`<risk.py first line>`: <what makes it that, in a sentence>

## Not checked
<what no test covers here, and what a person should look at>

## How to undo
`git revert <merge commit>`; <anything else: data, flags, config>
