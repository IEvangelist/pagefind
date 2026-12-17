"""Time one Pagefind service AddDir call without building or writing an index."""

import base64
import json
import subprocess
import sys
import time


def request(process, message_id, expected, **payload):
    message = json.dumps({"message_id": message_id, "payload": payload})
    process.stdin.write(base64.b64encode(message.encode()) + b",")
    process.stdin.flush()
    response = bytearray()
    while (byte := process.stdout.read(1)) != b",":
        if not byte:
            raise RuntimeError(f"Pagefind exited before replying to {payload['type']}")
        response.extend(byte)
    message = json.loads(base64.b64decode(response))
    if message["message_id"] != message_id or message["payload"]["type"] != expected:
        raise RuntimeError(f"Unexpected Pagefind response: {message}")
    return message["payload"]


corpus, *command = sys.argv[1:]
with subprocess.Popen(
    [*command, "--service"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
) as process:
    try:
        index = request(process, 1, "NewIndex", type="NewIndex")
        started = time.perf_counter()
        result = request(
            process, 2, "IndexedDir", type="AddDir", index_id=index["index_id"], path=corpus
        )
        elapsed = time.perf_counter() - started
        if result["page_count"] <= 0:
            raise RuntimeError(f"Pagefind processed no pages in {corpus}")
    finally:
        process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError(f"Pagefind exited with code {process.returncode}")
    print(f"{elapsed:.6f},{result['page_count']}")
