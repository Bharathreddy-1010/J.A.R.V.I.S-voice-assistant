from enum import Enum
from typing import Any, Dict, Optional, Tuple
from engine.config import SECURITY_MODE
from engine.tools.base import PermissionLevel, Tool


class SecurityMode(str, Enum):
    SAFE = "SAFE"                          # Strict: confirms all write & external actions
    CONFIRMATION = "CONFIRMATION"          # Balanced: confirms external actions and high impact
    TRUSTED = "TRUSTED"                    # Autonomous: executes everything except high impact


class PermissionManager:
    """Controls tool execution privileges and user confirmation gates."""

    def __init__(self, mode: Optional[str] = None):
        configured_mode = (mode or SECURITY_MODE or "CONFIRMATION").upper()
        if configured_mode not in SecurityMode.__members__:
            configured_mode = "CONFIRMATION"
        self.mode = SecurityMode(configured_mode)
        self.pending_confirmations: Dict[str, Dict[str, Any]] = {}

    def set_mode(self, mode: SecurityMode) -> None:
        self.mode = mode

    def requires_confirmation(self, tool: Tool, params: Optional[Dict[str, Any]] = None) -> Tuple[bool, Optional[str]]:
        """
        Determines whether tool execution must block for user confirmation.
        Returns: (needs_confirmation, confirmation_prompt)
        """
        # HIGH_IMPACT always requires confirmation unless explicitly bypassed
        if tool.permission_level == PermissionLevel.HIGH_IMPACT:
            return True, f"⚠️ High-impact action requested: {tool.name}. Are you sure you want to proceed?"

        if self.mode == SecurityMode.SAFE:
            if tool.permission_level in [PermissionLevel.MODIFY, PermissionLevel.EXTERNAL_ACTION]:
                return True, f"Permission check (Safe Mode): Allow {tool.name} with arguments {params}?"

        elif self.mode == SecurityMode.CONFIRMATION:
            if tool.permission_level == PermissionLevel.EXTERNAL_ACTION or tool.confirmation_required:
                return True, f"External action: Proceed with {tool.name} to send external message or perform remote action?"

        elif self.mode == SecurityMode.TRUSTED:
            return False, None

        return False, None


# Global singleton permission manager
permission_manager = PermissionManager()
