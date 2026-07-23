# daily — Project Status Tracker

Log what you work on, recall yesterday, plan today. Works across multiple projects. Can be used directly or by AI agents.

## Install

```bash
pip install -e .
```

Data is stored in `~/.daily/status.db` (SQLite).

## Usage

### Quick start

```bash
# Register a project
daily add mdclean --path ./mdclean

# Log what you did
daily log mdclean "added --dry-run diff mode"

# Plan a task
daily plan mdclean "write README"

# Mark done
daily done mdclean 2

# Daily check-in
daily
```

### Commands

| Command | Description |
|---|---|
| `daily` | Interactive check-in — shows yesterday + today, prompts for new log |
| `daily prompt` | Same as above (explicit) |
| `daily add <name> [--path <dir>]` | Register a new project |
| `daily log <project> <message>` | Log what you just did (duplicates detection & confirmation) |
| `daily plan <project> <todo>` | Add a next-step todo (duplicates detection & confirmation) |
| `daily done <project> <id>` | Mark a plan as done |
| `daily status [project]` | Show all projects or a single project |
| `daily yesterday` | Show what you did yesterday |
| `daily recent --limit N` | Show last N entries across all projects |
| `daily gitlog <project> [--since d]` | Show git commits for a project |

> **Duplicate detection**: `log`, `plan`, and interactive `prompt` check for same-day duplicates (same project, same type, same message). If found, you are asked to confirm before inserting.

### Options

| Flag | Applies to | Description |
|---|---|---|
| `--json` | `status`, `yesterday`, `recent`, `gitlog` | Machine-readable JSON output |
| `--limit N` | `status`, `recent` | Max entries to show (default: 3/10) |

### For AI agents

All read commands accept `--json` for structured output that consumes fewer tokens:

```bash
daily recent --limit 5 --json
daily status --json
daily gitlog myproject --since "3 days ago" --json
```

## Storage

Single SQLite file at `~/.daily/status.db` — two tables, ~260 KB/year for active use across 3 projects.

```sql
CREATE TABLE projects (id INTEGER PRIMARY KEY, name TEXT UNIQUE, ...);
CREATE TABLE entries (id INTEGER PRIMARY KEY, project_id INTEGER REFERENCES projects(id), type TEXT, message TEXT, ...);
```

## License

MIT
