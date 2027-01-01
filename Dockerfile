# syntax=docker/dockerfile:1.7

FROM ghcr.io/astral-sh/uv:0.13.13 AS uv-tools
FROM oven/bun:1.4.5 AS bun-tools

FROM python:3.12-slim-bookworm AS runtime

COPY --from=uv-tools /uv /uvx /usr/local/bin/
COPY --from=bun-tools /usr/local/bin/bun /usr/local/bin/bun

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON=/usr/local/bin/python3.12 \
    UV_PYTHON_DOWNLOADS=never \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    ADRIE_CONTROL_PLANE_ARTIFACT_ROOT=/var/lib/thoth/artifacts \
    ADRIE_FFMPEG=/usr/bin/ffmpeg \
    ADRIE_FFPROBE=/usr/bin/ffprobe \
    YTDLP=/opt/adrie/control-plane/.venv/bin/yt-dlp \
    PATH=/opt/adrie/control-plane/.venv/bin:/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin

RUN apt-get update \
    && apt-get upgrade --yes \
    && apt-get install --yes --no-install-recommends ca-certificates ffmpeg tini \
        libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 adrie \
    && useradd --uid 10001 --gid 10001 --create-home \
        --home-dir /home/adrie --shell /usr/sbin/nologin adrie \
    && mkdir -p /opt/adrie/bin /opt/adrie/control-plane \
        /var/lib/thoth/artifacts /var/lib/thoth/account-profiles \
        /ms-playwright \
    && chown -R adrie:adrie /opt/adrie /var/lib/thoth /home/adrie /ms-playwright

WORKDIR /opt/adrie

COPY --chown=adrie:adrie control-plane/pyproject.toml control-plane/uv.lock /opt/adrie/control-plane/
RUN cd /opt/adrie/control-plane \
    && uv sync --frozen --no-cache --no-dev --extra acquisition --no-install-project

# Heavy, source-independent layers first: a code change reuses them from the build cache.
# Speech models for Stage 4 reactions, pinned and checksummed; never fetched at run time.
COPY --chown=adrie:adrie docker/fetch_speech_models.py /opt/adrie/bin/fetch_speech_models.py
RUN /opt/adrie/control-plane/.venv/bin/python /opt/adrie/bin/fetch_speech_models.py \
        --whisper large-v3-turbo --out /opt/adrie/models \
    && chown -R adrie:adrie /opt/adrie/models

# Camoufox (spec 2026-10-13, 3.4): Firefox's system libraries, then the browser in adrie's
# cache; `fetch` also installs fpgen's fingerprint model into the venv, so the chown below
# covers both. The locked camoufox package names the one browser build `fetch` installs.
# The image carries exactly ONE Chromium, patchright's: the stealthy sessions launch
# through patchright, which pins its own revision,
# and `scrapling install` would add playwright's as a second copy (the 2026-10-23 refresh
# shipped patchright without its browser and every card visit failed as headless_blocked).
# The tld snapshot keeps the one other thing `scrapling install` used to bake in.
# `fetch` reads the release through the GitHub API: anonymously a shared CI runner hits its
# rate limit (PR #135, 2026-11-24). CI passes its token as a build secret, which Camoufox
# reads from GITHUB_TOKEN; it never lands in a layer, and a local build without the secret
# runs anonymously as before.
RUN --mount=type=secret,id=github_token,required=false \
    export GITHUB_TOKEN="$(cat /run/secrets/github_token 2>/dev/null || true)" \
    && /opt/adrie/control-plane/.venv/bin/patchright install --with-deps chromium \
    && /opt/adrie/control-plane/.venv/bin/python -m playwright install-deps firefox \
    && /opt/adrie/control-plane/.venv/bin/python -c "from tld.utils import update_tld_names; update_tld_names(fail_silently=True)" \
    && HOME=/home/adrie /opt/adrie/control-plane/.venv/bin/python -m camoufox fetch \
    && chown -R adrie:adrie /home/adrie /ms-playwright /opt/adrie/control-plane/.venv

