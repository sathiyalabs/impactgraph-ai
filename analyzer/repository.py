import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path


# A checkout changes the whole working tree, so two analyses of the same
# repository must never overlap. The Flask API serves requests on threads,
# and without this lock a second request could check out its commit while
# the first one is still reading files, then restore the wrong ref.
_checkout_locks: dict[str, threading.Lock] = {}
_checkout_locks_guard = threading.Lock()


def _checkout_lock(repository_path: str) -> threading.Lock:
    key = str(Path(repository_path).resolve())
    with _checkout_locks_guard:
        return _checkout_locks.setdefault(key, threading.Lock())


def get_current_commit(repository_path: str) -> str:
    """Return the current commit SHA."""

    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repository_path,
        capture_output=True,
        text=True,
        check=True,
    )

    return result.stdout.strip()


def checkout_commit(
    repository_path: str,
    commit: str,
) -> None:
    """Checkout a specific commit."""

    subprocess.run(
        ["git", "checkout", "--quiet", commit],
        cwd=repository_path,
        check=True,
    )


def restore_commit(
    repository_path: str,
    commit: str,
) -> None:
    """Restore the repository to the original commit."""

    subprocess.run(
        ["git", "checkout", "--quiet", commit],
        cwd=repository_path,
        check=True,
    )


@contextmanager
def temporary_checkout(
    repository_path: str,
    commit: str,
):
    """
    Temporarily checkout a commit.

    The original commit is restored automatically
    when the context finishes, even if an error occurs.
    """

    with _checkout_lock(repository_path):
        original_commit = get_current_commit(repository_path)
        branch = subprocess.run(
            ["git", "symbolic-ref", "--quiet", "--short", "HEAD"],
            cwd=repository_path,
            capture_output=True,
            text=True,
        )
        original_ref = (
            branch.stdout.strip() if branch.returncode == 0 else original_commit
        )

        try:
            checkout_commit(repository_path, commit)
            yield
        finally:
            restore_commit(repository_path, original_ref)
