"""Tính toán thống kê latency (trung bình, p50, p90) từ file transcript JSONL.

Module thuần Python (không import Pipecat) để lệnh ``voice-agent latency`` chạy nhanh offline.
"""

from __future__ import annotations

import glob
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .transcript import read_transcript


@dataclass(frozen=True)
class LatencySummary:
    count: int
    mean_secs: float
    p50_secs: float
    p90_secs: float
    min_secs: float
    max_secs: float


def percentile(sorted_values: list[float], p: float) -> float:
    """Tính phân vị thứ ``p`` (0..100) bằng nội suy tuyến tính trên danh sách đã sắp xếp."""
    if not sorted_values:
        raise ValueError("Danh sách giá trị rỗng")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = (p / 100.0) * (len(sorted_values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo])


def expand_transcript_paths(patterns: Iterable[str]) -> list[Path]:
    """Mở rộng danh sách đường dẫn hoặc glob pattern (hỗ trợ cả PowerShell trên Windows)."""
    resolved: list[Path] = []
    seen: set[Path] = set()
    for raw in patterns:
        if any(ch in raw for ch in "*?["):
            matches = sorted(Path(p) for p in glob.glob(raw))
        else:
            path = Path(raw)
            matches = [path] if path.exists() else []
        for match in matches:
            if match.is_file() and match not in seen:
                seen.add(match)
                resolved.append(match)
    return resolved


def extract_latencies(paths: Iterable[Path]) -> list[float]:
    """Đọc mọi giá trị ``latency_secs`` hợp lệ từ các file transcript JSONL."""
    values: list[float] = []
    for path in paths:
        for row in read_transcript(path):
            raw = row.get("latency_secs")
            if isinstance(raw, (int, float)) and raw >= 0:
                values.append(float(raw))
    return values


def summarize_latencies(values: Iterable[float]) -> LatencySummary | None:
    """Tổng hợp count, mean, p50, p90, min, max (giây). Trả về None nếu không có mẫu nào."""
    ordered = sorted(float(v) for v in values)
    if not ordered:
        return None
    return LatencySummary(
        count=len(ordered),
        mean_secs=sum(ordered) / len(ordered),
        p50_secs=percentile(ordered, 50.0),
        p90_secs=percentile(ordered, 90.0),
        min_secs=ordered[0],
        max_secs=ordered[-1],
    )


def format_latency_report(summary: LatencySummary | None, file_count: int) -> str:
    """Định dạng bảng kết quả in ra terminal cho lệnh ``voice-agent latency``."""
    if file_count == 0:
        return "Không tìm thấy file transcript nào khớp đường dẫn."
    if summary is None:
        return f"Đã đọc {file_count} file transcript nhưng chưa có bản ghi latency nào."
    return (
        f"Files: {file_count} | Lượt đo: {summary.count}\n"
        f"  Trung bình (mean): {summary.mean_secs:.3f}s\n"
        f"  Trung vị   (p50) : {summary.p50_secs:.3f}s\n"
        f"  Phân vị 90 (p90) : {summary.p90_secs:.3f}s\n"
        f"  Nhỏ nhất / Lớn nhất: {summary.min_secs:.3f}s / {summary.max_secs:.3f}s"
    )
