import argparse
import sys
from datetime import date, timedelta

from daily import config as cfg
from daily import db
from daily import display as disp
from daily import gitlog


def main():
    db.init()

    conf = cfg.load_config()

    parser = argparse.ArgumentParser(
        prog='daily',
        description='Project status tracker -- log work, recall yesterday, plan today',
    )
    parser.add_argument('--limit', '-n', type=int, default=conf.prompt_limit,
                        help='Number of recent entries to show during prompt')
    sub = parser.add_subparsers(dest='command', metavar='<command>')

    # --- add ---
    p_add = sub.add_parser('add', help='Register a new project')
    p_add.add_argument('name', help='Project name')
    p_add.add_argument('--path', help='Optional project directory path')

    # --- log ---
    p_log = sub.add_parser('log', help='Log what you just did (detects and warns on same-day duplicates)')
    p_log.add_argument('project', help='Project name')
    p_log.add_argument('message', nargs='+', help='What you did')

    # --- plan ---
    p_plan = sub.add_parser('plan', help='Add a next-step todo (detects and warns on same-day duplicates)')
    p_plan.add_argument('project', help='Project name')
    p_plan.add_argument('todo', nargs='+', help='Todo description')

    # --- note ---
    p_note = sub.add_parser('note', help='Add a note (detects and warns on same-day duplicates)')
    p_note.add_argument('project', help='Project name')
    p_note.add_argument('message', nargs='+', help='Note text')

    # --- done ---
    p_done = sub.add_parser('done', help='Mark/unmark a plan as done')
    p_done.add_argument('project', help='Project name')
    p_done.add_argument('todo_id', type=int, help='Entry ID to mark done')
    p_done.add_argument('--undo', action='store_true', help='Un-mark a plan as done')

    # --- edit ---
    p_edit = sub.add_parser('edit', help='Edit an entry message by ID')
    p_edit.add_argument('entry_id', type=int, help='Entry ID to edit')
    p_edit.add_argument('message', nargs='+', help='New message')

    # --- rm ---
    p_rm = sub.add_parser('rm', help='Delete an entry by ID (with confirmation)')
    p_rm.add_argument('entry_id', type=int, help='Entry ID to delete')

    # --- status ---
    p_st = sub.add_parser('status', help='Show project(s) status')
    p_st.add_argument('project', nargs='?', help='Specific project')
    p_st.add_argument('--limit', type=int, default=conf.status_limit, help='Entries per project')
    p_st.add_argument('--json', action='store_true', help='JSON output')

    # --- yesterday ---
    p_yes = sub.add_parser('yesterday', help='Show what you did yesterday')
    p_yes.add_argument('--json', action='store_true', help='JSON output')

    # --- recent ---
    p_rec = sub.add_parser('recent', help='Show recent entries across all projects')
    p_rec.add_argument('--limit', type=int, default=10, help='Number of entries')
    p_rec.add_argument('--json', action='store_true', help='JSON output')

    # --- gitlog ---
    p_git = sub.add_parser('gitlog', help='Show recent git commits for a project')
    p_git.add_argument('project', help='Project name')
    p_git.add_argument('--since', default='yesterday', help='Git since filter')
    p_git.add_argument('--json', action='store_true', help='JSON output')

    # --- search ---
    p_search = sub.add_parser('search', help='Search entries by keyword')
    p_search.add_argument('keyword', help='Search keyword')
    p_search.add_argument('--project', help='Filter by project')
    p_search.add_argument('--type', dest='etype', choices=['log', 'plan', 'note'],
                          help='Filter by entry type')
    p_search.add_argument('--limit', type=int, default=10, help='Max results')
    p_search.add_argument('--json', action='store_true', help='JSON output')

    # --- week ---
    p_week = sub.add_parser('week', help='Show weekly summary')
    p_week.add_argument('--json', action='store_true', help='JSON output')

    # --- prompt ---
    p_prompt = sub.add_parser('prompt', help='Interactive daily check-in')
    p_prompt.add_argument('--limit', '-n', type=int, default=conf.prompt_limit,
                          help='Number of recent entries to show')

    args = parser.parse_args()

    if not args.command:
        _prompt(args, conf)
        return

    # --- dispatch ---
    handlers = {
        'add': _handle_add,
        'log': _handle_log,
        'plan': _handle_plan,
        'note': _handle_note,
        'done': _handle_done,
        'edit': _handle_edit,
        'rm': _handle_rm,
        'status': _handle_status,
        'yesterday': _handle_yesterday,
        'recent': _handle_recent,
        'gitlog': _handle_gitlog,
        'search': _handle_search,
        'week': _handle_week,
        'prompt': _prompt,
    }
    handler = handlers.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()


