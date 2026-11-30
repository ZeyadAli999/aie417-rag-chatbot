"""Sample process RSS and device-wide NVIDIA memory during local diagnostics."""
import re
import subprocess
from threading import Event, Thread


def gpu_used_mib():
    try:
        output = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
            text=True, timeout=3, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        return sum(map(int, output.split()))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class MemorySampling:
    def __enter__(self):
        import psutil
        self.parent = psutil.Process()
        self.errors = (psutil.NoSuchProcess, psutil.AccessDenied)
        self.finished = Event()
        self.gpu_start = gpu_used_mib()
        self.gpu_peak = self.gpu_start
        self.rss_peak = self.child_peak = 0
        self.thread = Thread(target=self.sample, daemon=True)
        self.thread.start()
        return self

    def sample(self):
        while not self.finished.is_set():
            try:
                children = sum(child.memory_info().rss for child in self.parent.children()
                               if child.name().lower().startswith('llama-server'))
                self.child_peak = max(self.child_peak, children)
                self.rss_peak = max(self.rss_peak, children + self.parent.memory_info().rss)
            except self.errors:
                pass
            used = gpu_used_mib() if self.gpu_start is not None else None
            if used is not None:
                self.gpu_peak = max(self.gpu_peak, used)
            self.finished.wait(0.5)

    def __exit__(self, *exc):
        self.finished.set()
        self.thread.join()

    def stats(self, server_log=''):
        allocations = [
            {'kind': kind.lower(), 'memory': memory.strip(), 'mib': float(mib)}
            for memory, kind, mib in re.findall(r'([A-Za-z0-9_]+)\s+(model|KV|compute) buffer size\s*=\s*([\d.]+) MiB', server_log, re.I)
        ]
        return {'peak_process_plus_server_rss_mib': round(self.rss_peak / 2**20, 2),
                'peak_server_rss_mib': round(self.child_peak / 2**20, 2),
                'device_used_at_start_mib': self.gpu_start, 'peak_device_used_mib': self.gpu_peak,
                'device_peak_delta_mib': self.gpu_peak - self.gpu_start if self.gpu_start is not None else None,
                'backend_reported_buffers': allocations, 'sampling_interval_seconds': 0.5}
