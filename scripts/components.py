#!/usr/bin/env python3
"""Copies each component's documents from its repository into the book. See ADR 5."""

import posixpath
import re
import subprocess
import tempfile
from pathlib import Path

ORGANISATION = "https://github.com/marshalyard"
# Repository: {file in the repository: page in the book}. New pages also go in src/SUMMARY.md.
COMPONENTS = {
    "pointsman": {"README.md": "overview.md", "docs/design.md": "design.md"},
}
BOOK = Path(__file__).resolve().parent.parent / "src" / "components"
LINK = re.compile(r"\]\(([^)\s]+)\)")


def rewrite(text, source, pages, repository):
    """Makes the relative links of `source` work from its page in the book."""

    def link(match):
        target = match.group(1)
        if target.startswith("#") or re.match(r"[a-z]+:", target):
            return match.group(0)
        path, mark, anchor = target.partition("#")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        if path in pages:
            return f"]({pages[path]}{mark}{anchor})"
        return f"]({ORGANISATION}/{repository}/blob/main/{path}{mark}{anchor})"

    return LINK.sub(link, text)


def main():
    for repository, pages in COMPONENTS.items():
        with tempfile.TemporaryDirectory() as clone:
            url = f"{ORGANISATION}/{repository}.git"
            subprocess.run(["git", "clone", "--quiet", "--depth", "1", url, clone], check=True)
            (BOOK / repository).mkdir(parents=True, exist_ok=True)
            for source, page in pages.items():
                text = (Path(clone) / source).read_text(encoding="utf-8")
                note = (
                    f"> Maintained in [{repository}]({ORGANISATION}/{repository}/blob/main/{source}). "
                    "Edit it there.\n\n"
                )
                (BOOK / repository / page).write_text(
                    note + rewrite(text, source, pages, repository), encoding="utf-8"
                )


if __name__ == "__main__":
    main()
