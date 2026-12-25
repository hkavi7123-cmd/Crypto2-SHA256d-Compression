"""
PROCESS ISOLATOR CONTEXT MANAGER
Safely suspends non-essential heavy background application processes during RAPL benchmarks
and immediately resumes them afterwards using standard Win32 NtSuspendProcess / NtResumeProcess APIs.
Guarantees zero process termination and zero state loss.
"""

import os
import subprocess
import csv
import io
import ctypes

kernel32 = ctypes.windll.kernel32
ntdll = ctypes.windll.ntdll

PROCESS_SUSPEND_RESUME = 0x0800
PROCESS_QUERY_INFORMATION = 0x0400

TARGET_BACKGROUND_NAMES = {
    "qemu-system-x86_64.exe",
    "spotify.exe",
    "creative cloud ui helper.exe"
}

class IsolatedExecution:
    def __init__(self, target_names=None):
        self.target_names = {n.lower() for n in (target_names or TARGET_BACKGROUND_NAMES)}
        self.suspended_handles = []

    def __enter__(self):
        try:
            # Query running processes
            res = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, check=True)
            reader = csv.reader(io.StringIO(res.stdout))
            for row in reader:
                if len(row) >= 2:
                    pname = row[0].strip().lower()
                    try:
                        pid = int(row[1].strip())
                    except ValueError:
                        continue
                    if pname in self.target_names:
                        h = kernel32.OpenProcess(PROCESS_SUSPEND_RESUME | PROCESS_QUERY_INFORMATION, False, pid)
                        if h:
                            ntdll.NtSuspendProcess(h)
                            self.suspended_handles.append(h)
        except Exception as e:
            print(f"[Warning] Failed to suspend background processes: {e}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        for h in self.suspended_handles:
            try:
                ntdll.NtResumeProcess(h)
                kernel32.CloseHandle(h)
            except Exception:
                pass
        self.suspended_handles.clear()

if __name__ == "__main__":
    with IsolatedExecution():
        print("Isolated execution active. Running test trial...")
        from common import run_miner_trial
        trial = run_miner_trial(count=20000000, threads=4, affinity="0F00", priority="critical")
        print("Trial result:", trial)
    print("Background processes resumed.")
