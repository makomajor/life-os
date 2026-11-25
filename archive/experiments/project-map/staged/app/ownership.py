"""A shared advisory lease for both launchers, independent of the HTTP port."""
import fcntl
from pathlib import Path


class DatabaseLease:
    def __init__(self, database):
        self.path = Path(str(Path(database).resolve()) + ".lifeos.lock")
        self.file = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = self.path.open("a+")
        try:
            fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file.close()
            self.file = None
            raise RuntimeError("Diese Life-OS-Datenbank ist bereits geöffnet. / База уже открыта другим сервером.") from None
        return self

    def release(self):
        if self.file:
            self.file.close()
            self.file = None

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *args):
        self.release()
