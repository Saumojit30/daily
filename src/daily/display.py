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


def display_week_summary(stats: dict, json_output: bool):
    from datetime import date, timedelta
    t = date.today()
    monday = t - timedelta(days=t.weekday())
    sunday = monday + timedelta(days=6)

    if json_output:
        import json
        print(json.dumps({
            'week': monday.isocalendar()[1],
            'range': f'{monday.isoformat()} - {sunday.isoformat()}',
            'total_logs': stats['total_logs'],
            'total_plans': stats['total_plans'],
            'total_notes': stats['total_notes'],
            'plans_done': stats['plans_done'],
            'projects': stats['projects'],
        }))
        return

    week_num = monday.isocalendar()[1]
    print(f'week {week_num} ({monday.strftime("%b %d")} - {sunday.strftime("%b %d")})')
    projects = stats['projects']
    if not projects:
        print('  (no entries this week)')
        return
    for pname, pdata in sorted(projects.items()):
        parts = []
        if pdata['logs']:
            parts.append(f'{pdata["logs"]} log{"s" if pdata["logs"] != 1 else ""}')
        if pdata['plans']:
            done_str = f', {pdata["plans_done"]} done' if pdata['plans_done'] else ''
            parts.append(f'{pdata["plans"]} plan{"s" if pdata["plans"] != 1 else ""}{done_str}')
        if pdata['notes']:
            parts.append(f'{pdata["notes"]} note{"s" if pdata["notes"] != 1 else ""}')
        print(f'  {pname}: {", ".join(parts)}')
    total = stats['total_logs'] + stats['total_plans'] + stats['total_notes']
    print(f'  -- {_plural(total, "entry")} total, {stats["plans_done"]} plans completed')