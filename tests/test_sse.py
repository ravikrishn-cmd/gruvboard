import json

from backend.utils.sse import EventBus


async def test_slow_subscriber_keeps_newest_events():
    bus = EventBus()
    queue = bus.subscribe()
    for i in range(150):
        bus.publish("tick", {"n": i})
    assert bus.subscriber_count == 1
    received = [json.loads(queue.get_nowait()["data"])["n"] for _ in range(queue.qsize())]
    assert received == list(range(50, 150))