# --- Handlers ---

def _handle_add(args):
    try:
        pid = db.add_project(args.name, path=args.path)
        print(f'[OK] Project "{args.name}" registered.')
    except ValueError as e:
        print(f'[ERROR] {e}')


def _check_duplicate_and_confirm(project_id: int, etype: str, message: str) -> bool:
    today = date.today().strftime('%Y-%m-%d')
    dup = db.find_duplicate_entry(project_id, etype, message, today)
    if dup:
        print(f'[WARN] Duplicate {etype} entry found from earlier today:')
        print(f'       "{dup["message"]}"  ({dup["created_at"]})')
        resp = input('       Add anyway? [y/N] ').strip().lower()
        return resp == 'y' or resp == 'yes'
    return True


def _handle_log(args):
    msg = ' '.join(args.message)
    proj = db.get_or_create_project(args.project)
    if not _check_duplicate_and_confirm(proj, 'log', msg):
        return
    eid = db.add_entry(proj, 'log', msg)
    print(f'[OK] Logged for "{args.project}"')


def _handle_plan(args):
    todo = ' '.join(args.todo)
    proj = db.get_or_create_project(args.project)
    if not _check_duplicate_and_confirm(proj, 'plan', todo):
        return
    eid = db.add_entry(proj, 'plan', todo)
    print(f'[OK] Plan added (id={eid}) for "{args.project}"')


def _handle_note(args):
    msg = ' '.join(args.message)
    proj = db.get_or_create_project(args.project)
    if not _check_duplicate_and_confirm(proj, 'note', msg):
        return
    eid = db.add_entry(proj, 'note', msg)
    print(f'[OK] Note added for "{args.project}"')


def _handle_done(args):
    proj = db.get_project(args.project)
    if not proj:
        print(f'[ERROR] Project "{args.project}" not found')
        return
    if args.undo:
        ok = db.mark_undone(args.todo_id, proj['id'])
        if ok:
            print(f'[OK] Plan #{args.todo_id} marked not done for "{args.project}"')
        else:
            print(f'[ERROR] Plan #{args.todo_id} not found for "{args.project}"')
    else:
        ok = db.mark_done(args.todo_id, proj['id'])
        if ok:
            print(f'[OK] Plan #{args.todo_id} marked done for "{args.project}"')
        else:
            print(f'[ERROR] Plan #{args.todo_id} not found for "{args.project}"')


def _handle_edit(args):
    msg = ' '.join(args.message)
    entry = db.get_entry(args.entry_id)
    if not entry:
        print(f'[ERROR] Entry #{args.entry_id} not found')
        return
    db.update_entry(args.entry_id, msg)
    print(f'[OK] Entry #{args.entry_id} updated')


def _handle_rm(args):
    entry = db.get_entry(args.entry_id)
    if not entry:
        print(f'[ERROR] Entry #{args.entry_id} not found')
        return
    print(f'Entry #{args.entry_id}: [{entry["type"]}] {entry["project_name"]}: {entry["message"]}')
    resp = input('Are you sure? [y/N] ').strip().lower()
    if resp != 'y' and resp != 'yes':
        print('[CANCEL] Deletion aborted')
        return
    db.delete_entry(args.entry_id)
    print(f'[OK] Entry #{args.entry_id} deleted')


