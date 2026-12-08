"""Faculty rule: predicted vacant CONTINUOUSLY for more than 10 minutes -> lighting + HVAC relays OFF."""
from dataclasses import dataclass, field

@dataclass
class VacancyController:
    vacancy_limit_min: float = 10.0     # faculty rule (strictly greater than)
    min_on_s: float = 120.0             # safety delay: relays stay ON at least this long after switching ON
    conf_threshold: float = 0.6         # vacancy only counts if confidently vacant; uncertain -> treated as occupied
    light: bool = True
    hvac: bool = True
    vacant_since: float | None = None   # seconds timestamp when the current vacant streak began
    last_on_ts: float = 0.0
    manual: dict | None = None          # manual override {"light":bool,"hvac":bool}; automation ignored while set
    auto_enabled: bool = True
    log: list = field(default_factory=list)

    def _set(self, ts, light, hvac, reason):
        if (light, hvac) != (self.light, self.hvac):
            if light or hvac: self.last_on_ts = ts
            self.light, self.hvac = light, hvac
            self.log.append({"ts": ts, "light": light, "hvac": hvac, "reason": reason})  # relay state logging

    def update(self, ts, occupied, confidence=1.0, sensor_ok=True):
        if self.manual is not None:
            self._set(ts, self.manual["light"], self.manual["hvac"], "manual override"); return self.state(ts)
        if not self.auto_enabled or not sensor_ok:                      # paused or sensor failure -> fail-safe ON
            self.vacant_since = None; self._set(ts, True, True, "automation paused" if not self.auto_enabled else "sensor failure fail-safe"); return self.state(ts)
        confident_vacant = (not occupied) and confidence >= self.conf_threshold
        if not confident_vacant:                                         # occupancy re-detected (or uncertain)
            self.vacant_since = None; self._set(ts, True, True, "occupancy detected"); return self.state(ts)
        if self.vacant_since is None: self.vacant_since = ts
        mins = (ts - self.vacant_since) / 60
        if mins > self.vacancy_limit_min and (ts - self.last_on_ts) >= self.min_on_s:
            self._set(ts, False, False, f"vacant {mins:.1f} min > {self.vacancy_limit_min:g}")
        return self.state(ts)

    def state(self, ts):
        mins = 0.0 if self.vacant_since is None else (ts - self.vacant_since) / 60
        return {"light": self.light, "hvac": self.hvac, "vacancy_minutes": round(mins, 2), "manual": self.manual is not None, "auto_enabled": self.auto_enabled}
