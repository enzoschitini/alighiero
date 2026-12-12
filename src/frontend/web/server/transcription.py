"""Transcrição de áudio em texto para `POST /api/transcribe` (ditado do chat).

Teste (sem custo, cliente falso): `uv run python -m src.frontend.web.server.transcription`
Confere o texto devolvido, a passagem para o modelo de reserva e os erros 400/413/415/502/503;
esperado "transcription: ok".
"""

from __future__ import annotations

import logging
import os

from openai import OpenAI

TRANSCRIPTION_MODELS = ("groq:whisper-large-v3-turbo", "openai:gpt-transcribe")
MAX_AUDIO_BYTES = 10 * 1024 * 1024
PROVIDERS = {
    "openai": (None, "OPENAI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
}
EXTENSIONS = {
    "audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/x-m4a": "m4a",
    "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav",
}
TIMEOUT_SECONDS = 60
FAST_TIMEOUT_SECONDS = 15

logger = logging.getLogger(__name__)


class TranscriptionError(Exception):
    """Falha prevista da transcrição. Recebe a mensagem para a tela e o status HTTP."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


class Transcriber:
    """Converte áudio em texto. Recebe os modelos ("provedor:modelo") em ordem e, opcionalmente, clientes prontos."""

    def __init__(self, models: tuple[str, ...] = TRANSCRIPTION_MODELS, clients: dict | None = None) -> None:
        self.models = models
        self.clients = dict(clients or {})

    def transcribe(self, audio: bytes, content_type: str) -> str:
        """Devolve o texto falado em `audio` pelo primeiro modelo que responder; senão, `TranscriptionError`."""
        extension = self._extension(audio, content_type)
        attempted = False
        for position, spec in enumerate(self.models):
            provider, _, model = spec.partition(":")
            try:
                client = self._client(provider, last=position == len(self.models) - 1)
                if client is None:
                    continue
                attempted = True
                result = client.audio.transcriptions.create(model=model, file=(f"dictation.{extension}", audio))
                return (result.text or "").strip()
            except Exception:
                logger.warning("transcription failed with %s", spec, exc_info=True)
        if attempted:
            logger.error("no transcription model answered: %s", ", ".join(self.models))
            raise TranscriptionError("The audio could not be transcribed. Try again.", 502)
        logger.error("no transcription model is configured: %s", ", ".join(self.models))
        raise TranscriptionError("Transcription is not configured: check the API key.", 503)

    def _extension(self, audio: bytes, content_type: str) -> str:
        """Valida o áudio e devolve a extensão que o provedor usa para reconhecer o formato."""
        kind = (content_type or "").split(";")[0].strip().lower()
        if not audio:
            error = TranscriptionError("No audio was received.", 400)
        elif len(audio) > MAX_AUDIO_BYTES:
            error = TranscriptionError("The recording is too long.", 413)
        elif kind not in EXTENSIONS:
            error = TranscriptionError("This audio format is not supported.", 415)
        else:
            return EXTENSIONS[kind]
        logger.warning("audio refused (%s bytes, %r): %s", len(audio), kind, error.message)
        raise error

    def _client(self, provider: str, last: bool) -> object | None:
        """Cliente do provedor, criado no primeiro uso; `None` sem chave. Só o último modelo insiste em erros."""
        if provider not in self.clients:
            base_url, key_name = PROVIDERS.get(provider, (None, ""))
            key = os.environ.get(key_name)
            if not key:
                logger.warning("transcription provider %r has no API key", provider)
                return None
            try:
                self.clients[provider] = OpenAI(
                    api_key=key, base_url=base_url,
                    timeout=TIMEOUT_SECONDS if last else FAST_TIMEOUT_SECONDS, max_retries=2 if last else 0,
                )
            except Exception:
                logger.exception("transcription client for %r could not be created", provider)
                return None
        return self.clients[provider]


if __name__ == "__main__":
    from types import SimpleNamespace

    def fake(create):
        return SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=create)))

    def status_of(transcriber: Transcriber, audio: bytes, content_type: str) -> int:
        try:
            transcriber.transcribe(audio, content_type)
        except TranscriptionError as error:
            return error.status
        return 200

    def broken(**_):
        raise RuntimeError("rate limit")

    logging.disable(logging.CRITICAL)
    answer = fake(lambda **kw: SimpleNamespace(text=f" {kw['model']} {kw['file'][0]} "))
    models = ("groq:free", "openai:paid")
    echo = Transcriber(models, {"groq": answer, "openai": answer})
    assert echo.transcribe(b"x", "audio/webm;codecs=opus") == "free dictation.webm"
    assert echo.transcribe(b"x", "audio/mp4") == "free dictation.m4a"
    fallback = Transcriber(models, {"groq": fake(broken), "openai": answer})
    assert fallback.transcribe(b"x", "audio/webm") == "paid dictation.webm"
    assert status_of(echo, b"", "audio/webm") == 400
    assert status_of(echo, b"x" * (MAX_AUDIO_BYTES + 1), "audio/webm") == 413
    assert status_of(echo, b"x", "text/plain") == 415
    assert status_of(Transcriber(models, {"groq": fake(broken), "openai": fake(broken)}), b"x", "audio/webm") == 502
    assert status_of(Transcriber(("unknown:model",)), b"x", "audio/webm") == 503
    print("transcription: ok")
