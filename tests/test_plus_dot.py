# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The plus dot on the shrunk dial and web is light and see-through, not solid yellow (#56)."""
import pathlib
import re

DASH = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def _rule(selector):
    m = re.search(re.escape(selector) + r"\{([^}]*)\}", DASH)
    assert m, selector
    return m.group(1)


def test_both_plus_dots_are_pale_and_translucent():
    for sel in ("#dial .dmini .plus", "#nweb .wmini .plus"):
        r = _rule(sel)
        assert "background:rgba(255,236,150,.55)" in r and "#FECC02" not in r
        assert "color:#00205B" in r                        # the plus itself stays dark navy so it can be read
