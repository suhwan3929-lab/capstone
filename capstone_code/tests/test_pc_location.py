"""위치 오류로 잘못된 신고를 보내지 않는지 외부 통신 없이 확인한다."""
import pathlib
import sys
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from tools import discord_test
from tools.pc_location import validate_location


def sample(now):
    return dict(ok=True, latitude=37.0, longitude=127.0, accuracy_m=2500,
                timestamp=now.isoformat())


def rejected(data, now):
    try:
        validate_location(data, now)
    except ValueError:
        return
    raise AssertionError("invalid location accepted")


def test_location_keeps_reported_accuracy_and_utc():
    now = datetime.now(timezone.utc)
    location = validate_location(sample(now), now)
    assert location["accuracy_m"] == 2500
    assert location["age_s"] == 0
    assert location["timestamp"].endswith("+00:00")


def test_location_rejects_bad_coordinates():
    now = datetime.now(timezone.utc)
    for key, value in (("latitude", 91), ("longitude", -181), ("latitude", float("nan")),
                       ("longitude", float("inf")), ("latitude", True), ("longitude", "127")):
        rejected(dict(sample(now), **{key: value}), now)


def test_location_rejects_stale_future_and_missing_timezone():
    now = datetime.now(timezone.utc)
    for stamp in ((now - timedelta(seconds=121)).isoformat(),
                  (now + timedelta(seconds=6)).isoformat(),
                  now.replace(tzinfo=None).isoformat(), "not-a-timestamp"):
        rejected(dict(sample(now), timestamp=stamp), now)


def test_location_accuracy_unknown_is_not_zero():
    now = datetime.now(timezone.utc)
    assert validate_location(dict(sample(now), accuracy_m=None), now)["accuracy_m"] is None
    for accuracy in (-1, float("nan"), float("inf"), True, "10"):
        rejected(dict(sample(now), accuracy_m=accuracy), now)


def test_location_permission_denial_has_no_coordinates():
    rejected(dict(ok=False, permission="Denied"), datetime.now(timezone.utc))


def test_location_failure_blocks_secret_prompt_and_transmission():
    with patch.object(sys, "argv", ["discord_test.py", "--send", "--prompt", "--location"]), \
         patch.object(discord_test, "get_location", side_effect=ValueError("denied")), \
         patch.object(discord_test, "prompt_bot_settings") as prompt, \
         patch.object(discord_test.notifier, "_post_with_retry") as post, redirect_stdout(StringIO()):
        assert discord_test.main() == 1
        prompt.assert_not_called()
        post.assert_not_called()


def test_location_payload_is_a_test_with_map_and_accuracy():
    now = datetime.now(timezone.utc)
    location = validate_location(sample(now), now)
    with patch.object(sys, "argv", ["discord_test.py", "--send", "--location"]), \
         patch.object(discord_test, "get_location", return_value=location), \
         patch.multiple(config, NOTIFY_BACKEND="bot", DISCORD_BOT_TOKEN="unit-test-token", DISCORD_CHANNEL_ID="123"), \
         patch.object(discord_test.notifier, "REQUESTS_AVAILABLE", True), \
         patch.object(discord_test.notifier, "_post_with_retry", return_value=True) as post, redirect_stdout(StringIO()):
        assert discord_test.main() == 0
        payload = post.call_args.args[0]
        assert "PC 위치 시험" in payload["content"] and "실제 사고가 아닙니다" in payload["content"]
        assert payload["allowed_mentions"] == {"parse": []}
        fields = payload["embeds"][0]["fields"]
        assert any(f["value"] == "2500 m" for f in fields)
        assert any("openstreetmap.org" in f["value"] for f in fields)


def test_location_ages_out_during_credentials_prompt():
    old = validate_location(sample(datetime.now(timezone.utc)))
    old["timestamp"] = (datetime.now(timezone.utc) - timedelta(minutes=3)).isoformat()
    with patch.object(sys, "argv", ["discord_test.py", "--send", "--location"]), \
         patch.object(discord_test, "get_location", return_value=old), \
         patch.object(discord_test.notifier, "is_configured", return_value=True), \
         patch.object(discord_test.notifier, "_post_with_retry") as post, redirect_stdout(StringIO()):
        assert discord_test.main() == 1
        post.assert_not_called()


