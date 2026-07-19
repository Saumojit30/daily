import subprocess
import os


def get_git_log(project_path: str, since: str = "yesterday") -> list[dict]:
    if not project_path or not os.path.isdir(project_path):
        return []

    try:
        result = subprocess.run(
            ["git", "log", f"--since={since}", "--oneline", "--format=%H|%s|%ai"],
            cwd=project_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return []

        commits = []
        for line in result.stdout.strip().splitlines():
            parts = line.split("|", 2)
            if len(parts) == 3:
                commits.append({
                    "hash": parts[0][:7],
                    "message": parts[1],
                    "date": parts[2],
                })
        return commits
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []


def display_git_log(commits: list[dict], json_output: bool) -> None:
    if not commits:
        print("  (no commits found)")
        return

    if json_output:
        import json
        print(json.dumps(commits))
        return

    print(f"  {len(commits)} commit(s):")
    for c in commits:
        h = c["hash"]
        m = c["message"]
        print(f"    {h} {m}")