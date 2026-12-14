# 젯슨 설정 및 검증 정리

기록일: 2026-11-05. 이후 IMU·GPS 변경은 [11월 6일 실기 기록](progress_2026-11-06.md)을 참고한다. 사용자 실행 결과와 실물 사진을 기준으로 정리했다.
설정 등록, 실제 동작 확인, 추가 검증 대기를 구분한다.

## 1. 장치 역할과 현재 확인 범위

- Jetson: CygLiDAR D2 두 대의 드라이버, 거리 요약 및 3D 점군 UDP 송신.
- Raspberry Pi: 7인치 GUI 표시. IMU·GPS와 안전감시는 후속 설정 대상.
- 확인됨: 좌우 장치 고정 이름, 채널 0/1 시작 요청, 실제 양쪽 점군 수신.
- 확인됨: 두 장치 유선 고정 IP 적용, 유선 경로와 실제 GUI 표시.
- 확인됨: `walker-lidar.service` 등록 후 `enabled`, `active (running)`.
- 재부팅 후 확인: 현재 부팅 로그에서 두 드라이버 시작, 채널 0/1 요청과
  `192.168.10.2:9100` 송신이 표시됐고 사용자가 정상 작동을 보고했다.
- 랜선 복구 확인: 사용자가 직결 랜선 재연결 후 점군이 자동 복귀한다고 보고했다.
- 추가 확인: Wi-Fi 부재 기동, 장시간 구동과 안전감시를 포함한 통합 시험.
- 별도 잔여 사항: Pi 재부팅 때 화면이 검어 모니터 전원 재연결 후 복구됨.
  이 현상의 원인이나 무인 부팅의 완전한 성공은 아직 확정하지 않았다.

## 2. 고정 유선망

| 항목 | Jetson | Raspberry Pi |
| --- | --- | --- |
| 계정 | `walker` | `yu` |
| 유선 인터페이스 | `enP8p1s0` | `eth0` |
| 유선 주소 | `192.168.10.1/24` | `192.168.10.2/24` |
| NetworkManager 프로필 | `walker-direct` | `walker-direct` |

두 프로필은 수동 IPv4, 자동 연결, 우선순위 100으로 생성했다.
유선 기본 게이트웨이는 설정하지 않았고 IPv4 `never-default=yes`, IPv6는 비활성화했다.
인터넷·PC 원격 접속은 Wi-Fi를 사용한다. Wi-Fi IP는 DHCP 주소이므로 고정 주소로 취급하지 않는다.
다른 Wi-Fi가 `192.168.10.0/24`를 사용하면 유선 전용 대역과의 중복을 확인한다.

## 3. 실행 파일과 데이터 경로

- Git 저장소: `/home/walker/capstone`, `suhwan3929-lab/capstone`의 `main`.
- 제조사 ROS 작업 공간: `/home/walker/d2_ws`.
- 브리지 작업 공간: `/home/walker/walker_bridge_ws`.
- 실제 브리지 소스: `/home/walker/walker_bridge_ws/src/walker_lidar`.
- 설치된 시작 스크립트: `/usr/local/libexec/walker/start-jetson.sh`.
- 좌우 장치 이름: `/dev/lidar_left`, `/dev/lidar_right`.
- 채널 요청: 왼쪽 0, 오른쪽 1. 제조사 시작 로그에서 확인했다.
- 송신 대상: `pi_host:=192.168.10.2`.
- 거리 요약: UDP 9100. 3D 표시: UDP 9103.
- Pi의 `config_local.py`: `UDP_PREVIEW_BIND = "192.168.10.2"`.

Git 폴더와 실제 브리지 소스는 별도 복사본이다.
Jetson ROS 코드가 바뀌면 pull만으로 끝내지 않고 실제 패키지 반영·빌드가 필요하다.
제조사 작업 공간, 가상환경, 장치 규칙, 로컬 설정과 백업 폴더는 보존한다.
확인된 기존 패키지 백업은 `/home/walker/walker_lidar-backup-20261105-162952`다.

