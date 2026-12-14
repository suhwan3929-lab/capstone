# 고령자 보행기 안전 보조 시스템

Jetson은 ROS 2 LiDAR 처리, Raspberry Pi는 Python 안전 감시와 1024×600 가로 대시보드를 담당한다.
게시 기준 브랜치는 **main**이다. GitHub 코드 반영과 실제 장치 적용은 각각 확인한다.

## 2026-12-14 최종 코드 정리

Jetson은 좌우 CygLiDAR D2의 거리 요약과 전방 3D 점군을 Pi로 보낸다.
Pi는 화면 표시와 안전 감시를 별도 프로세스로 실행한다. 센서는 지면과 평행하게 설치하며,
3D 점군은 사용자가 가려진 전방을 화면으로 확인하는 데 쓴다.

| 기능 | 구현 및 확인 범위 |
| --- | --- |
| 전방 표시 | 거리 요약 UDP 9100, 표시 전용 점군 UDP 9103. 정면 화면의 좌우 방향을 보정했다. |
| 전도 의심·SOS | IMU 입력, 사용자 응답과 신고 처리 경로를 PC에서 시험했다. 실물 보행기 장착 보정과 실제 GUI SOS 수신은 추가 확인이 필요하다. |
| 위치 알림 | Pi GPS와 Windows 위치 시험을 구분한다. PC는 위치가 유효할 때만 전송하며 지도 이미지 생성 실패 시 좌표와 링크를 사용한다. |
| 전원 | Pi와 Jetson에 각각 보조배터리를 사용한다. 잔량 통신과 자동 종료는 비활성 상태다. |

**PC 검증** · Windows, Python 3.12.7에서 `capstone_code` 폴더의 `python tests/run_all.py -v`로 237개 통과, 0개 실패.
위치 및 Discord 시험은 모의 응답을 사용했다.

**장치 기록** · 11월에 양쪽 점군 표시와 유선 재연결, GPS·IMU 수신, 웹훅 문자와 GPS 지도 수신,
재부팅 후 Pi 안전 서비스 동작을 확인했다. USB 장치를 제거한 뒤 화면이 복구됐으나 저전압 원인은 미확정이다.
전체 장치 연결 상태의 반복 기동과 장시간 운용은 추가 시험이 필요하다.
[Jetson 설정과 시험](capstone_code/docs/jetson_setup_20261105.md) · [Pi 실기 기록](capstone_code/docs/progress_2026-11-06.md)

### 실행 안내

- [Pi 환경 준비](capstone_code/docs/pi_runtime.md) · [부팅 시 자동 실행](capstone_code/systemd/README.md)
- [무선 IMU 설정](capstone_code/docs/wireless_imu.md) · [외부 발송 없이 센서 점검](capstone_code/docs/offline_sensor_gui_check.md)
- [Windows 위치 시험](capstone_code/docs/discord_receiver_check.md) · [Pi GPS 지도 시험](capstone_code/docs/webhook_gps_map_test.md)
- [배터리 계측 범위](capstone_code/docs/battery.md) · [전력계 기반 잔량 추정 계획](capstone_code/docs/power_meter_estimation.md)

저장소의 기본 IMU 설정은 기존 유선 장치용 `wired` / 115200이다. 무선 V6 시험 장치는
[설정 예제](capstone_code/config_local.py.example)를 참고해 `config_local.py`에 `wireless` / 921600,
채널 100, ID 0, `IMU_CONFIGURE_ON_CONNECT = False`를 지정한다.

## 2026-11-06 장치 점검 기록

[후속 트러블슈팅 18개 사례](capstone_code/docs/troubleshooting_history_20261106.md)에 문제별 증상과 확인 결과를 기록했다.

## 2026-11-04 GUI·LiDAR 변경

- 정면 3D 기본 화면, 2px 점, 고정 투영, 확대 눈금 1/5/10cm, 큰 시계.
- Jetson 왼쪽 채널 0·오른쪽 채널 1. Windows USB 시험도 기본 0/1.
- Jetson→Pi 표시 전용 UDP 9103은 프레임당 최대 9,600 유효점, 센서별 최대 10Hz.
  0.05~2.0m 유효점만 보내며 누락·손상 프레임은 표시하지 않는다. 기존 안전 거리 UDP 9100은 유지한다.
- **Pi 수신기를 먼저 업데이트하고 Jetson 패키지를 재빌드·재시작한다.**
  기존 고정 IP를 유지하며 `config_local.py`에 `UDP_PREVIEW_BIND`를 Pi의 현재 유선 IPv4로 한 번 지정한다. pull만으로 실제 실행 폴더/ROS 설치본이 갱신되는지 확인해야 한다.

[장치별 적용·예상 결과·롤백](capstone_code/docs/deploy_gui_channels.md)을 따른다.
사용자는 USB 채널 0/1 분리 후 간섭 감소를 확인했다고 보고했다.
이 게시본의 PC 테스트는 실제 Pi·Jetson 배포나 센서 정확도 검증을 뜻하지 않는다.

## 실행과 기록

- [최신 진행 현황: 2026-11-06](capstone_code/docs/progress_2026-11-06.md)
- [후속 트러블슈팅 18개 사례: 2026-11-06](capstone_code/docs/troubleshooting_history_20261106.md)
- [후속 트러블슈팅 HTML](capstone_code/docs/troubleshooting_history_20261106.html)
- [이전 트러블슈팅 26개 사례: 2026-11-05](capstone_code/docs/troubleshooting_history_20261105.md)
- [소프트웨어 구조·기본 실행](capstone_code/README.md)
- [3D 점군·전송 형식](capstone_code/docs/lidar_3d_preview.md)
- [Windows 두 USB 센서 시험](capstone_code/docs/usb_3d_pc_test.md)
- [재시작 복구·3D 수신 상태](capstone_code/docs/recovery_and_3d_status.md)
- [GUI 상태·SOS 표시](capstone_code/docs/gui_status_update.md)
- [사고 후 감시 재개](capstone_code/docs/incident_recovery.md)
- [Ubuntu SSH·APT 잠금 해결](capstone_code/docs/remote_access.md)
- [Git 업데이트와 코드 버전 확인](capstone_code/docs/git_update.md)
- [이전 진행 기록: 2026-10-18](capstone_code/docs/progress_2026-10-18.md)
- [단계별 최종 시험](최종%20테스트.md)

개인 설정, 인증정보, 실행 로그, 원본 센서 캡처와 Python 가상환경은 각 장치에서 관리한다.
