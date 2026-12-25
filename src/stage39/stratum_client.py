"""STAGE 39: Stratum V1 Asynchronous Protocol Client for Bitcoin Mainnet Pools.

Implements the official Bitcoin Stratum V1 mining pool protocol:
- TCP / TLS socket connection with non-blocking I/O
- Line-delimited JSON-RPC message framing
- Method dispatch:
    * mining.subscribe -> extracts extranonce1, extranonce2_size
    * mining.authorize -> verifies worker authentication
    * mining.set_difficulty -> updates current share target
    * mining.notify -> parses new jobs, handles clean_jobs flag
    * mining.submit -> submits candidate shares and tracks responses
- Automatic reconnection and error handling
"""

import json
import socket
import ssl
import time
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Tuple, Callable

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

try:
    from .block_header_builder import (
        build_coinbase,
        build_merkle_root,
        build_header76,
        difficulty_to_target,
        DIFF1_TARGET
    )
except ImportError:
    from block_header_builder import (
        build_coinbase,
        build_merkle_root,
        build_header76,
        difficulty_to_target,
        DIFF1_TARGET
    )

logger = logging.getLogger("stage39.stratum")


@dataclass
class StratumJob:
    job_id: str
    prevhash_stratum: str
    coinb1_hex: str
    coinb2_hex: str
    merkle_branch: List[str]
    version_hex: str
    nbits_hex: str
    ntime_hex: str
    clean_jobs: bool
    difficulty: float
    target_int: int
    received_time: float = field(default_factory=time.time)
    header76: Optional[bytes] = None
    extranonce2_hex: str = ""

    def build_header(self, extranonce1_hex: str, extranonce2_hex: str) -> bytes:
        """Constructs the exact 76-byte header template for this job and extranonce."""
        self.extranonce2_hex = extranonce2_hex
        coinbase = build_coinbase(self.coinb1_hex, extranonce1_hex, extranonce2_hex, self.coinb2_hex)
        merkle_root = build_merkle_root(coinbase, self.merkle_branch)
        self.header76 = build_header76(
            self.version_hex,
            self.prevhash_stratum,
            merkle_root,
            self.ntime_hex,
            self.nbits_hex
        )
        return self.header76


