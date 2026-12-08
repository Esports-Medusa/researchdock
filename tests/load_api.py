"""Test-only ASGI tracing around the real application, preserving routing/auth."""
from datetime import datetime, timezone
import json
import re
import time
from uuid import uuid4
from api.main import create_app as real_app


def trace(**fields):
    print(json.dumps(dict(load_trace=True, at=datetime.now(timezone.utc).isoformat(), **fields)), flush=True)


def create_app():
    app = real_app()

    async def traced(scope, receive, send):
        if scope['type'] != 'http':
            return await app(scope, receive, send)
        supplied = next((v.decode('ascii', errors='replace') for k,v in scope['headers']
                         if k.lower() == b'x-researchdock-trace'), '')
        identity = supplied if re.fullmatch(r'[a-zA-Z0-9:-]{1,160}', supplied) else uuid4().hex
        fields = dict(trace_id=identity, method=scope['method'], route=scope['path'][:512],
                      client_port=scope.get('client', (None, None))[1])
        start = time.monotonic()
        trace(event='request_start', **fields)
        status = None
        parts = []

        async def observed_send(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
            elif message['type'] == 'http.response.body' and sum(map(len, parts)) < 4096:
                parts.append(message.get('body', b''))
            metadata = dict(message_type=message['type'])
            if message['type'] == 'http.response.body':
                metadata.update(body_bytes=len(message.get('body', b'')),
                                more_body=message.get('more_body', False))
            trace(event='response_send_start', **metadata, **fields)
            try:
                await send(message)
            except Exception as exc:
                trace(event='response_send_exception', exception_type=type(exc).__name__,
                      **metadata, **fields)
                raise
            trace(event='response_send_returned', **metadata, **fields)

        async def observed_receive():
            message = await receive()
            if message['type'] == 'http.disconnect':
                trace(event='request_disconnect', **fields)
            return message

        try:
            # A returned ASGI send is not proof of delivery to the client.
            await app(scope, observed_receive, observed_send)
        except Exception as exc:
            trace(event='request_exception', exception_type=type(exc).__name__, **fields)
            raise
        else:
            safe = {}
            try:
                value = json.loads(b''.join(parts))
                if isinstance(value, dict):
                    safe = {k:value[k] for k in ('id','job_id','attempt_id','status') if k in value}
            except (ValueError, UnicodeError):
                pass
            trace(event='request_end', http_status=status, duration_s=time.monotonic()-start,
                  response_identifiers=safe, **fields)
    return traced
