"""Pipecat observer đo latency tự động giữa UserStoppedSpeakingFrame và BotStartedSpeakingFrame."""

from __future__ import annotations

import time
from collections.abc import Callable

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    UserStartedSpeakingFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.observers.base_observer import BaseObserver, FramePushed
from pipecat.processors.frame_processor import FrameDirection

from .transcript import TranscriptLogger


class TurnLatencyObserver(BaseObserver):
    """Ghi thời điểm kết thúc nói của người dùng và bắt đầu nói của bot vào transcript JSONL."""

    def __init__(
        self,
        transcript: TranscriptLogger,
        monotonic_clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], float] = time.time,
    ):
        super().__init__()
        self._transcript = transcript
        self._monotonic = monotonic_clock
        self._wall = wall_clock
        self._seen_frames: set[int] = set()
        self._user_stopped_mono: float | None = None
        self._user_stopped_wall: float | None = None
        self._turn = 0

    async def on_push_frame(self, data: FramePushed) -> None:
        if data.direction != FrameDirection.DOWNSTREAM:
            return
        frame = data.frame
        frame_id = getattr(frame, "id", None)
        if frame_id is not None:
            if frame_id in self._seen_frames:
                return
            self._seen_frames.add(frame_id)

        if isinstance(frame, (UserStartedSpeakingFrame, VADUserStartedSpeakingFrame)):
            # Người dùng bắt đầu lượt nói mới → huỷ mốc stop cũ chưa có phản hồi.
            self._user_stopped_mono = None
            self._user_stopped_wall = None
            return

        if isinstance(frame, UserStoppedSpeakingFrame):
            self._user_stopped_mono = self._monotonic()
            self._user_stopped_wall = self._wall()
            return

        if isinstance(frame, VADUserStoppedSpeakingFrame) and self._user_stopped_mono is None:
            self._user_stopped_mono = self._monotonic()
            self._user_stopped_wall = self._wall()
            return

        if isinstance(frame, BotStartedSpeakingFrame) and self._user_stopped_mono is not None:
            bot_started_mono = self._monotonic()
            bot_started_wall = self._wall()
            latency_secs = max(0.0, bot_started_mono - self._user_stopped_mono)
            self._turn += 1
            self._transcript.write(
                "latency",
                f"turn={self._turn} latency={latency_secs:.3f}s",
                turn=self._turn,
                user_stopped_ts=round(self._user_stopped_wall or bot_started_wall, 3),
                bot_started_ts=round(bot_started_wall, 3),
                latency_secs=round(latency_secs, 3),
            )
            logger.info("Turn {} latency: {:.3f}s", self._turn, latency_secs)
            self._user_stopped_mono = None
            self._user_stopped_wall = None
