#!/usr/bin/env python3
"""Claude Code PreToolUse hook: ask for confirmation before the agent reads a
database or data table.

Why: research data may be sensitive (health records, minors), and whatever the
agent reads is sent to the model provider.

It asks when:
  - Read, Edit, Write, NotebookEdit: the file is a database or a table (by
    extension), or a .json, .jsonl or .dat file inside a data folder.
  - Grep: the path, glob or type points to any of the above or to a data folder.
  - Bash, PowerShell, Monitor and `run_in_terminal`: the command text names such a
    file or a path inside a data folder.
  - Some connector tools that read remote files (see REMOTE_TOOLS): always,
    because the input holds an id and not a file name.
  - The input cannot be checked (error).

Limit: for commands, only the command text is checked. It does not see what a
script opens, or paths held in variables or in wildcards with no recognizable
extension. It is a reminder, NOT a security boundary.

Standard library only.
"""
import json
import re
import sys
import unicodedata

DATABASE_EXT = (".sav", ".zsav", ".por", ".jasp", ".omv", ".dta", ".rds", ".rdata",
                ".rda", ".sas7bdat", ".sqlite", ".sqlite3", ".db", ".mdb", ".accdb",
                ".dbf", ".parquet", ".feather")
TABLE_EXT = (".xlsx", ".xlsm", ".xlsb", ".xls", ".ods", ".csv", ".tsv", ".tab")
DATA_FOLDER_EXT = (".json", ".jsonl", ".dat")
# Folder names treated as data folders (English and Spanish), with an optional
# numeric prefix or suffix, e.g. "data", "70-datos", "data_raw".
FOLDER = (r"(?:\d+[-_ .]+)?(?:datos|data|microdatos|microdata|databases?|"
          r"bases?(?: de datos)?)(?:[-_][^/]*)?")

FILE_TOOLS = ("Read", "Edit", "Write", "NotebookEdit")
SHELL_TOOLS = ("Bash", "PowerShell", "Monitor")
TERMINAL_TOOL = "run_in_terminal"
REMOTE_TOOLS = ("read_file_content", "download_file_content", "get_values",
                "download_gmail_attachment")


def normalize(text):
    # macOS returns decomposed accented names: drop the combining marks.
    plain = "".join(c for c in unicodedata.normalize("NFKD", text)
                    if not unicodedata.combining(c))
    return plain.replace("\\", "/").lower()


def in_data_folder(parts):
    return any(re.fullmatch(FOLDER, p) for p in parts)


def is_data_file(path):
    parts = normalize(path).split("/")
    name, folders = parts[-1], parts[:-1]
    if name.endswith(DATABASE_EXT + TABLE_EXT):
        return True
    return name.endswith(DATA_FOLDER_EXT) and in_data_folder(folders)


def alternatives(extensions):
    return "(?:" + "|".join(e[1:] for e in extensions) + r")(?![\w.])"


def command_touches_data(command):
    text = normalize(command)
    if re.search(r"\." + alternatives(DATABASE_EXT + TABLE_EXT), text):
        return True
    # A data folder used as part of a path, with any file or wildcard.
    folder = FOLDER.replace("[^/]*", r"[^/\s\"']*")
    return bool(re.search(r"(?:^|[/\"'\s=<>(])" + folder + "/", text))


def grep_touches_data(tool_input):
    path = normalize(tool_input.get("path") or "")
    pattern = normalize(tool_input.get("glob") or "")
    if path and (is_data_file(path) or in_data_folder(path.split("/"))):
        return True
    if normalize(tool_input.get("type") or "") in [e[1:] for e in DATABASE_EXT + TABLE_EXT]:
        return True
    if in_data_folder(pattern.split("/")[:-1]):
        return True
    return bool(re.search(r"\.\{?(?:[\w]+,)*" + alternatives(DATABASE_EXT + TABLE_EXT), pattern))


def evaluate(event):
    """Return the reason to ask for confirmation, or None."""
    tool = event["tool_name"]
    tool_input = event["tool_input"]
    short = tool.rsplit("__", 1)[-1]
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path")
        if not path:
            raise ValueError("missing path")
        if is_data_file(path):
            name = path.replace("\\", "/").rsplit("/", 1)[-1]
            return (f"Database or table ({name}): opening it sends its content to the "
                    "model. Alternative: a local script that prints only aggregates.")
    elif tool in SHELL_TOOLS or (tool.startswith("mcp__") and short == TERMINAL_TOOL):
        if tool == "Monitor" and "command" not in tool_input:
            return None  # WebSocket monitor: runs no command.
        if command_touches_data(tool_input["command"]):
            return ("The command names a database, table or data folder. Approve only if "
                    "its output shows no rows or identifiable data.")
    elif tool == "Grep":
        if grep_touches_data(tool_input):
            return "The search targets data files: its results send rows to the model."
    elif tool.startswith("mcp__") and short in REMOTE_TOOLS:
        return ("Reading a remote file, sheet or attachment: the hook does not know its "
                "name. Check that it is not a database and holds no personal data.")
    return None


def main():
    try:
        reason = evaluate(json.loads(sys.stdin.buffer.read().decode("utf-8")))
    except Exception as error:
        reason = (f"guard_research_data could not check this call ({type(error).__name__}). "
                  "Confirm only if you know it does not access data.")
    if reason:
        output = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                         "permissionDecision": "ask",
                                         "permissionDecisionReason": reason}}
        sys.stdout.buffer.write(json.dumps(output, ensure_ascii=True).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
