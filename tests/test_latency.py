"""Tests cho Bài nâng cao C: TurnLatencyObserver và lệnh voice-agent latency."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    UserStartedSpeakingFrame,
    UserStoppedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.processors.frame_processor import FrameDirection

from voice_agent.cli import main as cli_main
from voice_agent.latency import (
    expand_transcript_paths,
    extract_latencies,
    percentile,
    summarize_latencies,
)
from voice_agent.observer import TurnLatencyObserver
from voice_agent.transcript import TranscriptLogger, read_transcript


def _pushed(frame, direction: FrameDirection = FrameDirection.DOWNSTREAM):
    return SimpleNamespace(
        source=None,
        destination=None,
        frame=frame,
        direction=direction,
        timestamp=0,
        first_push=True,
    )


async def test_observer_records_turn_latency(tmp_path):
    now = [100.0]
    wall = [1_700_000_000.0]

    def mono_clock() -> float:
        return now[0]

    def wall_clock() -> float:
        return wall[0]

    transcript = TranscriptLogger("sess1", log_dir=tmp_path)
    observer = TurnLatencyObserver(transcript, monotonic_clock=mono_clock, wall_clock=wall_clock)

    # Bot chào trước khi người dùng nói -> không ghi latency
    await observer.on_push_frame(_pushed(BotStartedSpeakingFrame()))
    assert not transcript.path.exists()

    # Lượt 1: người dùng ngừng nói ở t=100.0, bot bắt đầu nói ở t=101.45
    stop_frame = UserStoppedSpeakingFrame()
    await observer.on_push_frame(_pushed(stop_frame))
    # Đẩy lặp lại cùng frame_id qua processor kế tiếp -> không bị ghi đè mốc thời gian
    now[0] = 100.5
    wall[0] = 1_700_000_000.5
    await observer.on_push_frame(_pushed(stop_frame))

    now[0] = 101.45
    wall[0] = 1_700_000_001.45
    await observer.on_push_frame(_pushed(BotStartedSpeakingFrame()))

    rows = read_transcript(transcript.path)
    assert len(rows) == 1
    assert rows[0]["role"] == "latency"
    assert rows[0]["turn"] == 1
    assert rows[0]["latency_secs"] == pytest.approx(1.45, abs=1e-3)
    assert rows[0]["user_stopped_ts"] == pytest.approx(1_700_000_000.0, abs=1e-3)
    assert rows[0]["bot_started_ts"] == pytest.approx(1_700_000_001.45, abs=1e-3)


async def test_observer_resets_when_user_speaks_again_and_handles_vad_fallback(tmp_path):
    now = [10.0]
    transcript = TranscriptLogger("sess2", log_dir=tmp_path)
    observer = TurnLatencyObserver(
        transcript, monotonic_clock=lambda: now[0], wall_clock=lambda: now[0]
    )

    # Người dùng dừng nói rồi lập tức nói tiếp trước khi bot trả lời
    await observer.on_push_frame(_pushed(UserStoppedSpeakingFrame()))
    now[0] = 11.0
    await observer.on_push_frame(_pushed(UserStartedSpeakingFrame()))
    now[0] = 12.0
    await observer.on_push_frame(_pushed(BotStartedSpeakingFrame()))
    assert not transcript.path.exists()

    # Fallback khi chỉ có VADUserStoppedSpeakingFrame
    now[0] = 20.0
    await observer.on_push_frame(_pushed(VADUserStoppedSpeakingFrame()))
    now[0] = 21.2
    await observer.on_push_frame(_pushed(BotStartedSpeakingFrame()))

    rows = read_transcript(transcript.path)
    assert len(rows) == 1
    assert rows[0]["latency_secs"] == pytest.approx(1.2, abs=1e-3)


def test_percentile_and_summary():
    values = [1.0, 1.2, 1.4, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0]
    assert percentile(values, 50.0) == pytest.approx(2.25)
    assert percentile(values, 90.0) == pytest.approx(4.1)

    summary = summarize_latencies(values)
    assert summary is not None
    assert summary.count == 10
    assert summary.mean_secs == pytest.approx(2.52)
    assert summary.p90_secs == pytest.approx(4.1)
    assert summary.min_secs == pytest.approx(1.0)
    assert summary.max_secs == pytest.approx(5.0)
    assert summarize_latencies([]) is None


def test_cli_latency_command_with_glob(tmp_path, capsys):
    log1 = TranscriptLogger("a1", log_dir=tmp_path)
    log1.write("user", "xin chào")
    log1.write("latency", "turn=1 latency=1.200s", turn=1, latency_secs=1.2)
    log1.write("latency", "turn=2 latency=1.800s", turn=2, latency_secs=1.8)

    log2 = TranscriptLogger("a2", log_dir=tmp_path)
    log2.write("latency", "turn=1 latency=2.400s", turn=1, latency_secs=2.4)

    pattern = str(tmp_path / "transcript-*.jsonl")
    assert len(expand_transcript_paths([pattern])) == 2
    assert extract_latencies([log1.path, log2.path]) == [1.2, 1.8, 2.4]

    rc = cli_main(["latency", pattern])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Lượt đo: 3" in out
    assert "1.800s" in out
    assert "p90" in out


def test_cli_latency_returns_error_when_missing(tmp_path, capsys):
    rc = cli_main(["latency", str(tmp_path / "khong-ton-tai-*.jsonl")])
    assert rc == 1
    assert "Không tìm thấy" in capsys.readouterr().out
