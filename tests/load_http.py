"""Whitelisted HTTP diagnostics; never log headers, request bodies or credentials."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import traceback
from urllib.request import urlopen
from urllib.parse import urlsplit
from uuid import uuid4


def emit(path, value):
    with Path(path).open('a') as handle:
        handle.write(json.dumps(value, separators=(',', ':')) + '\n')


@contextmanager
def traced_open(request, timeout, path, correlation):
    trace = uuid4().hex
    request.add_header('X-ResearchDock-Trace', trace)
    start = time.monotonic()
    common = dict(trace_id=trace, method=request.get_method(), route=urlsplit(request.full_url).path,
                  correlation=correlation)
    emit(path, dict(common, event='start', at=datetime.now(timezone.utc).isoformat()))
    try:
        with urlopen(request, timeout=timeout) as response:
            status = response.status
            yield response
    except Exception as exc:
        hidden = [(request.get_header('Authorization') or '').partition(' ')[2]]
        try:
            hidden.append(json.loads(request.data or b'{}').get('token', ''))
        except (ValueError, AttributeError):
            pass
        def redact(value):
            value = value.replace(str(Path(__file__).resolve().parents[1]), '<REPO>').replace(str(Path.home()), '<HOME>')
            for secret in hidden:
                if secret:
                    value = value.replace(secret, '<redacted>')
            return value
        emit(path, dict(common, event='error', at=datetime.now(timezone.utc).isoformat(),
                        duration_s=time.monotonic()-start, exception_type=type(exc).__name__,
                        exception_message=redact(str(exc)), traceback=redact(traceback.format_exc()),
                        http_status=getattr(exc, 'code', None)))
        raise
    else:
        emit(path, dict(common, event='end', at=datetime.now(timezone.utc).isoformat(),
                        duration_s=time.monotonic()-start, http_status=status))
