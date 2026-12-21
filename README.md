# guard-research-data

A small [Claude Code](https://claude.com/claude-code) `PreToolUse` hook that asks for confirmation before the agent reads a database or data table. Written for researchers who work with sensitive data (for example, public health and epidemiology) and use an AI coding assistant.

Whatever the agent reads is sent to the model provider. This hook makes that step explicit.

## What it catches

| Tool | Asks when |
|---|---|
| Read, Edit, Write, NotebookEdit | The file is a database or table (`.dta`, `.sav`, `.rds`, `.parquet`, `.csv`, `.xlsx`, ...) |
| Grep | The path, glob or type targets those files or a data folder |
| Bash, PowerShell, Monitor, terminal tools | The command text names such a file or a data folder |
| Some connector (MCP) read tools | Always, since the file name is unknown |

## Limits

**This is a reminder, not a security boundary.** For shell commands it only reads the command text: it does not see what a script opens, or paths hidden in variables or wildcards. It does not anonymize anything and does not replace your ethics committee or data protection requirements.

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
