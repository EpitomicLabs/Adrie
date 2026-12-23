"""Provider adapters record their calls against the current scope (spec 2026-10-20, 2.1)."""

import base64
from types import SimpleNamespace

import httpx

from adrie_control_plane import metering
from adrie_control_plane.metering import MeterScope
from adrie_control_plane.voice.adapters.elevenlabs import ElevenLabsVoice
from adrie_control_plane.voice.ports import VoiceRequest
from tests.test_metering import Sink
from tests.voice.test_elevenlabs import ALIGNMENT


async def test_an_agno_adapter_records_its_call_and_tokens(monkeypatch) -> None:
    from adrie_control_plane.footage.adapters.queries import AgnoQueryModel
    from adrie_control_plane.footage.queries import FootageQueryAnswer

    sink = Sink()
    metering.install(sink)

    class Agent:
        def __init__(self, **kwargs) -> None:
            pass

        async def arun(self, **kwargs):
            return SimpleNamespace(
                content=FootageQueryAnswer.model_construct(),
                metrics=SimpleNamespace(input_tokens=50, output_tokens=7),
            )

    monkeypatch.setattr("agno.agent.Agent", Agent)
    with metering.scoped(MeterScope("ws_a", workflow_id="wf_1")):
        await AgnoQueryModel("key", "qwen/q").read("prompt")
    assert [(e.workspace_id, e.key, e.quantity, e.unit) for e in sink.events] == [
        ("ws_a", "qwen/q", 1.0, "call"),
        ("ws_a", "qwen/q", 50.0, "token_in"),
        ("ws_a", "qwen/q", 7.0, "token_out"),
    ]


async def test_a_failed_agno_call_records_nothing(monkeypatch) -> None:
    from adrie_control_plane.footage.adapters.queries import AgnoQueryModel

    sink = Sink()
    metering.install(sink)

    class Agent:
        def __init__(self, **kwargs) -> None:
            pass

        async def arun(self, **kwargs):
            raise RuntimeError("provider down")

    monkeypatch.setattr("agno.agent.Agent", Agent)
    with metering.scoped(MeterScope("ws_a")):
        assert await AgnoQueryModel("key", "qwen/q").read("prompt") is None
    assert sink.events == []


async def test_elevenlabs_records_the_characters_it_was_asked_to_speak() -> None:
    sink = Sink()
    metering.install(sink)
    audio = base64.b64encode(b"MP3").decode()
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"audio_base64": audio, "alignment": ALIGNMENT})
    )
    with metering.scoped(MeterScope("ws_a")):
        await ElevenLabsVoice("k", transport=transport).synthesize(
            VoiceRequest(text="Halo, dunia!", voice_id="v")
        )
    assert [(e.key, e.quantity, e.unit) for e in sink.events] == [
        ("elevenlabs/eleven_v4", 1.0, "call"),
        ("elevenlabs/eleven_v4", 12.0, "character"),
    ]


async def test_an_agno_call_closes_the_http_client_it_used(monkeypatch) -> None:
    """Stage1, 2026-10-30: agno builds a new AsyncOpenAI per request; left to the SDK, its httpx
    client was closed by garbage collection on a Temporal workflow thread ("Task was destroyed
    but it is pending! AsyncClient.aclose()"). The adapter owns the client and closes it."""
    from adrie_control_plane.footage.adapters.queries import AgnoQueryModel
    from adrie_control_plane.footage.queries import FootageQueryAnswer

    metering.install(Sink())
    models = []

    class Agent:
        def __init__(self, **kwargs) -> None:
            models.append(kwargs["model"])

        async def arun(self, **kwargs):
            return SimpleNamespace(
                content=FootageQueryAnswer.model_construct(),
                metrics=SimpleNamespace(input_tokens=1, output_tokens=1),
            )

    monkeypatch.setattr("agno.agent.Agent", Agent)
    await AgnoQueryModel("key", "qwen/q").read("prompt")
    client = models[0].http_client
    assert isinstance(client, httpx.AsyncClient)
    assert client.is_closed


def test_every_agno_model_has_a_client_the_adapter_closes_and_limits() -> None:
    """The limits: on 2026-12-23 a looping model wrote 16,384 tokens for nine minutes."""
    from pathlib import Path

    import adrie_control_plane

    root = Path(adrie_control_plane.__file__).parent
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for call in text.split("OpenAILike(")[1:]:
            arguments = call.split(")", 1)[0]
            for needed in ("http_client=", "max_tokens="):
                assert needed in arguments, f"{path.name} builds OpenAILike without {needed}"
            assert "asyncio.timeout(" in text, f"{path.name} has no limit on the whole call"
