# Approval requests

Agents add one request here for every action that leaves this folder, then stop and wait.
The gate runs the command only after the person replies APPROVE, and only once. Numbers go
up by one; never reuse or edit a request that has a decision. Write it so the person can
decide in seconds: what happens, who it reaches, and how to take it back.

Format (the COMMAND line must be exactly the command that will run):

    ## REQ-<n>
    ACTION: what will happen, in plain words
    COMMAND: the exact command
    REACHES: who or what it touches
    WHEN: now, or the scheduled time
    WHAT CHANGES: what is different afterwards
    HOW TO UNDO: how to reverse it, or "can't be undone"
    WAITING FOR: APPROVE / EDIT / SKIP

<!-- requests below this line -->
