"""설정된 Discord 채널에 명시적인 시험 메시지 한 건 전송. 스풀은 읽지 않는다."""
import argparse
import getpass
import pathlib
import sys
import warnings

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import console
import config
import notifier
from tools.pc_location import get_location, validate_location


def fetch_map_image(location):
    """Fetch surrounding tiles only on request; draw the exact marker locally."""
    try:
        from tools.map_preview import render_map
        return render_map(location, http=notifier.requests)
    except (ImportError, OSError, ValueError):
        return None


def prompt_bot_settings():
    """이번 실행에만 적용한다. 토큰을 파일이나 환경변수에 저장하지 않는다."""
    channel = input("시험용 텍스트 채널 ID: ").strip()
    if not (channel.isascii() and channel.isdigit() and int(channel) > 0):
        print("채널 ID는 양의 정수여야 합니다. 서버 ID가 아닌 채널 ID를 복사하세요.")
        return False
    try:
        # 숨김 입력을 지원하지 않는 콘솔에서는 평문 입력으로 전환하지 않는다.
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            token = getpass.getpass("봇 토큰 (화면에 표시되지 않음): ").strip()
    except getpass.GetPassWarning:
        print("숨김 입력을 사용할 수 없습니다. 대화형 터미널에서 직접 실행하세요.")
        return False
    if not token or any(c.isspace() for c in token):
        print("봇 토큰이 비었거나 공백이 있습니다. 'Bot ' 접두사 없이 입력하세요.")
        return False
    config.NOTIFY_BACKEND = "bot"
    config.DISCORD_CHANNEL_ID = channel
    config.DISCORD_BOT_TOKEN = token
    print(f"시험 대상 채널 ID: {channel}. 실제 사고가 아닌 연결 시험 메시지를 보냅니다.")
    return True


def main():
    console.setup()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--send", action="store_true", help="테스트 채널로 메시지 전송")
    ap.add_argument("--prompt", action="store_true", help="채널 ID와 봇 토큰을 이번 실행에만 입력")
    ap.add_argument("--secrets-file", help="보호된 장치 웹훅 설정 파일")
    ap.add_argument("--gps-location", action="store_true", help="Pi 실제 GPS 위치 첨부")
    ap.add_argument("--location", action="store_true", help="Windows PC 위치와 지도 링크 포함 (조회 실패 시 전송 중단)")
    ap.add_argument("--map-image", action="store_true", help="지도 이미지 첨부 (--location 또는 --gps-location 필요)")
    args = ap.parse_args()
    if args.location and args.gps_location:
        ap.error("--location과 --gps-location은 함께 사용할 수 없습니다")
    if args.map_image and not (args.location or args.gps_location):
        ap.error("--map-image는 --location 또는 --gps-location과 함께 사용하세요")
    if not args.send:
        ap.error("전송하려면 --send를 지정하세요")
    if args.prompt and args.secrets_file:
        ap.error("--prompt와 --secrets-file은 함께 사용할 수 없습니다")
    if args.secrets_file:
        from webhook_settings import load_webhook
        try:
            config.WEBHOOK_URL = load_webhook(args.secrets_file)
            config.NOTIFY_BACKEND = "webhook"
        except (OSError, ValueError):
            print("보호된 웹훅 설정을 읽지 못했습니다. 저장 상태와 권한을 확인하세요.")
            return 1
    location = None
    if args.location:
        print("Windows 위치를 조회합니다. 최대 25초가 걸릴 수 있습니다.")
        try:
            location = get_location()
        except ValueError as exc:
            print(str(exc))
            print("위치 시험 메시지를 전송하지 않았습니다.")
            return 1
    if args.prompt:
        if not notifier.REQUESTS_AVAILABLE:
            print("requests가 설치된 Python으로 실행하세요. 아직 입력하거나 전송하지 않았습니다.")
            return 1
        try:
            if not prompt_bot_settings():
                return 1
        except (EOFError, KeyboardInterrupt):
            print("\n시험을 취소했습니다. 메시지를 전송하지 않았습니다.")
            return 1
    if not notifier.is_configured():
        print("Discord 설정 또는 requests 설치를 확인하세요. 비밀값은 출력하지 않습니다.")
        return 1
    if location:
        try:
            location = validate_location(dict(location, ok=True))
        except ValueError as exc:
            print(str(exc))
            return 1
    notifier._log = lambda msg, level="INFO": print(level, msg, flush=True)
    payload = {
        "content": "🧪 [연결 시험] 보행기 Discord 신고 연결 확인 — 실제 사고가 아닙니다.",
        "allowed_mentions": {"parse": []},
    }
    image_bytes = None
    if location:
        lat, lon = location["latitude"], location["longitude"]
        accuracy = location["accuracy_m"]
        payload["content"] = "🧪 [PC 위치 시험] 실제 사고가 아닙니다."
        payload["embeds"] = [{
            "title": "시험용 Windows PC 위치",
            "description": "Windows 위치 서비스 추정값입니다. GPS 측정 여부와 실제 오차는 확인되지 않았습니다.",
            "color": 3447003,
            "fields": [
                {"name": "위도 / 경도", "value": f"{lat:.7f}, {lon:.7f}"},
                {"name": "서비스 보고 정확도", "value": f"{accuracy:.0f} m" if accuracy is not None else "알 수 없음"},
                {"name": "측정 시각 (UTC)", "value": location["timestamp"]},
                {"name": "지도", "value": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}"},
            ],
        }]
        if args.map_image:
            print("tile.openstreetmap.org에서 주변 지도 타일을 받아 PC에서 위치 핀을 그립니다.")
            image_bytes = fetch_map_image(location)
            if image_bytes and image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                payload["embeds"][0]["image"] = {"url": "attachment://map.png"}
                payload["embeds"][0]["footer"] = {"text": "© OpenStreetMap contributors · 핀은 추정 위치, 원은 서비스 보고 정확도 범위"}
                payload["attachments"] = [{"id": 0, "filename": "map.png",
                                            "description": "Windows 위치 서비스가 추정한 PC 위치 지도"}]
            else:
                image_bytes = None
                payload["embeds"][0]["fields"].append({
                    "name": "지도 이미지", "value": "이미지를 가져오지 못했습니다. 위 지도 링크를 이용하세요.",
                })
                print("지도 이미지 조회 실패. 위치 텍스트와 지도 링크를 전송합니다.")
            try:
                validate_location(dict(location, ok=True))
            except ValueError as exc:
                print(str(exc))
                return 1
    if args.gps_location:
        from gps_map import read_pi_fix, render_map, test_payload
        try:
            print("Pi GPS 위치를 기다립니다. 최대 15초.", flush=True)
            fix = read_pi_fix()
            if args.map_image:
                print("표시할 위치의 지도 이미지를 준비합니다.", flush=True)
                image_bytes = render_map(fix.lat, fix.lon)
            payload = test_payload(fix, with_image=bool(image_bytes))
        except (OSError, ValueError):
            print("GPS 위치 또는 지도 이미지를 확인하지 못했습니다. 기존 안전감시 종료/위성 수신/인터넷을 확인하세요. 전송하지 않았습니다.")
            return 1
    ok = (notifier._post_with_retry(payload, image_bytes=image_bytes)
          if image_bytes else notifier._post_with_retry(payload))
    print("Discord 전송 성공 — 채널에서 시험 메시지를 확인하세요." if ok else "Discord 전송 실패")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
