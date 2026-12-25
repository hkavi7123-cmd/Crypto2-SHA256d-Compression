"""Stage 27 Controller: System Power Isolation, Processor Control, and Harness Execution.

Manages platform states, power isolation levels, processor throttling, batch sizes,
and safe execution with guaranteed state restoration.
"""

import sys
import os
import subprocess
import json
import time
import ctypes
from typing import Dict, Any, Optional, List

kernel32 = ctypes.windll.kernel32
ntdll = ctypes.windll.ntdll
user32 = ctypes.windll.user32

PROCESS_SUSPEND_RESUME = 0x0800
PROCESS_QUERY_INFORMATION = 0x0400

TARGET_BACKGROUND_APPS = {
    "qemu-system-x86_64.exe",
    "spotify.exe",
    "creative cloud ui helper.exe",
    "discord.exe",
    "steam.exe",
    "epicgameslauncher.exe",
    "onedrive.exe"
}

ROOT_DIR = os.path.abspath(".")
STAGE27_DIR = os.path.join(ROOT_DIR, "research", "stage27_100x")
HARNESS_EXE = os.path.join(STAGE27_DIR, "stage27_harness.exe")


class SystemPowerIsolationManager:
    """Safely applies and restores system power isolation levels."""

    def __init__(self):
        self.initial_brightness: Optional[int] = None
        self.suspended_pids: List[int] = []
        self.suspended_handles: List[int] = []
        self.throttling_set: bool = False
        self._query_initial_brightness()

    def _query_initial_brightness(self):
        try:
            cmd = ["powershell", "-NoProfile", "-Command", "(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightness).CurrentBrightness"]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if res.returncode == 0 and res.stdout.strip():
                self.initial_brightness = int(res.stdout.strip())
        except Exception:
            self.initial_brightness = 79

    def set_brightness(self, level: int):
        try:
            cmd = ["powershell", "-NoProfile", "-Command", f"(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {level})"]
            subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        except Exception as e:
            print(f"[Warning] Failed to set brightness: {e}")

    def restore_brightness(self):
        if self.initial_brightness is not None:
            self.set_brightness(self.initial_brightness)

    def suspend_background_processes(self):
        try:
            import csv
            import io
            res = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, check=True)
            reader = csv.reader(io.StringIO(res.stdout))
            for row in reader:
                if len(row) >= 2:
                    pname = row[0].strip().lower()
                    try:
                        pid = int(row[1].strip())
                    except ValueError:
                        continue
                    if pname in TARGET_BACKGROUND_APPS and pid not in self.suspended_pids:
                        h = kernel32.OpenProcess(PROCESS_SUSPEND_RESUME | PROCESS_QUERY_INFORMATION, False, pid)
                        if h:
                            ntdll.NtSuspendProcess(h)
                            self.suspended_handles.append(h)
                            self.suspended_pids.append(pid)
        except Exception as e:
            print(f"[Warning] Failed to suspend background apps: {e}")

    def resume_background_processes(self):
        for h in self.suspended_handles:
            try:
                ntdll.NtResumeProcess(h)
                kernel32.CloseHandle(h)
            except Exception:
                pass
        self.suspended_handles.clear()
        self.suspended_pids.clear()

    def turn_display_off(self):
        # HWND_BROADCAST = 0xFFFF, WM_SYSCOMMAND = 0x0112, SC_MONITORPOWER = 0xF170, 2 = Power Off
        try:
            user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
        except Exception:
            pass

    def wake_display(self):
        try:
            # Send mouse move event to wake monitor
            user32.mouse_event(1, 0, 1, 0, 0)
            user32.SendMessageW(0xFFFF, 0x0112, 0xF170, -1)
        except Exception:
            pass

    def set_throttle(self, percent: int):
        try:
            cmd = f"powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX {percent}"
            subprocess.run(cmd, shell=True, check=True, capture_output=True)
            subprocess.run("powercfg /setactive SCHEME_CURRENT", shell=True, check=True, capture_output=True)
            self.throttling_set = True
        except Exception as e:
            print(f"[Warning] Failed to set throttle: {e}")

    def restore_throttle(self):
        if self.throttling_set:
            try:
                subprocess.run("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 100", shell=True, check=True, capture_output=True)
                subprocess.run("powercfg /setactive SCHEME_CURRENT", shell=True, check=True, capture_output=True)
                self.throttling_set = False
            except Exception:
                pass

    def restore_all(self):
        self.restore_brightness()
        self.wake_display()
        self.resume_background_processes()
        self.restore_throttle()


def run_harness_trial(
    kernel: str = "variant_b",
    threads: int = 4,
    affinity: str = "0F00",
    count: int = 15000000,
    batch_size: int = 0,
    priority: str = "critical",
    out_json: Optional[str] = None
) -> Dict[str, Any]:
    """Executes stage27_harness.exe and returns parsed JSON results."""
    tmp_json = out_json or os.path.join(STAGE27_DIR, "_tmp_trial.json")
    cmd = [
        HARNESS_EXE,
        "--kernel", kernel,
        "--threads", str(threads),
        "--affinity", affinity,
        "--count", str(count),
        "--batch-size", str(batch_size),
        "--priority", priority,
        "--json", tmp_json,
        "--quiet"
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    with open(tmp_json, "r") as f:
        data = json.load(f)
    if out_json is None and os.path.exists(tmp_json):
        try:
            os.remove(tmp_json)
        except OSError:
            pass
    return data
