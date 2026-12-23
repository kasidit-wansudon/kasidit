---
description: Open the user's real Chrome (macOS) even when a headless test Chrome is hiding it, then check the Claude in Chrome connection
---

Make sure the user's own Chrome has a visible window.

**Usage:** `/kasi-chrome [url]`

```bash
bash ~/.claude/skills/kasidit/scripts/kasi_chrome.sh [url]      # open or focus
bash ~/.claude/skills/kasidit/scripts/kasi_chrome.sh --status   # report only
```

**Run it without being asked when:**
- the user says to open Chrome, or that Chrome shows no window
- a task needs Claude in Chrome and `list_connected_browsers` returns `[]`

**Flow:**
1. Run the script. Exit 0 = a window is there. Exit 1 = no window. Exit 2 = not macOS, Chrome missing, or not an http(s) URL.
2. Need to control pages? Call `list_connected_browsers` again. The extension can take a few seconds; retry once.
3. Still `[]` → ask the user to click the Claude icon in Chrome and sign in. Do not type passwords.

**Rules:**
- Never kill Chrome. A headless one usually belongs to a test run in another session.
- Never use plain `open -a "Google Chrome"`: it focuses the headless process and nothing appears.
- Do not open Chrome when the built-in browser is enough for the task.
