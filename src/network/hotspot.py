import logging
import subprocess

from src.core.config import HotspotConfig

logger = logging.getLogger(__name__)

CONNECTION_NAME = "ATC-Transcriber-AP"


class HotspotManager:
    """Manages WiFi hotspot via NetworkManager (nmcli)."""

    def __init__(self, config: HotspotConfig):
        self.config = config

    def start(self):
        """Create and activate WiFi hotspot."""
        # Check if connection already exists
        result = subprocess.run(
            ["nmcli", "connection", "show", CONNECTION_NAME],
            capture_output=True, text=True,
        )

        if result.returncode != 0:
            # Create new hotspot
            subprocess.run([
                "nmcli", "connection", "add",
                "type", "wifi",
                "con-name", CONNECTION_NAME,
                "wifi.mode", "ap",
                "wifi.ssid", self.config.ssid,
                "wifi-sec.key-mgmt", "wpa-psk",
                "wifi-sec.psk", self.config.password,
                "ipv4.method", "shared",
                "ipv4.addresses", f"{self.config.ip_address}/24",
            ], check=True)
            logger.info(f"Created hotspot profile '{CONNECTION_NAME}'")

        # Activate
        subprocess.run(
            ["nmcli", "connection", "up", CONNECTION_NAME],
            check=True,
        )
        logger.info(f"Hotspot '{self.config.ssid}' active at {self.config.ip_address}")

    def stop(self):
        subprocess.run(
            ["nmcli", "connection", "down", CONNECTION_NAME],
            capture_output=True,
        )
        logger.info("Hotspot stopped")

    def is_active(self) -> bool:
        result = subprocess.run(
            ["nmcli", "-t", "-f", "NAME,STATE", "connection", "show", "--active"],
            capture_output=True, text=True,
        )
        return CONNECTION_NAME in result.stdout
