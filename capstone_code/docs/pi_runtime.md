# Pi 실행 환경과 GUI 첫 실행

<!-- project-status:2026-10-12:start -->
> 갱신: 2026-10-12 · [진행 현황·확인 범위](progress_2026-10-12.md)
> Ubuntu SSH·APT 잠금·GUI 없는 실행 조건을 반영했다. 절차 안내와 장치 접속/실행 성공 기록을 구분한다.
<!-- project-status:2026-10-12:end -->

2026-10-05 사용자 확인: Ubuntu Pi의 Python 3.12.3, `DISPLAY=:0`.
시스템 Python에 tkinter, pyserial, requests가 설치되어 있고 numpy와 tkintermapview는 없다.
`/opt/walker/venv/bin/python`도 아직 없다. 설치 경로는 `/opt/walker/capstone_code`, 현재 사용자는 `yu`다.

2026-10-05 확인된 Python 3.12를 기본 실행 환경으로 사용한다. PC의 회귀 테스트 57개는 Python 3.12.14에서 통과했지만,
Pi의 Python 3.12.3 및 실제 GUI 실행은 아래 절차로 따로 확인한다.

## 0. 접속·업데이트 선행 확인

위 패키지/경로 상태는 2026-10-05 기록이다. 2026-10-12에 Pi에 직접 접속해 다시 확인한 결과가 아니다.
[Ubuntu SSH와 APT 잠금](remote_access.md), [Git 업데이트 확인](git_update.md)을 먼저 확인한다.
SSH에서는 아래 안전 감시 명령만 실행한다. GUI는 데스크톱 세션에서 실행한다.
Pi의 GUI/RDP 터미널에서는 기존 GUI 명령을 사용한다.

## 1. 가상환경과 GUI 실행용 패키지

Pi GUI 원격 화면의 터미널에서 순서대로 실행한다. 가상환경은 `yu` 계정으로 생성하며,
패키지 설치와 GUI 실행에는 sudo를 붙이지 않는다.

```bash
cd /opt/walker/capstone_code
sudo apt update
sudo apt install -y python3-venv python3-tk
sudo install -d -o yu -g yu /opt/walker/venv
python3 -m venv /opt/walker/venv
/opt/walker/venv/bin/python -m pip install pyserial requests numpy pillow tkintermapview
```

가상환경은 시스템 Python의 패키지와 기본적으로 분리되므로 pyserial과 requests도 그 안에 설치한다.
tkinter는 현재 시스템 Python의 표준 라이브러리 구성에서 사용한다.
참고: [Python venv 문서](https://docs.python.org/3.12/library/venv.html), [NumPy 설치 안내](https://numpy.org/install/).

이 단계는 센서 통신·GUI 실행용이다. GPIO 부저·진동·버튼과 I²C, 분석 도구 패키지는
해당 하드웨어 또는 분석 단계에서 추가한다.

## 2. 로그 폴더와 설치 확인

기본 설정 `LOG_DIR = "logs"`를 기준으로 현재 사용자가 CSV를 쓸 수 있는 폴더를 준비한다.
전체 저장소의 소유권을 변경할 필요는 없다. config_local.py에서 LOG_DIR을 따로 바꿨다면 그 경로에 맞춰 준비한다.

```bash
sudo install -d -o yu -g yu /opt/walker/capstone_code/logs
/opt/walker/venv/bin/python - <<'PY'
import sys
import tkinter
import serial
import requests
import numpy
import PIL
import tkintermapview
import config

print("Python:", sys.version.split()[0])
print("실행 파일:", sys.executable)
print("로그 폴더:", config.LOG_DIR)
print("실행 패키지 확인: PASS")
PY
```

## 3. 외부 알림 없는 정상 보행 시뮬레이션

기존 안전 감시와 GUI가 실행 중이라면 같은 프로그램을 중복 실행하지 않는다.
아래 폴더는 초기 설치 예시다. 실제 사용 중인 저장소의 capstone_code 폴더에서 실행한다.

```bash
cd /opt/walker/capstone_code
/opt/walker/venv/bin/python safety_monitor.py --sim --scenario normal_walk --no-alert --no-notify
```

별도 데스크톱 터미널에서 같은 폴더로 이동한 뒤 아래 명령으로 GUI를 연다.

```bash
/opt/walker/venv/bin/python ui.py
```

가상 센서 값이 갱신되는지 확인하고 각 터미널에서 Ctrl+C로 종료한다.
실제 장치를 연결할 때는 [무선 IMU 설정](wireless_imu.md)과 [Pi 단독 시험](offline_sensor_gui_check.md)을 따른다.
전체 연결과 부팅 절차는 [자동 실행 안내](../systemd/README.md)를 참고한다.
