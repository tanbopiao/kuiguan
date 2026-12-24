"""窥管 —— 巡检观测算子 v1

道统出处：《尚书·舜典》「在璇玑玉衡，以齐七政」。窥管者，
候气观天之管，以管窥天，量有所及，所及必录。

工程映射：体系巡检观测层。探针登记（名称 + 观测函数）、
逐针施测（计时、容错）、观测记录、失败清单。

铭文：以管窥天，量有所及。
"""

from __future__ import annotations

import copy
import time
from typing import Any, Callable, Dict, List, Optional


class KuiguanError(Exception):
    """窥管算子业务异常。"""


class KuiguanScope:
    """窥管：探针登记与施测。

    - add_probe：登记探针（观测函数，返回任意观测值）。
    - observe：逐针施测，计时并容错；抛错记为失败不中断。
    - failures：失败探针清单。
    """

    def __init__(self, clock: Optional[Callable[[], float]] = None) -> None:
        self._clock = clock or time.time
        self.probes: Dict[str, Callable[[], Any]] = {}
        self.observations: List[Dict[str, Any]] = []
        self.events: List[Dict[str, Any]] = []

    def _log(self, kind: str, detail: Dict[str, Any]) -> None:
        self.events.append({"kind": kind, "detail": detail})

    def add_probe(self, name: str, fn: Callable[[], Any]) -> None:
        """登记探针。同名不重录。"""
        if name in self.probes:
            raise KuiguanError(f"探针 {name!r} 已在管中")
        self.probes[name] = fn
        self._log("probe_added", {"name": name})

    def observe(self) -> List[Dict[str, Any]]:
        """逐针施测，返回本轮观测记录。"""
        round_obs: List[Dict[str, Any]] = []
        for name, fn in self.probes.items():
            started = self._clock()
            try:
                value = fn()
                elapsed = self._clock() - started
                record = {"probe": name, "ok": True, "value": value,
                          "elapsed": elapsed, "error": None}
            except Exception as exc:  # noqa: BLE001
                elapsed = self._clock() - started
                record = {"probe": name, "ok": False, "value": None,
                          "elapsed": elapsed, "error": str(exc)}
            round_obs.append(record)
            self._log("observed", {"probe": name, "ok": record["ok"]})
        self.observations.extend(round_obs)
        return copy.deepcopy(round_obs)

    def failures(self) -> List[Dict[str, Any]]:
        """失败探针清单（取各探针最近一次）。"""
        latest: Dict[str, Dict[str, Any]] = {}
        for obs in self.observations:
            latest[obs["probe"]] = obs
        return [copy.deepcopy(o) for o in latest.values() if not o["ok"]]

    def ledger(self) -> List[Dict[str, Any]]:
        """导出事件留痕（只读深拷贝）。"""
        return copy.deepcopy(self.events)
