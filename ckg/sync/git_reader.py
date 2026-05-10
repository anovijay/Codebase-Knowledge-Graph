from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import git


@dataclass
class CommitRecord:
    hash: str
    message: str
    author: str
    timestamp: str


def get_commits_since(repo_root: str, baseline_commit: Optional[str]) -> List[CommitRecord]:
    repo = git.Repo(repo_root)
    commits: List[CommitRecord] = []

    if baseline_commit is None:
        rev_iter = repo.iter_commits(repo.head.commit, reverse=True)
    else:
        try:
            rev_iter = repo.iter_commits(f"{baseline_commit}..HEAD", reverse=True)
        except git.exc.GitCommandError:
            rev_iter = repo.iter_commits(repo.head.commit, reverse=True)

    for commit in rev_iter:
        commits.append(CommitRecord(
            hash=commit.hexsha,
            message=commit.message,
            author=str(commit.author),
            timestamp=commit.committed_datetime.isoformat(),
        ))

    return commits


def get_tags(repo_root: str) -> Dict[str, str]:
    """Return mapping of commit_hash → tag_name."""
    repo = git.Repo(repo_root)
    result: Dict[str, str] = {}
    for tag in repo.tags:
        try:
            commit_hash = tag.commit.hexsha
            result[commit_hash] = tag.name
        except Exception:
            pass
    return result
