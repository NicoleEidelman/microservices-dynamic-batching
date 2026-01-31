import time
import asyncio
from common.settings import settings

def choose_mode(queue_len: int) -> tuple[int, int]:
    """
    Dynamically choose batch size and window based on queue depth.
    
    Returns: (max_batch_size, window_ms)
    """
    if queue_len > settings.high_load_threshold:
        return settings.high_max_batch, settings.high_window_ms
    return settings.low_max_batch, settings.low_window_ms

async def collect_batch(first_msg: dict, pop_fn, queue_len: int) -> list[dict]:
    """
    Collect messages into a batch within a time window.
    
    Args:
        first_msg: The first message (already popped)
        pop_fn: Async function to pop next message
        queue_len: Current queue length
        
    Returns:
        List of messages in the batch
    """
    max_batch, window_ms = choose_mode(queue_len)
    deadline = time.monotonic() + (window_ms / 1000.0)

    batch = [first_msg]
    
    while len(batch) < max_batch and time.monotonic() < deadline:
        nxt = await pop_fn()
        if not nxt:
            await asyncio.sleep(0.001)
            continue
        batch.append(nxt)
    
    return batch