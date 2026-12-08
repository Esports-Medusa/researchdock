"""Bounded regular-file snapshots through no-follow directory descriptors (POSIX)."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
from uuid import UUID, uuid4

LOG_LIMIT = 65536
LOG_RECORD_LIMIT = LOG_LIMIT * 6 + 2048
ARTIFACT_LIMIT = 8 * 1024 * 1024


@contextmanager
def directory(path, create=False):
    path = Path(path)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('absolute configured storage root required')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            if create:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def attempt_path(config, job, attempt, logs=False):
    # UUIDs come from database records, never request path fragments.
    root = config['artifacts'] + ('-logs' if logs else '')
    return Path(root) / str(UUID(str(job))) / str(UUID(str(attempt)))


def read_file(fd, name, limit):
    if '/' in name or name in ('.', '..'):
        raise ValueError('invalid fixed filename')
    handle = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(handle, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
            raise ValueError('ordinary bounded file required')
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError('file exceeds limit')
        return data


def snapshot(path, names, limit):
    with directory(path) as fd:
        if set(os.listdir(fd)) != set(names):
            raise ValueError('missing or residual files')
        return {name: read_file(fd, name, limit) for name in names}


def publish_log(config, attempt, text, complete=True, truncated=False):
    for secret in (config.get('token'), attempt.get('token')):
        if secret:
            text = text.replace(secret, '<redacted>')
    text = text.replace(str(Path(__file__).resolve().parents[1]), '<REPO>').replace(str(Path.home()), '<HOME>')
    raw = text.encode('utf-8', errors='replace')
    truncated = truncated or len(raw) > LOG_LIMIT
    record = dict(version=1, job_id=attempt['job_id'], attempt_id=attempt['id'],
                  complete=complete and not truncated, truncated=truncated,
                  text=raw[:LOG_LIMIT].decode('utf-8', errors='ignore'))
    with directory(attempt_path(config, attempt['job_id'], attempt['id'], logs=True), create=True) as fd:
        temporary = '.log-' + uuid4().hex
        handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
        try:
            with os.fdopen(handle, 'w') as stream:
                json.dump(record, stream)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, 'execution.json', src_dir_fd=fd, dst_dir_fd=fd)
        finally:
            try:
                os.unlink(temporary, dir_fd=fd)
            except FileNotFoundError:
                pass
