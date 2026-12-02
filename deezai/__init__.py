# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""DeezAI - see what AI is on your devices, what it talks to, and what is probing you.

The package is split by job; this module re-exports the public functions so callers
(the dashboard, tests) can use one namespace. Mutable settings live in deezai.core.
"""
import re  # noqa: F401
import socket  # noqa: F401

from . import core  # noqa: F401
from .signatures import *  # noqa: F401,F403
from .core import *  # noqa: F401,F403
from .helper import *  # noqa: F401,F403
from .holding import *  # noqa: F401,F403
from .agents import *  # noqa: F401,F403
from .family import *  # noqa: F401,F403
from .usage import *  # noqa: F401,F403
from .tripwire import *  # noqa: F401,F403
from .network import *  # noqa: F401,F403
from .devices import *  # noqa: F401,F403
from .online import *  # noqa: F401,F403
from .reports import *  # noqa: F401,F403
from .security import *  # noqa: F401,F403

__version__ = "1.1.0"
