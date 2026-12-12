"""Bài nâng cao C: đo latency tự động (offline, không cần mic hay API)."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.latency import (
    LatencyRecorder,
    contribution_parts,
    percentile,
    read_latencies,
    summarize,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def test_recorder_writes_one_row_per_user_turn(tmp_path):
    log = TranscriptLogger("s", log_dir=tmp_path)
    rec = LatencyRecorder(log)
    rec.measured(1.234)
    assert rec.breakdown([{"label": "LLM inference", "owner": "llm", "seconds": 0.5}]) == 1.234
    rows = read_transcript(log.path)
    assert rows == [
        {
            "ts": rows[0]["ts"],
            "session": "s",
            "role": "latency",
            "text": "1.234s",
            "seconds": 1.234,
            "turn": 1,
            "parts": [{"label": "LLM inference", "owner": "llm", "seconds": 0.5}],
        }
    ]


def test_recorder_skips_greeting_breakdown(tmp_path):
    """Breakdown không đi kèm on_latency_measured là câu chào, không phải lượt hỏi đáp."""
    log = TranscriptLogger("s", log_dir=tmp_path)
    assert LatencyRecorder(log).breakdown([]) is None
    assert not log.path.exists()


def test_contribution_parts_rounds_durations():
    c = SimpleNamespace(label="speech synthesis", owner="tts", duration_secs=0.123456)
    expected = [{"label": "speech synthesis", "owner": "tts", "seconds": 0.123}]
    assert contribution_parts([c]) == expected


async def test_recorder_wired_to_real_pipecat_observer(tmp_path):
    """Chạy UserBotLatencyObserver thật của Pipecat với frame giả và đồng hồ giả."""
    from pipecat.frames.frames import BotStartedSpeakingFrame, VADUserStoppedSpeakingFrame
    from pipecat.observers.base_observer import FramePushed
    from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
    from pipecat.processors.frame_processor import FrameDirection

    clock = {"now": 100.0}
    observer = UserBotLatencyObserver(time_source=lambda: clock["now"])
    log = TranscriptLogger("s", log_dir=tmp_path)
    LatencyRecorder(log).attach(observer)
    proc = SimpleNamespace(name="proc")

    async def push(frame):
        await observer.on_push_frame(
            FramePushed(
                source=proc,
                destination=proc,
                frame=frame,
                direction=FrameDirection.DOWNSTREAM,
                timestamp=0,
            )
        )

    # Người dùng ngừng nói lúc 100.0; VAD xác nhận sau 0.6s im lặng (stop_secs=0.6).
    await push(VADUserStoppedSpeakingFrame(stop_secs=0.6, timestamp=100.6))
    clock["now"] = 101.8  # bot bắt đầu phát tiếng
    await push(BotStartedSpeakingFrame())
    await asyncio.sleep(0.05)  # cho handler sự kiện chạy xong nếu Pipecat chạy chúng bất đồng bộ

    assert read_latencies([log.path]) == [pytest.approx(1.8)]


def test_percentile_nearest_rank():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 90) == 9.0
    assert percentile(values, 50) == 5.0
    assert percentile([2.5], 90) == 2.5


def test_summarize():
    stats = summarize([1.0, 2.0, 3.0])
    assert stats.count == 3
    assert stats.mean == pytest.approx(2.0)
    assert stats.p90 == 3.0 and stats.max == 3.0


def test_summarize_empty_raises():
    with pytest.raises(ValueError):
        summarize([])


def _write_session(tmp_path, session, latencies):
    log = TranscriptLogger(session, log_dir=tmp_path)
    rec = LatencyRecorder(log)
    log.write("user", "hộ chiếu mấy năm")
    for value in latencies:
        rec.measured(value)
        rec.breakdown([])
    log.write("assistant", "10 năm")
    return log.path


def test_read_latencies_only_reads_latency_rows(tmp_path):
    path = _write_session(tmp_path, "s1", [1.2, 1.8])
    assert read_latencies([path]) == [1.2, 1.8]


def test_cli_latency_prints_mean_and_p90(tmp_path, capsys):
    a = _write_session(tmp_path, "a", [1.0, 2.0])
    b = _write_session(tmp_path, "b", [3.0])
    assert main(["latency", str(a), str(b)]) == 0
    out = capsys.readouterr().out
    assert "3 lượt" in out and "2.00" in out and "p90" in out


def test_cli_latency_expands_glob_on_windows(tmp_path, capsys):
    _write_session(tmp_path, "a", [1.0])
    _write_session(tmp_path, "b", [2.0])
    assert main(["latency", str(tmp_path / "transcript-*.jsonl")]) == 0
    assert "2 lượt" in capsys.readouterr().out


def test_cli_latency_without_data_fails(tmp_path):
    path = tmp_path / "transcript-x.jsonl"
    path.write_text(json.dumps({"role": "user", "text": "hi"}) + "\n", encoding="utf-8")
    assert main(["latency", str(path)]) == 1


def test_cli_latency_missing_file_fails(tmp_path):
    assert main(["latency", str(tmp_path / "nope.jsonl")]) == 1
