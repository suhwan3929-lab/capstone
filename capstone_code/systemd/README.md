# Pi와 Jetson 자동 실행

Pi 안전 감시는 부팅할 때 서비스로 시작하고 GUI는 데스크톱 로그인 후 열린다.
Jetson은 두 LiDAR의 드라이버와 브리지를 서비스로 실행한다.
[Pi 실기 기록](../docs/progress_2026-11-06.md)과 [Jetson 설정 기록](../docs/jetson_setup_20261105.md)을 참고한다.

## 현재 설치기로 GUI만 자동 실행

라이다 점군 화면을 먼저 검증하고 IMU/GPS·안전 감시는 나중에 설정할 때 사용한다.
실제 Pi 계정과 저장소 경로를 확인한 다음 실행한다.

```bash
sudo python3 /home/yu/capstone/capstone_code/systemd/install_autostart.py pi --user yu --project-dir /home/yu/capstone/capstone_code --gui-only
```

`--gui-only`는 GUI 시작 스크립트와 바탕화면 자동 실행 항목만 설치하고,
안전 감시 서비스 파일이나 활성화 상태를 변경하지 않는다. 기존 GUI 파일은 백업한다.
기존 `walker-ui.service`가 있으면 다음 부팅에서 GUI가 중복 실행되지 않도록 비활성화한다.
현재 실행 중인 프로그램은 시작하거나 종료하지 않는다.
GUI는 바탕화면 로그인 때 실행되므로 전원 투입만으로 표시하려면 Ubuntu 자동 로그인이 필요하다.
라이다 USB·IMU/GPS·UDP 거리 설정을 검증한 후에만 `--gui-only` 없이 전체 설치를 진행한다.
`--no-alert`는 부저/LED 설정이며 Discord 전송을 끄는 옵션은 아니다.

## 전체 설치와 확인

두 보드에서 저장소의 capstone_code 폴더로 이동한다. 현재 사용자, 코드 경로, Pi 유선 IP와
USB 별칭을 확인한다. 두 서비스 계정에는 dialout 권한이 필요하다.
Pi는 /opt/walker/venv/bin/python, SIM_MODE=False, LIDAR_SOURCE="udp"를 확인한다.
Jetson은 d2_ws 및 walker_bridge_ws에 ROS 2 패키지가 설치돼 있어야 한다.

아래는 각 보드에서 생성될 설정을 확인하는 예시다. 실제 계정·경로·주소에 맞춘 뒤
출력에서 실행 명령과 대상 폴더를 확인한다. 설치할 때만 해당 명령에서 `--dry-run`을 빼고 sudo로 실행한다.

```bash
# Pi
python3 systemd/install_autostart.py pi --user yu --project-dir "$PWD" --dry-run
# Jetson
python3 systemd/install_autostart.py jetson --user walker --pi-host 192.168.10.2 --dry-run
```

설치기는 기존 설정을 /var/backups/walker-autostart 아래에 백업한 뒤 다음 부팅부터 서비스를 활성화한다.
Pi의 부저와 LED를 사용하려면 GPIO 설정을 확인하고 설치할 때 `--enable-alerts`를 지정한다.
외부 알림은 /etc/walker/secrets.env와 알림 설정에 따라 동작한다.
실제 채널 수신은 [Discord 시험](../docs/discord_receiver_check.md)으로 확인한다.

## 재부팅 후 검사

- Pi에서 `systemctl is-active walker-safety.service`와 `journalctl -u walker-safety.service -b -n 40`을 확인한다.
  로그인 후 GUI가 한 개만 열리고 센서 정보가 갱신되는지 확인한다.
- Jetson에서 `systemctl is-active walker-lidar.service`와 `journalctl -u walker-lidar.service -b -n 40`을 확인한다.
  두 USB 별칭의 접근 권한과 Pi의 좌우 점군 갱신을 확인한다.
- 실행 중인 서비스와 같은 USB를 사용하는 프로그램을 동시에 실행하지 않는다.
  GUI 재시작 중에도 안전 감시 서비스가 계속 실행되는지 확인한다.

자동 시작을 해제하려면 해당 보드에서 `sudo systemctl disable walker-safety.service` 또는
`sudo systemctl disable walker-lidar.service`를 사용한다. Pi GUI는 로그인 계정의
`~/.config/autostart/walker-ui.desktop`에서 `X-GNOME-Autostart-enabled=false`로 변경한다.
