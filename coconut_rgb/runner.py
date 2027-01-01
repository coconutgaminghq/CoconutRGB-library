"""The render loop that drives an effect into every device."""

from __future__ import annotations

import threading
import time
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .color import RGB
from .effects import Effect, Off
from .model import Device
from .provider import Provider

__all__ = ["EffectRunner"]

ErrorHandler = Callable[[str], None]


class EffectRunner:
    """Renders an effect into every device from every provider.

    One slow or dead provider must not stall the others, so each push is guarded and failures are
    reported through ``on_error`` instead of raised.

    ```python
    runner = EffectRunner(Rainbow(), fps=30)
    runner.add_provider(OpenRgbProvider())
    runner.refresh()
    with runner:                 # start() on enter, stop() on exit
        time.sleep(10)
    ```
    """

    def __init__(
        self,
        effect: Optional[Effect] = None,
        fps: int = 30,
        on_error: Optional[ErrorHandler] = None,
    ) -> None:
        if not 1 <= fps <= 120:
            raise ValueError("fps must be 1-120")
        self.effect: Effect = effect if effect is not None else Off()
        self.fps = fps
        self.on_error = on_error

        self._providers: List[Provider] = []
        self._targets: Dict[str, Tuple[Provider, Device, List[RGB]]] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # -- wiring -------------------------------------------------------------------------------

    def add_provider(self, provider: Provider) -> None:
        with self._lock:
            if provider not in self._providers:
                self._providers.append(provider)

    @property
    def devices(self) -> Sequence[Device]:
        with self._lock:
            return [device for _, device, _ in self._targets.values()]

    def refresh(self) -> Sequence[Device]:
        """Discover devices from every provider. Blocking; safe to call while running."""
        found: List[Device] = []
        new_targets: Dict[str, Tuple[Provider, Device, List[RGB]]] = {}

        with self._lock:
            providers = list(self._providers)

        for provider in providers:
            try:
                devices = provider.refresh()
            except Exception as exc:  # a broken provider must not take the others down
                self._report(f"{provider.name}: {exc}")
                continue

            for device in devices:
                new_targets[device.id] = (provider, device, [RGB(0, 0, 0)] * device.led_count)
                found.append(device)

        with self._lock:
            self._targets = new_targets

        return found

    # -- loop ---------------------------------------------------------------------------------

    def start(self) -> None:
        """Start the render thread. Idempotent."""
        if self._thread is not None and self._thread.is_alive():
            return
        if not self._targets:
            self.refresh()
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="coconut-rgb", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        """Stop the render thread and leave the hardware dark."""
        self._stop.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
        self._thread = None
        self._blank()

    def __enter__(self) -> EffectRunner:
        self.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.stop()

    def close(self) -> None:
        """Stop, blank the hardware and close every provider."""
        self.stop()
        with self._lock:
            providers = list(self._providers)
        for provider in providers:
            try:
                provider.close()
            except Exception as exc:
                self._report(f"{provider.name}: {exc}")

    def _run(self) -> None:
        interval = 1.0 / self.fps
        started = time.monotonic()
        next_frame = started

        while not self._stop.is_set():
            now = time.monotonic()
            elapsed = now - started

            with self._lock:
                targets = list(self._targets.values())

            for provider, device, buffer in targets:
                try:
                    self.effect.render(buffer, device, elapsed)
                    provider.set_colors(device, buffer)
                except Exception as exc:
                    self._report(f"{provider.name}/{device.name}: {exc}")

            next_frame += interval
            delay = next_frame - time.monotonic()
            if delay > 0:
                self._stop.wait(delay)
            else:
                next_frame = time.monotonic()

    def _blank(self) -> None:
        with self._lock:
            targets = list(self._targets.values())
        for provider, device, _ in targets:
            try:
                provider.set_colors(device, [RGB(0, 0, 0)] * device.led_count)
            except Exception as exc:
                self._report(f"{provider.name}/{device.name}: {exc}")

    def _report(self, message: str) -> None:
        if self.on_error is not None:
            self.on_error(message)
