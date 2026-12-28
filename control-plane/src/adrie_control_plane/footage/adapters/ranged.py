"""Read a span of a remote video in small parts. YouTube slows one long read to 80 to 200 KB/s,
and answers 1 MB parts at 380 to 1200 KB/s (measured 2026-12-28); ffmpeg only makes long reads."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import httpx

PART_BYTES = 1 << 20


class RangeError(Exception):
    """The span could not be read. Its message is a cause with no URL."""


class _Parts:
    """A remote file as PyAV reads it. PyAV does not pass a read error on, so `failed` keeps it."""

    def __init__(self, client: httpx.Client, source: dict[str, Any], stop: threading.Event) -> None:
        self._client = client
        self._url = source["url"]
        self._headers = source.get("http_headers") or {}
        self._stop = stop
        self._part: tuple[int, bytes] = (-1, b"")
        self._at = 0
        self.failed: RangeError | None = None
        self._size = 1
        self._load(0)

    def _load(self, number: int) -> bytes:
        if self._part[0] != number:
            if self._stop.is_set():
                raise RangeError("stopped")
            first = number * PART_BYTES
            last = first + PART_BYTES - 1
            try:
                answer = self._client.get(
                    self._url, headers={**self._headers, "Range": f"bytes={first}-{last}"}
                )
            except httpx.HTTPError as error:
                raise RangeError(type(error).__name__) from None
            if answer.status_code != 206:
                raise RangeError(f"http_{answer.status_code}")
            self._size = int(answer.headers["content-range"].rsplit("/", 1)[1])
            self._part = (number, answer.content)
        return self._part[1]

    def read(self, size: int = -1) -> bytes:
        if self.failed is not None or self._at >= self._size:
            return b""
        number, offset = divmod(self._at, PART_BYTES)
        try:
            data = self._load(number)[offset:][: size if size > 0 else None]
        except RangeError as error:
            self.failed = error
            return b""
        self._at += len(data)
        return data

    def seek(self, offset: int, whence: int = 0) -> int:
        self._at = offset + (0, self._at, self._size)[whence]
        return self._at

    def tell(self) -> int:
        return self._at


def read_span(
    info: dict[str, Any],
    proxy: str,
    window: tuple[float, float] | None,
    out: Path,
    stop: threading.Event,
) -> float:
    """Copy the window, from the keyframe before it, into `out`; returns the second it starts at.
    `info` is yt-dlp's answer: a picture and a sound file, or one with both."""
    import av

    start, end = window or (0.0, float("inf"))
    with (
        httpx.Client(proxy=proxy or None, timeout=8, trust_env=False, follow_redirects=True) as web,
        av.open(str(out), "w", format="mp4") as sink,
    ):
        packets: list[tuple[float, Any]] = []
        begin: float | None = None
        for source in info.get("requested_formats") or [info]:
            parts = _Parts(web, source, stop)
            try:
                with av.open(parts) as file:
                    streams = [s for s in file.streams if s.type in ("video", "audio")]
                    copies = {s.index: sink.add_stream_from_template(s) for s in streams}
                    if window is not None:
                        # Without a stream, the time is in microseconds and the picture leads.
                        file.seek(int((start if begin is None else begin) * 1_000_000))
                    ended: set[int] = set()
                    for packet in file.demux(streams):
                        if packet.dts is None or packet.pts is None:
                            continue
                        at = float(packet.dts * packet.time_base)
                        if begin is None:
                            begin = at
                        if at > end:
                            ended.add(packet.stream.index)
                            if len(ended) == len(streams):
                                break
                        elif at >= begin:
                            packet.stream = copies[packet.stream.index]
                            packets.append((at, packet))
            except (av.FFmpegError, ValueError) as error:
                raise parts.failed or RangeError(type(error).__name__) from None
            if parts.failed is not None:
                raise parts.failed
        if begin is None:
            raise RangeError("no file")
        for _, packet in sorted(packets, key=lambda one: one[0]):
            shift = int(begin / packet.time_base)
            packet.dts -= shift
            packet.pts -= shift
            sink.mux(packet)
    return begin
