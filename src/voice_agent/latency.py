"""Đo latency từng lượt tự động (bài nâng cao C).

Latency của một lượt = từ lúc người dùng **thật sự ngừng nói** đến lúc bot **bắt đầu phát âm
thanh**. Phần đo dùng ``UserBotLatencyObserver`` có sẵn của Pipecat: mốc "ngừng nói" là thời
điểm VAD xác nhận im lặng trừ đi ``stop_secs``, nên thời gian chờ VAD được tính vào latency
(đúng với cảm nhận của người dùng). Module này chỉ:

- ``LatencyRecorder``: nhận sự kiện của observer, ghi mỗi lượt một dòng
  ``{"role": "latency", "seconds": ..., "parts": [...]}`` vào transcript JSONL;
- ``read_latencies`` + ``summarize``: tổng hợp cho lệnh ``voice-agent latency``.

Câu chào (đo từ lúc client kết nối) không phải một lượt hỏi đáp nên không được ghi.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .transcript import TranscriptLogger

LATENCY_ROLE = "latency"


def contribution_parts(contributions: Iterable[Any]) -> list[dict[str, object]]:
    """Rút gọn ``LatencyContribution`` của Pipecat thành dict ghi được ra JSONL."""
    return [
        {"label": c.label, "owner": c.owner, "seconds": round(c.duration_secs, 3)}
        for c in contributions
    ]


class LatencyRecorder:
    """Nối ``UserBotLatencyObserver`` với ``TranscriptLogger``.

    Observer phát ``on_latency_measured`` (chỉ cho lượt người dùng) rồi ngay sau đó
    ``on_latency_breakdown`` (cho cả lượt người dùng lẫn câu chào). Recorder giữ số đo của
    sự kiện đầu và ghi một dòng khi có breakdown; breakdown không đi kèm số đo là câu chào.
    """

    def __init__(self, transcript: TranscriptLogger):
        self.transcript = transcript
        self.turns = 0
        self._pending: float | None = None

    def measured(self, seconds: float) -> None:
        self._pending = seconds

    def breakdown(self, parts: list[dict[str, object]]) -> float | None:
        seconds, self._pending = self._pending, None
        if seconds is None:
            return None
        self.turns += 1
        self.transcript.write(
            LATENCY_ROLE, f"{seconds:.3f}s", seconds=round(seconds, 3), turn=self.turns, parts=parts
        )
        return seconds

    def attach(self, observer) -> None:
        """Đăng ký handler lên một ``UserBotLatencyObserver``."""

        @observer.event_handler("on_latency_measured")
        async def _on_measured(_observer, latency_seconds: float) -> None:
            self.measured(latency_seconds)

        @observer.event_handler("on_latency_breakdown")
        async def _on_breakdown(_observer, breakdown) -> None:
            seconds = self.breakdown(contribution_parts(breakdown.contributions))
            if seconds is not None:
                from loguru import logger

                logger.info("Latency lượt {}: {:.3f}s", self.turns, seconds)
                for line in breakdown.turn_contribution_lines():
                    logger.info("  {}", line)


@dataclass(frozen=True)
class LatencyStats:
    count: int
    mean: float
    p50: float
    p90: float
    max: float


def percentile(values: list[float], pct: float) -> float:
    """Percentile kiểu nearest-rank (luôn là một giá trị đã đo thật, không nội suy)."""
    if not values:
        raise ValueError("Không có số đo latency nào")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(values: Iterable[float]) -> LatencyStats:
    data = [float(v) for v in values]
    if not data:
        raise ValueError("Không có số đo latency nào")
    return LatencyStats(
        count=len(data),
        mean=sum(data) / len(data),
        p50=percentile(data, 50),
        p90=percentile(data, 90),
        max=max(data),
    )


def read_latencies(paths: Iterable[Path]) -> list[float]:
    """Lấy mọi số đo latency từ các file transcript JSONL."""
    values: list[float] = []
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("role") == LATENCY_ROLE and isinstance(row.get("seconds"), int | float):
                values.append(float(row["seconds"]))
    return values
