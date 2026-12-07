# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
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


def test_airplane_mode_profiles_custom_switches_and_network_link():
    core.LOG_DIR = tempfile.mkdtemp()
    place._A.clear()
    uni = {"gateway": "10.20.0.1", "gateway_mac": "11:22:33:44:55:66", "wifi": "eduroam"}
    real, was_online = place.fingerprint, core.ONLINE
    try:
        place.fingerprint = lambda: uni
        core.ONLINE = True
        place.apply("home")
        assert place.blocked("/api/ctf/run") is None and place.off_groups() == set()
        r = place.set_airplane(on=True, profile="school")                    # manual, even at home
        assert r["active"] == "airplane" and place.blocked("/api/ctf/run") and place.blocked("/api/scan-network")
        assert place.off("notices") and core.ONLINE is True                   # school keeps online lookups
        place.set_airplane(profile="exam")
        assert core.ONLINE is False and "airplane mode" in place.blocked("/api/online")
        place.set_airplane(custom=["usb"])                                     # my own switches
        assert place.airplane()["profile"] == "custom" and place.blocked("/api/serial-listen") and not place.blocked("/api/scan-network")
        assert core.ONLINE is True                                             # the person's own choice comes back
        place.set_airplane(on=False)
        assert place.off_groups() == set()
        place.set_airplane(link_network="work")                               # eduroam -> work rules when away
        place.apply("away")
        assert place.active() == ("network", "work") and place.blocked("/api/sec/cve") and core.ONLINE is False
        place.set_airplane(link_network="")                                    # unlink: the usual away rules
        place.apply("away")
        assert place.active() == ("away", "public") and place.blocked("/api/sec/cve") is None and core.ONLINE is True
        place._A.clear()
        assert place.airplane()["networks"] == [] and place.airplane()["on"] is False   # saved to disk
    finally:
        place.fingerprint = real
        core.PLACE = None
        core.ONLINE = was_online
        core.AGENT_NOTICE = True
        place._A.clear()