def _handle_status(args):
    if args.project:
        proj = db.get_project(args.project)
        if not proj:
            print(f'[ERROR] Project "{args.project}" not found')
            return
        entries = db.get_entries(proj['id'], limit=args.limit)
        # also get pending plans separately
        plans = db.get_entries(proj['id'], limit=10, etype='plan', done=0)
        disp.display_project_status(proj, entries + plans, args.json)
    else:
        projects = db.list_projects()
        if not projects:
            print('No projects registered. Use "daily add <name>" to add one.')
            return
        if args.json:
            out = []
        for p in projects:
            entries = db.get_entries(p['id'], limit=args.limit)
            plans = db.get_entries(p['id'], limit=5, etype='plan', done=0)
            if args.json:
                out.append({
                    'name': p['name'],
                    'status': p['status'],
                    'recent': [
                        {'type': e['type'], 'message': e['message'], 'time': e['created_at'], 'done': bool(e['done'])}
                        for e in entries + plans
                    ],
                })
            else:
                disp.display_project_status(p, entries + plans, False)
        if args.json:
            import json
            print(json.dumps(out))


def _handle_yesterday(args):
    entries = db.get_all_entries(since=db.yesterday_start(), limit=100)
    # filter to yesterday only
    ys = db.yesterday_start()
    ye = db.yesterday_end()
    entries = [e for e in entries if ys <= e['created_at'] < ye]
    if not args.json:
        disp.display_yesterday_title()
    disp.display_yesterday(entries, args.json)


def _handle_recent(args):
    entries = db.get_all_entries(limit=args.limit)
    disp.display_recent(entries, args.json)


def _handle_gitlog(args):
    proj = db.get_project(args.project)
    if not proj:
        print(f'[ERROR] Project "{args.project}" not found')
        return
    commits = gitlog.get_git_log(proj.get('path') or '', since=args.since)
    gitlog.display_git_log(commits, args.json)


def _handle_search(args):
    project_id = None
    if args.project:
        proj = db.get_project(args.project)
        if not proj:
            print(f'[ERROR] Project "{args.project}" not found')
            return
        project_id = proj['id']
    entries = db.search_entries(args.keyword, project_id=project_id, etype=args.etype, limit=args.limit)
    if not entries:
        print('  (no matching entries)')
        return
    disp.display_recent(entries, args.json)


def _handle_week(args):
    stats = db.get_week_stats()
    disp.display_week_summary(stats, args.json)


def _prompt(args=None, conf=None):
    if args is not None:
        limit = args.limit
    elif conf is not None:
        limit = conf.prompt_limit
    else:
        limit = 5
    yesterday_entries = db.get_all_entries(since=db.yesterday_start(), limit=limit)
    ys = db.yesterday_start()
    ye = db.yesterday_end()
    yesterday_entries = [e for e in yesterday_entries if ys <= e['created_at'] < ye]

    today_entries = db.get_all_entries(since=db.today_start(), limit=limit)

    if yesterday_entries:
        disp.display_yesterday_title()
        disp.display_yesterday(yesterday_entries, False)
        print()
    else:
        print('--- yesterday ---')
        print('  (nothing logged)')
        print()

    disp.display_today_title()
    if today_entries:
        disp.display_recent(today_entries, False)
        print()
    else:
        print('  (nothing yet)')
        print()

    print('Log what you are working on now (or "skip" / "done"):')
    try:
        line = input('> ').strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return

    if line.lower() in ('skip', 'done', ''):
        return
    if ':' in line:
        proj_name, msg = line.split(':', 1)
        proj_name = proj_name.strip()
        msg = msg.strip()
    else:
        default = conf.default_project if conf else 'general'
        proj_name = default
        msg = line

    if msg:
        proj = db.get_or_create_project(proj_name)
        if not _check_duplicate_and_confirm(proj, 'log', msg):
            return
        db.add_entry(proj, 'log', msg)
        print(f'[OK] Logged for "{proj_name}"')