COPY --chown=adrie:adrie control-plane/src/ /opt/adrie/control-plane/src/
COPY --chown=adrie:adrie control-plane/migrations/ /opt/adrie/control-plane/migrations/
# Bundled SFX and their catalog, loaded into a workspace by `adrie-control assets import`.
COPY --chown=adrie:adrie assets/sfx/ /opt/adrie/assets/sfx/
COPY --chown=adrie:adrie assets/asset_catalog.json /opt/adrie/assets/asset_catalog.json
RUN cd /opt/adrie/control-plane \
    && uv sync --frozen --no-cache --no-dev --extra acquisition

# The apt layer at the top comes from the registry cache, so Debian fixes released later never
# reached the image (Trivy, 2026-12-07: libtiff). ADD checksums each release file's content:
# when Debian publishes, this small layer reruns and the 5 GB layers above stay cached.
ADD https://deb.debian.org/debian/dists/bookworm/InRelease /usr/local/share/adrie-apt/bookworm
ADD https://deb.debian.org/debian-security/dists/bookworm-security/InRelease /usr/local/share/adrie-apt/bookworm-security
RUN apt-get update \
    && apt-get upgrade --yes \
    && rm -rf /var/lib/apt/lists/*

RUN /opt/adrie/control-plane/.venv/bin/python -c \
        "import scrapling, adrie_control_plane, cv2, rapidocr, openai, faster_whisper, sherpa_onnx, camoufox" \
    && /opt/adrie/control-plane/.venv/bin/python -c \
        "import sys; assert sys.version_info[:2] == (3, 12), sys.version" \
    && /opt/adrie/control-plane/.venv/bin/python -c \
        "import adrie_control_plane as m; assert m.__file__.startswith('/opt/adrie/control-plane/src/'), m.__file__" \
    && bun --version

EXPOSE 8000

USER adrie

# The browser must start, not only exist: a missing system library fails here, not in a lease.
RUN /opt/adrie/control-plane/.venv/bin/python -c \
        "from camoufox.sync_api import Camoufox; c = Camoufox(headless=True); b = c.__enter__(); b.new_page().goto('about:blank'); c.__exit__(None, None, None)"

RUN test -w /var/lib/thoth/artifacts \
    && test -w /var/lib/thoth/account-profiles \
    && test -f /usr/share/zoneinfo/Asia/Jakarta \
    && test -x /opt/adrie/control-plane/.venv/bin/python \
    && test -x /usr/bin/ffmpeg \
    && test -x /usr/bin/ffprobe \
    && test -r /opt/adrie/models/whisper-large-v3-turbo/model.bin \
    && test -r /opt/adrie/models/diarization/segmentation.onnx \
    && test -r /opt/adrie/models/diarization/embedding.onnx \
    && test -r /opt/adrie/models/faces/yunet.onnx \
    && test -r /opt/adrie/models/faces/arcface.onnx \
    && test -r /opt/adrie/models/cutout/vision_encoder.onnx \
    && test -r /opt/adrie/models/cutout/vision_encoder.onnx_data \
    && test -r /opt/adrie/models/cutout/prompt_encoder_mask_decoder.onnx \
    && test -r /opt/adrie/models/cutout/prompt_encoder_mask_decoder.onnx_data \
    && test -r /opt/adrie/models/cutout/people.onnx \
    && test -d /home/adrie/.cache/camoufox \
    && test -x "$YTDLP" \
    && test "$("$YTDLP" --version | sed -E 's/(^|\.)0+([0-9])/\1\2/g')" = "$(/opt/adrie/control-plane/.venv/bin/python -c 'import importlib.metadata as m; print(m.version("yt-dlp"))' | sed -E 's/(^|\.)0+([0-9])/\1\2/g')" \
    && /usr/bin/ffmpeg -version >/dev/null 2>&1 \
    && /usr/bin/ffprobe -version >/dev/null 2>&1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["/opt/adrie/control-plane/.venv/bin/python", "-m", "adrie_control_plane.worker"]
