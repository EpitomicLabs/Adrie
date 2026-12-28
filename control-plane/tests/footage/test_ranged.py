from __future__ import annotations

import shutil
import subprocess
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import av
import pytest

from adrie_control_plane.footage.adapters import ranged


class Site:
    """Separate picture and sound files, as YouTube serves them, over real ranged HTTP."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.refuse_from: int | None = None
        self.spans: list[int] = []
        site = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                body = (site.folder / self.path.strip("/")).read_bytes()
                first, last = self.headers["Range"].removeprefix("bytes=").split("-")
                if site.refuse_from is not None and int(first) >= site.refuse_from:
                    self.send_error(403)
                    return
                part = body[int(first) : int(last) + 1]
                site.spans.append(len(part))
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {first}-{last}/{len(body)}")
                self.send_header("Content-Length", str(len(part)))
                self.end_headers()
                self.wfile.write(part)

            def log_message(self, *_: Any) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def info(self, *names: str) -> dict[str, Any]:
        base = f"http://127.0.0.1:{self.server.server_port}"
        return {"requested_formats": [{"url": f"{base}/{name}"} for name in names]}


@pytest.fixture(scope="module")
def media(tmp_path_factory: pytest.TempPathFactory) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("ffmpeg")
    folder = tmp_path_factory.mktemp("media")
    dash = "-movflags +frag_keyframe+empty_moov+default_base_moof+global_sidx -f mp4"
    for made in (
        f"-f lavfi -i testsrc2=d=40:s=320x240:r=10 -g 20 -pix_fmt yuv420p {dash} v.mp4",
        f"-f lavfi -i sine=d=40 -c:a aac {dash} a.mp4",
    ):
        subprocess.run([ffmpeg, "-v", "error", *made.split()], check=True, cwd=folder)
    return folder


@pytest.fixture
def site(media: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    monkeypatch.setattr(ranged, "PART_BYTES", 32 * 1024)
    served = Site(media)
    yield served
    served.server.shutdown()


def _seconds(path: Path) -> dict[str, float]:
    found: dict[str, float] = {}
    for kind in ("video", "audio"):
        with av.open(str(path)) as file:
            times = [
                float(packet.pts * packet.time_base)
                for packet in file.demux(next(s for s in file.streams if s.type == kind))
                if packet.pts is not None
            ]
            found[kind] = max(times) - min(times)
    return found


def test_a_span_reads_only_its_parts_and_keeps_the_sound(site: Site, tmp_path: Path) -> None:
    out = tmp_path / "span.mp4"
    start = ranged.read_span(
        site.info("v.mp4", "a.mp4"), "", (21.0, 27.0), out, stop=threading.Event()
    )
    assert start == pytest.approx(20.0, abs=0.2)  # the keyframe before 21.0
    seconds = _seconds(out)
    assert seconds["video"] == pytest.approx(7.0, abs=0.5)
    assert seconds["audio"] == pytest.approx(7.0, abs=0.5)
    whole = sum((site.folder / name).stat().st_size for name in ("v.mp4", "a.mp4"))
    assert max(site.spans) <= 32 * 1024 and sum(site.spans) < whole / 2


def test_no_window_reads_the_whole_file(site: Site, tmp_path: Path) -> None:
    out = tmp_path / "whole.mp4"
    assert ranged.read_span(site.info("v.mp4", "a.mp4"), "", None, out, stop=threading.Event()) == 0
    assert _seconds(out)["video"] == pytest.approx(39.9, abs=0.2)


def test_a_refused_part_is_an_error_not_a_short_clip(site: Site, tmp_path: Path) -> None:
    site.refuse_from = 64 * 1024
    with pytest.raises(ranged.RangeError, match=r"^http_403$"):
        ranged.read_span(site.info("v.mp4"), "", None, tmp_path / "x.mp4", stop=threading.Event())


def test_a_stopped_read_ends(site: Site, tmp_path: Path) -> None:
    stop = threading.Event()
    stop.set()
    with pytest.raises(ranged.RangeError, match=r"^stopped$"):
        ranged.read_span(site.info("v.mp4"), "", None, tmp_path / "x.mp4", stop=stop)
