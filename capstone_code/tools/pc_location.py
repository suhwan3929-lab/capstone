"""Windows 위치를 한 번 조회한다. 권한 설정이나 IP 기반 대체 조회는 하지 않는다."""
import json
import math
import os
import subprocess
from datetime import datetime, timezone


WINDOWS_QUERY = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Device
$watcher = New-Object System.Device.Location.GeoCoordinateWatcher ([System.Device.Location.GeoPositionAccuracy]::High)
try {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $null = $watcher.TryStart($false, [TimeSpan]::FromSeconds(2))
    while ($watcher.Position.Location.IsUnknown -and $watcher.Permission -ne 'Denied' -and $timer.Elapsed.TotalSeconds -lt 15) {
        Start-Sleep -Milliseconds 200
    }
    $p = $watcher.Position
    if (-not $p.Location.IsUnknown) {
        $accuracy = $p.Location.HorizontalAccuracy
        if ([double]::IsNaN($accuracy) -or [double]::IsInfinity($accuracy)) { $accuracy = $null }
        [pscustomobject]@{ok=$true; latitude=$p.Location.Latitude; longitude=$p.Location.Longitude; accuracy_m=$accuracy; timestamp=$p.Timestamp.ToUniversalTime().ToString('o')} | ConvertTo-Json -Compress
    } else {
        [pscustomobject]@{ok=$false; permission=$watcher.Permission.ToString(); status=$watcher.Status.ToString()} | ConvertTo-Json -Compress
    }
} finally { $watcher.Dispose() }
"""


def validate_location(data, now=None):
    if data.get("ok") is not True:
        if data.get("permission") == "Denied":
            raise ValueError("Windows에서 위치 접근을 거부했습니다. 설정 > 개인 정보 및 보안 > 위치에서 위치 서비스와 앱 접근 설정을 확인하세요.")
        raise ValueError("Windows 위치 서비스에서 좌표를 얻지 못했습니다.")
    lat, lon = data.get("latitude"), data.get("longitude")
    if (type(lat) not in (int, float) or type(lon) not in (int, float)
            or not math.isfinite(lat) or not math.isfinite(lon)
            or not -90 <= lat <= 90 or not -180 <= lon <= 180):
        raise ValueError("위치 좌표 형식이 올바르지 않습니다.")
    try:
        stamp = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
        if stamp.utcoffset() is None:
            raise ValueError
        age = ((now or datetime.now(timezone.utc)) - stamp).total_seconds()
    except (KeyError, TypeError, AttributeError, ValueError):
        raise ValueError("위치 측정 시각을 확인할 수 없습니다.") from None
    if not -5 <= age <= 120:
        raise ValueError("위치 측정값이 120초보다 오래됐거나 시각이 올바르지 않아 전송하지 않습니다.")
    accuracy = data.get("accuracy_m")
    if accuracy is not None and (type(accuracy) not in (int, float)
                                or not math.isfinite(accuracy) or accuracy < 0):
        raise ValueError("위치 정확도 형식이 올바르지 않습니다.")
    return {"latitude": lat, "longitude": lon, "accuracy_m": accuracy,
            "timestamp": stamp.astimezone(timezone.utc).isoformat(timespec="seconds"),
            "age_s": max(0, age)}


def get_location():
    if os.name != "nt":
        raise ValueError("이 위치 시험은 Windows PC용입니다.")
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", WINDOWS_QUERY],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=25, check=True,
        )
        data = json.loads(result.stdout)
        if not isinstance(data, dict):
            raise ValueError
    except (OSError, subprocess.SubprocessError, ValueError):
        raise ValueError("Windows 위치 조회를 실행하지 못했거나 응답이 없습니다.") from None
    return validate_location(data)


if __name__ == "__main__":
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    import console
    console.setup()
    try:
        print(json.dumps(get_location(), ensure_ascii=False, indent=2))
    except ValueError as exc:
        print(str(exc))
        raise SystemExit(1)
