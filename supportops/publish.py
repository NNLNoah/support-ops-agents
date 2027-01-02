"""Commit the shift's results and push them, so the next scheduled run can see them."""
import subprocess

from . import store

BRANCH = "main"
# The project owner, credited on every shift. This is GitHub's private no-reply address.
CO_AUTHOR = "Co-authored-by: Noah Nemes-Lauzier <144702910+NNLNoah@users.noreply.github.com>"


def git(root, *args):
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if done.returncode:
        raise store.StateError(f"git {args[0]} failed: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def publish(root):
    """Only state/ is committed: a scheduled run must never change code or prompts.

    There is no force push and no merge. If someone else pushed first, this fails
    and a person decides, because two runs may have triaged the same tickets.
    """
    git(root, "add", "--", "state")
    if git(root, "status", "--porcelain", "--", "state"):
        git(root, "commit", "-m", f"Shift {store.current_shift(root)} results",
            "-m", CO_AUTHOR, "--", "state")
    git(root, "push", "origin", f"HEAD:{BRANCH}")
    return git(root, "rev-parse", "--short", "HEAD")
