"""In-memory WebSocket event bus for progressive analysis streaming.

Keyed by a ``progress_key`` (either the source URL for /analyze or a generated
``upload_...`` key for /analyze-upload). Each connected WebSocket subscribes a
queue; ``publish`` fans a JSON-serializable event out to every subscriber queue
(currently a single connected client per key).

Events emitted:
  - {"type": "progress", "progress": int, "currentStep": str, ...}
  - {"type": "audio_state", "state": "pending"|"running"|"done"|"error", ...}
  - {"type": "audio_result", "module": {...}}   # full audio module dict
  - {"type": "report", "report": {...}}         # completed (visual-first) report
"""
import asyncio
import json

_subscribers: dict[str, set[asyncio.Queue]] = {}


def subscribe(progress_key: str) -> tuple[asyncio.Queue, callable]:
    queue: asyncio.Queue = asyncio.Queue()
    subs = _subscribers.setdefault(progress_key, set())
    subs.add(queue)
    return queue, (lambda: unsubscribe(progress_key, queue))


def unsubscribe(progress_key: str, queue: asyncio.Queue) -> None:
    subs = _subscribers.get(progress_key)
    if subs:
        subs.discard(queue)
        if not subs:
            _subscribers.pop(progress_key, None)


def publish(progress_key: str, event: dict) -> None:
    subs = _subscribers.get(progress_key)
    if not subs:
        return
    payload = json.dumps(event, default=str)
    for queue in list(subs):
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(payload)
        except asyncio.QueueFull:
            pass


def has_subscribers(progress_key: str) -> bool:
    return bool(_subscribers.get(progress_key))
