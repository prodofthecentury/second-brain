"""Create marker (a) for a vault copy. Refuses the live vault before any write."""

from __future__ import annotations

import os
import sys

from scripts.smoke_vault_guard import create_marker


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("refused", file=sys.stderr)
        return 2
    try:
        create_marker(args[0], os.environ)
    except OSError:
        print("refused", file=sys.stderr)
        return 2
    except SystemExit as exc:
        print("refused", file=sys.stderr)
        code = exc.code
        if isinstance(code, int):
            return code
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