def test_map_image_requires_explicit_flag():
    now = datetime.now(timezone.utc)
    with patch.object(sys, "argv", ["discord_test.py", "--send", "--location"]), \
         patch.object(discord_test, "get_location", return_value=validate_location(sample(now), now)), \
         patch.object(discord_test.notifier, "is_configured", return_value=True), \
         patch.object(discord_test.notifier, "_post_with_retry", return_value=True), \
         patch.object(discord_test, "fetch_map_image") as fetch, redirect_stdout(StringIO()):
        assert discord_test.main() == 0
        fetch.assert_not_called()


def test_map_image_is_embedded_with_same_message_attachment():
    now = datetime.now(timezone.utc)
    png = b"\x89PNG\r\n\x1a\nmock-image"
    with patch.object(sys, "argv", ["discord_test.py", "--send", "--location", "--map-image"]), \
         patch.object(discord_test, "get_location", return_value=validate_location(sample(now), now)), \
         patch.object(discord_test.notifier, "is_configured", return_value=True), \
         patch.object(discord_test, "fetch_map_image", return_value=png), \
         patch.object(discord_test.notifier, "_post_with_retry", return_value=True) as post, redirect_stdout(StringIO()):
        assert discord_test.main() == 0
        post.assert_called_once()
        payload = post.call_args.args[0]
        assert payload["embeds"][0]["image"]["url"] == "attachment://map.png"
        assert payload["attachments"][0]["filename"] == "map.png"
        assert post.call_args.kwargs["image_bytes"] == png


def test_map_image_failure_preserves_coordinates_and_link():
    now = datetime.now(timezone.utc)
    with patch.object(sys, "argv", ["discord_test.py", "--send", "--location", "--map-image"]), \
         patch.object(discord_test, "get_location", return_value=validate_location(sample(now), now)), \
         patch.object(discord_test.notifier, "is_configured", return_value=True), \
         patch.object(discord_test, "fetch_map_image", return_value=b"not-an-image"), \
         patch.object(discord_test.notifier, "_post_with_retry", return_value=True) as post, redirect_stdout(StringIO()):
        assert discord_test.main() == 0
        payload = post.call_args.args[0]
        assert "image" not in payload["embeds"][0]
        assert "image_bytes" not in post.call_args.kwargs
        assert any("openstreetmap.org" in field["value"] for field in payload["embeds"][0]["fields"])


def test_map_request_coordinate_order_and_coarse_zoom():
    from tools.map_preview import map_geometry
    zoom, cx, cy, scale = map_geometry(validate_location(sample(datetime.now(timezone.utc))))
    world = 256 * 2 ** zoom
    assert zoom <= 13
    assert abs(cx / world * 360 - 180 - 127) < 0.00001
    assert 0 < cy < world and scale > 0


def test_map_tiles_are_cached_and_image_has_expected_size():
    import io
    import tempfile
    from types import SimpleNamespace
    from unittest.mock import Mock
    from PIL import Image
    from map_tiles import USER_AGENT
    from test_map_tiles import response
    from tools.map_preview import render_map
    http = SimpleNamespace(get=Mock(return_value=response()))
    location = validate_location(sample(datetime.now(timezone.utc)))
    with tempfile.TemporaryDirectory() as cache:
        first = render_map(location, http, cache_root=cache)
        assert Image.open(io.BytesIO(first)).size == (800, 500)
        assert 1 <= http.get.call_count <= 12
        for call in http.get.call_args_list:
            assert call.args[0].startswith("https://tile.openstreetmap.org/")
            assert call.kwargs["headers"]["User-Agent"] == USER_AGENT
            assert call.kwargs["allow_redirects"] is False
        http.get.reset_mock()
        assert render_map(location, http, cache_root=cache) == first
        http.get.assert_not_called()
