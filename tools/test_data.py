"""Helpers for running repository checks without touching live runtime data."""

import io
import subprocess
import tarfile


def copy_committed_data(repo, destination):
    """Extract the committed data tree, excluding dirty and untracked runtime state."""
    archive = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD", "--", "data"],
        cwd=repo,
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as bundle:
        bundle.extractall(destination)
