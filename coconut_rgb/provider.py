"""The one interface a device source implements."""

from __future__ import annotations

from typing import Protocol, Sequence, runtime_checkable

from .color import RGB
from .model import Device

__all__ = ["Provider"]


@runtime_checkable
class Provider(Protocol):
    """A source of devices.

    ``refresh`` must never raise because the backing software is missing: return an empty list
    and record the reason in ``last_error``. A UI thread calling it should not have to catch.
    """

    @property
    def name(self) -> str:
        """Short provider name, used in device ids and error messages."""
        ...

    @property
    def connected(self) -> bool:
        """Whether the last operation reached the backing software."""
        ...

    def refresh(self) -> Sequence[Device]:
        """Discover devices. Blocking; the runner calls it off the render thread."""
        ...

    def set_colors(self, device: Device, colors: Sequence[RGB]) -> None:
        """Push one full frame for ``device``, in device LED order."""
        ...

    def close(self) -> None:
        """Release anything held open. Must be safe to call twice."""
        ...
