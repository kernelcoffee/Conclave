#!/usr/bin/env python3
"""Start guard.py from Python's bytecode cache: what hooks.json runs for each hook event.

    python3 -I launch.py <mode>      the modes, the input and the answers are those of guard.py

Python keeps no bytecode cache for a file it runs as a script, so a direct run of guard.py compiles
all of it on every guarded tool call, about half of the time a start takes. Loaded as a module it is
compiled once, into `__pycache__` beside it, and again when its size or modification time changes.

Python itself recompiles when the cache is absent, out of date or from another version, and goes on
when it cannot write one. It does not survive every damaged one, and a hook that ends with an error
guards nothing. So when the cache cannot be read, or its code raises before main() is there to call,
guard.py is loaded again from its source and the cache is replaced.

What is not detected: Python keeps no checksum of the code in a cache. Damage that still loads and
runs is not noticed: that code can answer differently from the source, end with an error or crash the
interpreter, at each start, until the cache is deleted or guard.py changes.

Nothing here touches sys.path or sys.argv, so guard.py beside this file is the only one loaded.
"""

import importlib.util
import os
import sys
from collections.abc import Callable
from importlib.machinery import SourceFileLoader
from types import ModuleType

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.py")


class FromSource(SourceFileLoader):
    """Compiles the source whatever the cache holds, and writes a whole cache where it can."""

    def get_data(self, path: str) -> bytes:
        if path != self.path:
            raise OSError("the cache is not read")  # to get_code this is a cache that is absent
        return super().get_data(path)


def load_main(loader: SourceFileLoader) -> Callable[[], None]:
    """Run the body of guard.py in a new module and return its main()."""
    module = ModuleType("guard")
    module.__file__ = GUARD
    sys.modules["guard"] = module
    exec(loader.get_code("guard"), module.__dict__)
    return module.main


def guard_main() -> Callable[[], None]:
    """main() of guard.py, from the cache when that can be loaded, else from the source."""
    try:
        return load_main(SourceFileLoader("guard", GUARD))
    except Exception:
        # A damaged cache raises anything: EOFError as it is read, TypeError or ImportError as its code
        # runs. Nothing is hidden: an error of the source itself is raised again by the load below.
        try:
            # removed first, so that it is gone even where no new one can be written (a full disk)
            os.remove(importlib.util.cache_from_source(GUARD))
        except OSError:
            # There is no cache, or its directory cannot be written: it stays as it is, and the load
            # below does not read it.
            pass
    # after the handler, so that Python reports an error of the source once
    return load_main(FromSource("guard", GUARD))


if __name__ == "__main__":
    main = guard_main()
    main()  # outside the fallback: a call is judged once, whatever main() raises
