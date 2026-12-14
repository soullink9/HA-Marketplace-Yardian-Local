"""Type stub for pyyardian 1.4.2, which ships without type hints (no py.typed).

Only what Yardian Local uses, typed from the library's source. The controller's API isn't documented, so the
answers stay loosely typed (``dict[str, Any]``, ``list[Any]``): the integration checks them itself before using them
(see coordinator.py). Check this file against the library whenever pyyardian is updated; delete it once pyyardian
ships its own type hints.
"""

from dataclasses import dataclass
from typing import Any, Self

import aiohttp

__version__: str

class NotAuthorizedException(Exception):
    """The controller rejected the access token."""

class NetworkException(Exception):
    """The controller couldn't be reached."""

@dataclass
class YardianDeviceState:
    """Zones (``[name, enabled, ...]``) and the 0-based numbers of the running zones."""

    zones: list[list[Any]]
    active_zones: set[int]

class AsyncYardianClient:
    """Client for one controller."""

    model_type: str

    def __init__(self, websession: aiohttp.ClientSession, host: str, token: str | None = None) -> None: ...
    @classmethod
    async def create(cls, websession: aiohttp.ClientSession, host: str, token: str | None = None) -> Self: ...
    async def fetch_device_info(self) -> dict[str, Any]: ...
    async def fetch_oper_info(self) -> dict[str, Any]: ...
    async def fetch_device_state(self) -> YardianDeviceState: ...
    async def start_irrigation(self, zone_id: int, duration: int) -> None: ...
    async def stop_irrigation(self) -> None: ...
    async def stop_zone(self, zone_id: int) -> None: ...
