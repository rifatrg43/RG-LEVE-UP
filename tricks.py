# -*- coding: utf-8 -*-
"""
tricks.py — MatchTricks stub for RIFAT BR Glory Engine
Provides CMD constants and MatchTricks class used by br_engine.py
"""

CMD_FIRE           = 10
CMD_STOP_FIRE      = 11
CMD_DEAD           = 99
CMD_MATCH_END      = 100
CMD_GIN_CHECK_INFO = 103
MSG_KEY_GIN_CHECK  = 0x47


class MatchTricks:
    """Handles in-match tricks: fire, GIN check, player tracking."""

    def __init__(self, send_rudp_fn=None, self_account_id=0,
                 self_team_id=0, fire_cmd=CMD_FIRE):
        self._send = send_rudp_fn
        self.self_id = self_account_id
        self.team_id = self_team_id
        self.fire_cmd = fire_cmd
        self._players: dict = {}
        self._gin_sent = False

    def update_player(self, uid: int, x=0.0, y=0.0, z=0.0):
        self._players[uid] = {"x": x, "y": y, "z": z}

    def fire_at_best_target(self, strategy="nearest", weapon_id=101) -> bool:
        try:
            if not self._send:
                return False
            import struct
            payload = struct.pack(">BHB", 1, weapon_id & 0xFFFF, 0)
            self._send(self.fire_cmd, payload)
            return True
        except Exception:
            return False

    def send_gin_check(self) -> bool:
        try:
            if not self._send or self._gin_sent:
                return False
            import struct
            payload = struct.pack(">I", self.self_id)
            self._send(CMD_GIN_CHECK_INFO, payload)
            self._gin_sent = True
            return True
        except Exception:
            return False