class StratumClient:
    """Production Stratum V1 network client."""

    def __init__(
        self,
        hostname: str,
        port: int,
        worker_login: str,
        password: str = "x",
        tls_enabled: bool = False,
        timeout: float = 10.0
    ):
        self.hostname = hostname
        self.port = port
        self.worker_login = worker_login
        self.password = password
        self.tls_enabled = tls_enabled
        self.timeout = timeout

        self.sock: Optional[socket.socket] = None
        self._rx_buffer = ""
        self.msg_id = 0

        # Protocol state
        self.subscribed = False
        self.authorized = False
        self.extranonce1 = ""
        self.extranonce2_size = 4
        self.current_difficulty = 1.0
        self.current_target_int = DIFF1_TARGET

        # Current active job
        self.current_job: Optional[StratumJob] = None
        self.job_abort_flag = False

        # Share accounting
        self.pending_submits: Dict[int, Dict[str, Any]] = {}
        self.shares_submitted = 0
        self.shares_accepted = 0
        self.shares_rejected = 0
        self.shares_stale = 0
        self.shares_duplicate = 0

        # Callbacks and logging
        self.raw_log_path: Optional[str] = None
        self.on_new_job_callback: Optional[Callable[[StratumJob], None]] = None
        self.on_share_response_callback: Optional[Callable[[int, bool, Any], None]] = None

    def connect(self) -> bool:
        """Establishes connection to the mining pool."""
        try:
            raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            raw_sock.settimeout(self.timeout)

            if self.tls_enabled:
                context = ssl.create_default_context()
                self.sock = context.wrap_socket(raw_sock, server_hostname=self.hostname)
            else:
                self.sock = raw_sock

            self.sock.connect((self.hostname, self.port))
            self.sock.setblocking(False)
            self._rx_buffer = ""
            logger.info("Connected to pool %s:%d (TLS=%s)", self.hostname, self.port, self.tls_enabled)
            return True
        except Exception as e:
            logger.error("Connection failed to %s:%d: %s", self.hostname, self.port, e)
            self.disconnect()
            return False

    def disconnect(self):
        """Closes connection."""
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        self.subscribed = False
        self.authorized = False

    def is_connected(self) -> bool:
        return self.sock is not None

    def send_json(self, msg: Dict[str, Any]) -> bool:
        """Sends a JSON-RPC message terminated with newline."""
        if not self.sock:
            return False
        try:
            line = json.dumps(msg) + "\n"
            self.sock.sendall(line.encode("utf-8"))
            if self.raw_log_path:
                try:
                    with open(self.raw_log_path, "a", encoding="utf-8") as rf:
                        rf.write(json.dumps({"ts": time.time(), "dir": "TX", "data": msg}) + "\n")
                except Exception:
                    pass
            return True
        except Exception as e:
            logger.error("Send error: %s", e)
            self.disconnect()
            return False

    def suggest_difficulty(self, difficulty: float) -> bool:
        """Sends mining.suggest_difficulty to request a lower share difficulty."""
        self.msg_id += 1
        req = {
            "id": self.msg_id,
            "method": "mining.suggest_difficulty",
            "params": [difficulty]
        }
        logger.info("Requesting pool difficulty %.4f via mining.suggest_difficulty", difficulty)
        return self.send_json(req)

    def subscribe(self) -> bool:
        """Sends mining.subscribe."""
        self.msg_id += 1
        req = {
            "id": self.msg_id,
            "method": "mining.subscribe",
            "params": ["compressed_sha256d/1.0.0"]
        }
        return self.send_json(req)

    def authorize(self) -> bool:
        """Sends mining.authorize."""
        self.msg_id += 1
        req = {
            "id": self.msg_id,
            "method": "mining.authorize",
            "params": [self.worker_login, self.password]
        }
        return self.send_json(req)

    def submit_share(self, job_id: str, extranonce2_hex: str, ntime_hex: str, nonce_hex: str) -> int:
        """Submits a candidate share via mining.submit."""
        self.msg_id += 1
        req_id = self.msg_id
        req = {
            "id": req_id,
            "method": "mining.submit",
            "params": [
                self.worker_login,
                job_id,
                extranonce2_hex,
                ntime_hex,
                nonce_hex
            ]
        }
        self.pending_submits[req_id] = {
            "job_id": job_id,
            "nonce_hex": nonce_hex,
            "timestamp": time.time()
        }
        self.shares_submitted += 1
        self.send_json(req)
        logger.info("Submitted share #%d for job %s (nonce 0x%s)", self.shares_submitted, job_id, nonce_hex)
        return req_id

    def poll_messages(self, timeout_sec: float = 0.05) -> List[Dict[str, Any]]:
        """Reads and parses incoming JSON-RPC messages non-blockingly."""
        if not self.sock:
            return []

        messages = []
        try:
            chunk = self.sock.recv(16384)
            if not chunk:
                logger.warning("Pool closed connection")
                self.disconnect()
                return []
            self._rx_buffer += chunk.decode("utf-8", errors="replace")
        except (BlockingIOError, socket.timeout):
            pass
        except Exception as e:
            logger.error("Socket recv error: %s", e)
            self.disconnect()
            return []

        while "\n" in self._rx_buffer:
            line, self._rx_buffer = self._rx_buffer.split("\n", 1)
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                messages.append(msg)
                if self.raw_log_path:
                    try:
                        with open(self.raw_log_path, "a", encoding="utf-8") as rf:
                            rf.write(json.dumps({"ts": time.time(), "dir": "RX", "data": msg}) + "\n")
                    except Exception:
                        pass
                self._dispatch_message(msg)
            except Exception as e:
                logger.warning("Failed to parse JSON-RPC line '%s': %s", line, e)

        return messages

    def _dispatch_message(self, msg: Dict[str, Any]):
        """Internal dispatch of parsed Stratum message."""
        method = msg.get("method")
        msg_id = msg.get("id")

        # 1. Server notifications (mining.set_difficulty, mining.notify)
        if method == "mining.set_difficulty":
            params = msg.get("params", [1.0])
            if params:
                self.current_difficulty = float(params[0])
                self.current_target_int = difficulty_to_target(self.current_difficulty)
                logger.info("Pool set difficulty to %.4f (target 0x%064x)", self.current_difficulty, self.current_target_int)

        elif method == "mining.notify":
            params = msg.get("params", [])
            if len(params) >= 9:
                job = StratumJob(
                    job_id=str(params[0]),
                    prevhash_stratum=str(params[1]),
                    coinb1_hex=str(params[2]),
                    coinb2_hex=str(params[3]),
                    merkle_branch=list(params[4]),
                    version_hex=str(params[5]),
                    nbits_hex=str(params[6]),
                    ntime_hex=str(params[7]),
                    clean_jobs=bool(params[8]),
                    difficulty=self.current_difficulty,
                    target_int=self.current_target_int
                )
                if job.clean_jobs:
                    self.job_abort_flag = True
                    logger.info("New clean job %s received — aborting stale work", job.job_id)
                else:
                    logger.info("New non-clean job %s received", job.job_id)

                self.current_job = job
                if self.on_new_job_callback:
                    self.on_new_job_callback(job)

        # 2. Server responses to client requests
        elif msg_id is not None:
            # Subscribe response
            if not self.subscribed and msg.get("result") is not None:
                res = msg["result"]
                if isinstance(res, list) and len(res) >= 3:
                    self.extranonce1 = str(res[1])
                    self.extranonce2_size = int(res[2])
                    self.subscribed = True
                    logger.info("Subscribed: extranonce1=%s, extranonce2_size=%d", self.extranonce1, self.extranonce2_size)

            # Authorize response
            elif self.subscribed and not self.authorized:
                if msg.get("result") is True:
                    self.authorized = True
                    logger.info("Authorized worker: %s", self.worker_login)
                else:
                    err = msg.get("error")
                    logger.error("Authentication failed for worker %s: %s", self.worker_login, err)

            # Share submission response
            elif msg_id in self.pending_submits:
                req_info = self.pending_submits.pop(msg_id)
                res = msg.get("result")
                err = msg.get("error")

                if res is True:
                    self.shares_accepted += 1
                    logger.info(">>> SHARE ACCEPTED! (Job %s, Total Accepted: %d) <<<", req_info["job_id"], self.shares_accepted)
                else:
                    self.shares_rejected += 1
                    err_msg = str(err)
                    if "stale" in err_msg.lower():
                        self.shares_stale += 1
                    elif "duplicate" in err_msg.lower():
                        self.shares_duplicate += 1
                    logger.warning("Share rejected: %s (Job %s)", err_msg, req_info["job_id"])

                if self.on_share_response_callback:
                    try:
                        self.on_share_response_callback(msg_id, res is True, err)
                    except Exception as cb_err:
                        logger.error("Error in on_share_response_callback: %s", cb_err)
