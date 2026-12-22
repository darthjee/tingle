"""Helpers for the ``tingle install`` / ``tingle uninstall`` tests: the ``~/.bashrc`` marker block."""

START = "# >>> tingle >>>"
END = "# <<< tingle <<<"


def block(folder) -> str:
    """Return the marker block that ``tingle install`` writes for the tingle ``folder``."""
    return (
        f"{START}\n"
        f'export PATH="{folder}/bin:$PATH"\n'
        f'source "{folder}/completions/tingle.bash"\n'
        f"{END}\n"
    )
