import json
from datetime import datetime, date, timedelta


def _fmt_time(iso: str) -> str:
    if not iso:
        return ""
    dt = datetime.fromisoformat(iso)
    today = date.today()
    if dt.date() == today:
        return dt.strftime("%H:%M")
    yesterday = today - timedelta(days=1)
    if dt.date() == yesterday:
        return "yesterday " + dt.strftime("%H:%M")
    return dt.strftime("%b %d %H:%M")


def _plural(n: int, word: str) -> str:
    suffix = "s" if n != 1 else ""
    return f"{n} {word}{suffix}"


def display_project_status(proj: dict, entries: list[dict], json_output: bool):
    if json_output:
        logs = [e for e in entries if e["type"] == "log"]
        plans = [e for e in entries if e["type"] == "plan"]
        print(json.dumps({
            "name": proj["name"],
            "status": proj["status"],
            "path": proj.get("path"),
            "logs": [_fmt_time(e["created_at"]) + " -- " + e["message"] for e in logs],
            "plans": [{"id": e["id"], "msg": e["message"], "done": bool(e["done"])} for e in plans],
        }))
        return

    print(f'{proj["name"]} [{proj["status"]}]')
    for e in entries:
        if e["type"] == "plan" and e["done"]:
            prefix = "  [x]"
        else:
            prefix = "  [ ]"
        print(f'  {prefix} [{_fmt_time(e["created_at"])}] {e["message"]}')
    print()


def display_recent(entries: list[dict], json_output: bool):
    if json_output:
        print(json.dumps([
            {
                "project": e["project_name"],
                "type": e["type"],
                "message": e["message"],
                "time": e["created_at"],
                "done": bool(e["done"]),
            }
            for e in entries
        ]))
        return

    for e in entries:
        if e["type"] == "plan" and e["done"]:
            icon = " [x]"
        else:
            icon = ""
        label = "[log]" if e["type"] == "log" else "[plan]" if e["type"] == "plan" else "[note]"
        print(f'  {_fmt_time(e["created_at"])} {label} {icon} {e["project_name"]}: {e["message"]}')


def display_yesterday_title():
    y = date.today() - timedelta(days=1)
    print(f"--- {y.strftime('%b %d')} (yesterday) ---")


def display_today_title():
    t = date.today()
    print(f"--- {t.strftime('%b %d')} (today) ---")


def display_yesterday(entries, json_output):
    display_recent(entries, json_output)