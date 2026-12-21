# guard-research-data

A small [Claude Code](https://claude.com/claude-code) `PreToolUse` hook that asks for confirmation before the agent reads a database or data table. Written for researchers who work with sensitive data (for example, public health and epidemiology) and use an AI coding assistant.

Whatever the agent reads is sent to the model provider. This hook makes that step explicit.

## What it catches

| Tool | Asks when |
|---|---|
| Read, Edit, Write, NotebookEdit | The file is a database or table (`.dta`, `.sav`, `.rds`, `.parquet`, `.csv`, `.xlsx`, ...) |
| Grep | The path, glob or type targets those files or a data folder |
| Bash, PowerShell, Monitor, terminal tools | The command text names such a file, or a path inside a data folder (`data/...`) |
| Some connector (MCP) read tools | Always, since the file name is unknown |

## Limits

**This is a reminder, not a security boundary.** For shell commands it only reads the command text: it does not see what a script opens, or paths hidden in variables or wildcards. It does not anonymize anything and does not replace your ethics committee or data protection requirements.

Also not checked:

- Commands that name a data folder without a slash, such as `cd data && cat x.json` or `grep -r x data`.
- A Grep with no path or glob, or over a folder not named as a data folder, even if it returns rows from data files.
- Files you attach with `@`: no `PreToolUse` hook runs for them (use `Read` deny rules).
- Compressed files, other formats (for example `.pkl`) and other MCP tools.

If the hook fails to start, the call goes ahead. In Claude Code 2.1.295 or later you can add `"onFailure": "block"` to the hook entry.

## Install

Requires Python 3.8 or later. No dependencies.

Copy `guard_research_data.py` to `~/.claude/hooks/` and add to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Read|Edit|Write|NotebookEdit|Grep|Bash|PowerShell|Monitor|mcp__.*",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$HOME/.claude/hooks/guard_research_data.py\""
          }
        ]
      }
    ]
  }
}
```

## Test

```bash
python3 -m unittest -v
```

## Adapting it

Edit the extension lists, `FOLDER` (data folder names) and `REMOTE_TOOLS` at the top of the script.

## Credits

Written by Sebastián Espinoza Martínez with AI assistance (Claude). MIT license.
