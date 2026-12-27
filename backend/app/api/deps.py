"""Helpers shared by several API modules (API modules do not import each other)."""

from __future__ import annotations

from app.models.auth import User
from app.services.gitrepo.git import Author


def author(user: User) -> Author:
    """Commit author of the signed-in user for the git-backed apps."""
    return Author(user.display_name, user.username)
