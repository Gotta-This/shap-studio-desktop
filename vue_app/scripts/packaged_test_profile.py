"""Allow finished Windows workers to release logs before removing test profiles."""
from contextlib import contextmanager
import tempfile
import time


@contextmanager
def temporary_profile():
    directory = tempfile.TemporaryDirectory(prefix='dbq-v3-packaged-')
    try:
        yield directory.name
    finally:
        # A persisted 'done' status precedes the frozen worker's process exit.
        # Windows may still hold worker.log while that process shuts down.
        for attempt in range(51):
            try:
                directory.cleanup()
                break
            except PermissionError as error:
                if getattr(error, 'winerror', None) not in (32, 33) or attempt == 50:
                    raise
                time.sleep(.2)
