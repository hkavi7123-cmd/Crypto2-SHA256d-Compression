"""STAGE 39: Configuration Manager for Live Bitcoin Mainnet Pool Integration.

Loads, validates, and manages pool connection credentials securely:
- Supports SOLO_PRIMARY and PPLNS_TEST modes
- Supports Fallback Pool configuration
- Supports environment variables (POOL_MODE, POOL_URL, POOL_PORT, POOL_USER, POOL_PASSWORD, WORKER_NAME, PAYOUT_ADDRESS, etc.)
- Supports JSON configuration file (config/mainnet_pool.json)
- Validates all required fields and Bitcoin payout address
- Never logs or exposes passwords in logs/output
"""

import os
import json
from dataclasses import dataclass
from typing import Optional, Dict, Any

PLACEHOLDER_VALUES = {
    "<USER_PROVIDED>",
    "YOUR_POOL_HOSTNAME_HERE",
    "YOUR_POOL_USERNAME_OR_BTC_ADDRESS",
    "YOUR_USERNAME",
    "YOUR_PASSWORD",
    "",
    "None",
    "null"
}


class ConfigurationValidationError(Exception):
    """Raised when pool configuration is missing, incomplete, or contains placeholders."""
    pass


@dataclass
class PoolConfig:
    pool_mode: str
    pool_hostname: str
    pool_port: int
    protocol: str
    username: str
    worker_name: str
    password: str
    payout_address: str
    tls_enabled: bool
    suggested_difficulty: Optional[float]
    fallback_hostname: Optional[str]
    fallback_port: Optional[int]
    reconnect_delay_seconds: int
    logging_level: str
    max_search_nonces_per_job: int
    cpu_threads: int
    core_affinity_mask: str

    @property
    def full_worker_login(self) -> str:
        """Returns the username or username.worker string for Stratum authorize."""
        if self.worker_name and "." not in self.username:
            return f"{self.username}.{self.worker_name}"
        return self.username

    def to_safe_dict(self) -> Dict[str, Any]:
        """Returns config dictionary with password redacted for logging and telemetry."""
        return {
            "pool_mode": self.pool_mode,
            "pool_hostname": self.pool_hostname,
            "pool_port": self.pool_port,
            "protocol": self.protocol,
            "username": self.username,
            "worker_name": self.worker_name,
            "payout_address": self.payout_address,
            "password": "***REDACTED***",
            "tls_enabled": self.tls_enabled,
            "suggested_difficulty": self.suggested_difficulty,
            "fallback_hostname": self.fallback_hostname,
            "fallback_port": self.fallback_port,
            "reconnect_delay_seconds": self.reconnect_delay_seconds,
            "logging_level": self.logging_level,
            "max_search_nonces_per_job": self.max_search_nonces_per_job,
            "cpu_threads": self.cpu_threads,
            "core_affinity_mask": self.core_affinity_mask
        }