## 4. 평소 관리 명령 — Jetson에서 실행

```bash
systemctl is-enabled walker-lidar.service
systemctl status walker-lidar.service --no-pager
journalctl -u walker-lidar.service -b -n 30 --no-pager
```

재시작과 중지:

```bash
sudo systemctl restart walker-lidar.service
sudo systemctl stop walker-lidar.service
```

서비스와 수동 `ros2 launch`를 동시에 실행하면 같은 USB 포트를 중복 사용한다.
운용 시에는 서비스를 사용한다. 서비스는 두 USB 별칭의 접근 가능 여부를 최대 30초 기다리고,
시작 실패나 프로세스 종료 후 다시 시도하도록 구성했다.

## 5. 재부팅 결과와 남은 실기 확인

1. Pi GUI를 켜 둔 상태에서 Jetson을 재부팅한다.
2. Jetson에 재접속해 `enabled`와 `active (running)`을 확인한다.
3. `ip -4 route get 192.168.10.2`에 `dev enP8p1s0 src 192.168.10.1`이 나오는지 확인한다.
4. 수동 ROS 실행 없이 Pi의 양쪽 점군이 다시 표시되는지 확인한다.
5. 이어서 유선 분리·재연결과 Wi-Fi 부재 동작을 확인한다. 원격 접속 복구 경로를 먼저 준비한다.

2026-11-05 재부팅 후 사용자가 현재 부팅 로그와 정상 작동을 보고했다.
로그에서 두 드라이버·브리지 시작, 채널 0/1 요청과 유선 대상 주소를 확인했다.
랜선 분리·재연결 시험 뒤 사용자가 수동 실행 없이 자동 복귀한다고 확인했다.
점군 소거의 정확한 시간이나 복구 지연은 별도로 계측하지 않았다.
Wi-Fi 없는 기동과 장시간 운용은 후속 통합 검증 항목으로 남긴다.

## 6. IMU·GPS 인계

- 사용자 확인: GPS 보드 모델은 `UB-ZED03`.
- GPS 통신 확인: Pi에서 u-blox `1546:01a9`, `/dev/ttyACM0`으로 인식됐고
  NMEA 45개가 모두 체크섬 정상으로 수신됐다.
- GPS 고정 설정 확인: 기존 udev 별칭 `/dev/walker_gps`와 USB 포트 이동 후 동작을 확인했다.
  `config_local.py`에 `GPS_PORT="/dev/walker_gps"`, `GPS_BAUD=115200`을 저장하고
  해당 설정을 사용하는 무결성 검사에서 `GPS_DATA_OK`가 출력됐다.
- 실내 시험에서는 GGA 품질 0, 측위 사용 위성 0, RMC 상태 V였다.
  안테나는 연결되어 있으며 실제 위치 확정은 하늘이 보이는 환경에서 별도로 확인한다.
- IMU: 모델명 미확인. 같은 제조사의 상위 모델일 가능성이라는 사용자 설명이 있으며,
  센서·수신기의 정확한 모델, 연결 방식, 데이터 형식을 확인한 뒤 설정한다.
- 센서는 Pi에서 한 개씩 연결해 USB 식별값과 실제 수신 데이터를 확인한다.
- `ttyUSB0`/`ttyACM0` 번호를 모델이나 고정 장치 이름으로 단정하지 않는다.
- 현재 게시본 IMU 드라이버는 9개 필드 유선 형식을 가정한다. 작업 폴더에는 별도의 무선 대응 코드가
  있지만 게시본과 차이가 있으므로 새 IMU 모델·실제 데이터 확인 없이 그대로 적용하지 않는다.
- 안전감시, 전도 판정, SOS와 외부 알림의 실제 동작 확인은 별도 단계다.
  GUI의 ‘모니터 연결 끊김’은 안전감시 상태 수신을 뜻하며 3D 표시와 구분한다.
