# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import core, place  # noqa: E402


def test_home_is_recognised_by_router_and_away_blocks_network_features():
    core.LOG_DIR = tempfile.mkdtemp()
    home = {"gateway": "192.168.1.1", "gateway_mac": "aa:bb:cc:dd:ee:ff", "wifi": "MyHome"}
    uni = {"gateway": "10.20.0.1", "gateway_mac": "11:22:33:44:55:66", "wifi": "eduroam"}
    real = place.fingerprint
    try:
        place.fingerprint = lambda: uni
        assert place.apply("auto")[0] == "away" and core.AGENT_NOTICE is False        # nothing remembered: away
        assert place.blocked("/api/scan-network") and place.blocked("/api/scan-nearby") and not place.blocked("/api/state")
        assert place.remember_home(home)["ok"]
        assert place.apply("auto")[0] == "away"                                        # still at university
        place.fingerprint = lambda: dict(home, wifi="MyHome-5G")                       # same router, other band
        assert place.apply("auto") == ("home", "MyHome") and place.blocked("/api/scan-network") is None
        assert place.apply("campus")[0] == "away"
        place.forget_homes()
        assert place.homes() == []
    finally:
        place.fingerprint = real
        core.PLACE = None
        core.AGENT_NOTICE = True