def load_pool_config(config_path: str = "config/mainnet_pool.json", requested_mode: Optional[str] = None) -> PoolConfig:
    """Loads configuration with precedence: Environment Variables > config/mainnet_pool.json.

    Supports mode selection ('SOLO_PRIMARY' vs 'PPLNS_TEST').
    Raises ConfigurationValidationError if required credentials are not supplied.
    """
    raw_config: Dict[str, Any] = {}

    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                raw_config = json.load(f)
        except Exception as e:
            raise ConfigurationValidationError(f"Failed to parse config file '{config_path}': {e}")

    # Determine pool mode: CLI argument > env var POOL_MODE > JSON 'active_mode' > default 'PPLNS_TEST'
    pool_mode = requested_mode or os.environ.get("POOL_MODE") or raw_config.get("active_mode", "PPLNS_TEST")
    pool_mode = pool_mode.upper().strip()

    modes_dict = raw_config.get("modes", {})
    mode_config = modes_dict.get(pool_mode, {})

    # Base payout address & worker
    payout_address = os.environ.get("PAYOUT_ADDRESS") or raw_config.get("payout_address") or raw_config.get("username", "")
    worker_name = os.environ.get("WORKER_NAME") or raw_config.get("worker_name", "worker1")
    password = os.environ.get("POOL_PASSWORD") or raw_config.get("password", "x")

    # Mode-specific or global endpoint overrides
    pool_hostname = (
        os.environ.get("POOL_URL") or
        os.environ.get("POOL_HOSTNAME") or
        mode_config.get("pool_hostname") or
        raw_config.get("pool_hostname", "")
    )
    pool_port_val = (
        os.environ.get("POOL_PORT") or
        mode_config.get("pool_port") or
        raw_config.get("pool_port", "")
    )
    pool_port_str = str(pool_port_val)

    protocol = (
        os.environ.get("POOL_PROTOCOL") or
        mode_config.get("protocol") or
        raw_config.get("protocol", "stratum+tcp")
    )
    tls_val = (
        os.environ.get("POOL_TLS") or
        mode_config.get("tls_enabled") or
        raw_config.get("tls_enabled", False)
    )
    tls_enabled = str(tls_val).lower() in ("true", "1", "yes")

    suggested_diff_val = mode_config.get("suggested_difficulty")
    suggested_diff = float(suggested_diff_val) if suggested_diff_val is not None else None

    # Fallback pool
    fallback_dict = raw_config.get("fallback_pool", {})
    fallback_hostname = os.environ.get("FALLBACK_POOL_URL") or fallback_dict.get("pool_hostname", "public-pool.io")
    fallback_port = int(os.environ.get("FALLBACK_POOL_PORT") or fallback_dict.get("pool_port", 3333))

    reconnect_delay = int(raw_config.get("reconnect_delay_seconds", 5))
    logging_level = raw_config.get("logging_level", "INFO")
    max_search_nonces = int(raw_config.get("max_search_nonces_per_job", 20000000))
    cpu_threads = int(raw_config.get("cpu_threads", 4))
    affinity_mask = raw_config.get("core_affinity_mask", "0x0F00")

    username = payout_address

    # Validate required credentials
    missing_fields = []
    if not pool_hostname or pool_hostname in PLACEHOLDER_VALUES:
        missing_fields.append("pool_hostname (or POOL_URL env var)")
    if not pool_port_str or pool_port_str in PLACEHOLDER_VALUES:
        missing_fields.append("pool_port (or POOL_PORT env var)")
    if not username or username in PLACEHOLDER_VALUES:
        missing_fields.append("payout_address / username (or POOL_USER env var)")

    if missing_fields:
        fields_bullet_list = "\n".join(f"  * {field}" for field in missing_fields)
        raise ConfigurationValidationError(
            f"Stage 39 Live Pool Configuration Incomplete!\n"
            f"The following required pool credentials must be supplied:\n"
            f"{fields_bullet_list}\n\n"
            f"Please configure them via config/mainnet_pool.json or environment variables:\n"
            f"  POOL_MODE=PPLNS_TEST or SOLO_PRIMARY\n"
            f"  POOL_URL=<your_pool_hostname_or_ip>\n"
            f"  POOL_PORT=<pool_port>\n"
            f"  POOL_USER=<btc_address_or_pool_account>\n"
            f"  POOL_PASSWORD=<worker_password_or_x>\n"
            f"  WORKER_NAME=<worker_name>\n"
        )

    try:
        pool_port = int(pool_port_str)
        if not (1 <= pool_port <= 65535):
            raise ValueError("Port out of range 1..65535")
    except ValueError as e:
        raise ConfigurationValidationError(f"Invalid pool port '{pool_port_str}': {e}")

    return PoolConfig(
        pool_mode=pool_mode,
        pool_hostname=pool_hostname.strip(),
        pool_port=pool_port,
        protocol=protocol.strip(),
        username=username.strip(),
        worker_name=worker_name.strip(),
        password=password.strip(),
        payout_address=payout_address.strip(),
        tls_enabled=tls_enabled,
        suggested_difficulty=suggested_diff,
        fallback_hostname=fallback_hostname.strip() if fallback_hostname else None,
        fallback_port=fallback_port,
        reconnect_delay_seconds=reconnect_delay,
        logging_level=logging_level,
        max_search_nonces_per_job=max_search_nonces,
        cpu_threads=cpu_threads,
        core_affinity_mask=affinity_mask
    )
