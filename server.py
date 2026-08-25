#!/usr/bin/env python3
"""MCP server that extracts YouTube transcripts as plain text for LLMs.

Exposes a single tool, ``get_transcript``, that takes any YouTube URL and
returns the full transcript as one continuous block of text.

The ``youtube-transcript-api`` package changed its public API in 1.0: the old
classmethods (``get_transcript`` / ``list_transcripts``) became instance
methods (``fetch`` / ``list``). Every strategy below is tried in order so the
server works on both generations of the library.
"""

from __future__ import annotations

import re
from typing import Any, Iterable
from urllib.parse import parse_qs, urlparse

try:  # SDK oficial `mcp` (>=1.3)
    from mcp.server.fastmcp import FastMCP
except ImportError:  # paquete standalone `fastmcp`
    from fastmcp import FastMCP  # type: ignore[no-redef]

from youtube_transcript_api import YouTubeTranscriptApi

mcp = FastMCP("youtube-transcript")

# Preferred languages, in order. Spanish first, English as the usual fallback.
LANGUAGES = ["es", "es-419", "es-ES", "en", "en-US", "en-GB"]

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(url: str) -> str | None:
    """Return the 11-character video id found in *url*, or ``None``.

    Handles watch URLs, ``youtu.be`` short links, ``/shorts/``, ``/embed/``,
    ``/live/``, ``/v/``, and a bare id pasted on its own.
    """
    url = (url or "").strip()
    if not url:
        return None

    if _ID_RE.match(url):
        return url

    if "//" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    host = parsed.netloc.lower().removeprefix("www.").removeprefix("m.")
    path = parsed.path

    if host in {"youtu.be"}:
        candidate = path.lstrip("/").split("/")[0]
        return candidate if _ID_RE.match(candidate) else None

    if "youtube.com" not in host and "youtube-nocookie.com" not in host:
        return None

    query_id = parse_qs(parsed.query).get("v", [None])[0]
    if query_id and _ID_RE.match(query_id):
        return query_id

    segments = [segment for segment in path.split("/") if segment]
    for index, segment in enumerate(segments):
        if segment in {"shorts", "embed", "live", "v"} and index + 1 < len(segments):
            candidate = segments[index + 1]
            if _ID_RE.match(candidate):
                return candidate

    # Last resort: any 11-char token that looks like an id.
    for segment in reversed(segments):
        if _ID_RE.match(segment):
            return segment
    return None


def _to_text(snippets: Iterable[Any]) -> str:
    """Flatten transcript snippets (dicts or objects) into continuous text."""
    parts: list[str] = []
    for snippet in snippets:
        text = snippet.get("text") if isinstance(snippet, dict) else getattr(snippet, "text", "")
        text = (text or "").replace("\n", " ").strip()
        if text and text not in {"[Music]", "[Música]", "[Applause]", "[Aplausos]"}:
            parts.append(text)
    return re.sub(r"\s{2,}", " ", " ".join(parts)).strip()


def _fetch_transcript(video_id: str) -> str:
    """Try every known strategy to obtain a transcript. Raises on total failure."""
    errors: list[str] = []

    # 1. Direct API, manually created or default transcript in es/en.
    try:
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            return _to_text(YouTubeTranscriptApi.get_transcript(video_id, languages=LANGUAGES))
    except Exception as exc:  # noqa: BLE001 - se degrada a la siguiente estrategia
        errors.append(f"transcripcion directa: {exc}")

    # 2. Auto-generated (AI) subtitles, in any available language.
    try:
        if hasattr(YouTubeTranscriptApi, "list_transcripts"):
            listing = YouTubeTranscriptApi.list_transcripts(video_id)
            try:
                return _to_text(listing.find_generated_transcript(LANGUAGES).fetch())
            except Exception:  # noqa: BLE001 - probar cualquier idioma disponible
                for transcript in listing:
                    try:
                        return _to_text(transcript.fetch())
                    except Exception as exc:  # noqa: BLE001
                        errors.append(f"pista {transcript.language_code}: {exc}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"subtitulos generados: {exc}")

    # 3. Modern API (>=1.0): instantiate the class and use the instance methods.
    try:
        api = YouTubeTranscriptApi()
        try:
            return _to_text(api.fetch(video_id, languages=LANGUAGES))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"instancia fetch: {exc}")
            listing = api.list(video_id)
            try:
                return _to_text(listing.find_generated_transcript(LANGUAGES).fetch())
            except Exception:  # noqa: BLE001
                for transcript in listing:
                    try:
                        return _to_text(transcript.fetch())
                    except Exception as inner:  # noqa: BLE001
                        errors.append(f"instancia {transcript.language_code}: {inner}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"instancia: {exc}")

    raise RuntimeError("; ".join(errors) or "no se encontro ninguna transcripcion")


@mcp.tool()
def get_transcript(url: str) -> str:
    """Get the full transcript of a YouTube video as plain text.

    Args:
        url: Any YouTube URL (watch, youtu.be, shorts, embed, live) or a bare
             11-character video id.

    Returns:
        The transcript as one continuous block of text, ready to be read.
    """
    video_id = extract_video_id(url)
    if not video_id:
        return f"Error: no pude extraer un ID de video de esa URL ({url!r})."

    try:
        text = _fetch_transcript(video_id)
    except Exception as exc:  # noqa: BLE001 - el error se le reporta al modelo
        return (
            f"Error: no hay transcripcion disponible para el video {video_id}. "
            f"Detalle: {exc}"
        )

    if not text:
        return f"Error: la transcripcion del video {video_id} vino vacia."

    return f"Transcripcion de https://www.youtube.com/watch?v={video_id}\n\n{text}"


if __name__ == "__main__":
    mcp.run()
