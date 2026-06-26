from __future__ import annotations
from dataclasses import dataclass
import platform
import socket


@dataclass
class SystemInfo:
    computer_name: str
    user_name: str
    ip_address: str
    os_version: str
    os_platform: str


class SystemInfoCollector:
    @staticmethod
    def collect() -> SystemInfo:
        computer_name = platform.node()
        user_name = SystemInfoCollector._get_username()
        ip_address = SystemInfoCollector._get_ip()
        os_version = platform.version()
        os_platform = platform.platform()

        return SystemInfo(
            computer_name=computer_name or "Unknown",
            user_name=user_name or "Unknown",
            ip_address=ip_address or "Unknown",
            os_version=os_version or "Unknown",
            os_platform=os_platform or "Unknown",
        )

    @staticmethod
    def _get_username() -> str:
        try:
            import os
            return os.environ.get("USERNAME") or os.environ.get("USER") or ""
        except Exception:
            return ""

    @staticmethod
    def _get_ip() -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(1)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"
