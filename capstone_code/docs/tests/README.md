# `tests/` — 테스트 스위트

<!-- project-status:2026-10-12:start -->
> 갱신: 2026-10-12 · [진행 현황·확인 범위](../progress_2026-10-12.md)
> 등록 함수 정적 집계와 실행 통과 수를 구분한다. 과거 테스트 수는 해당 코드 버전의 기록이며 실기 성공을 보장하지 않는다.
<!-- project-status:2026-10-12:end -->

2026-12-14 Windows PC에서 Python 3.12.7로 237개를 실행해 모두 통과했다.
위치 시험은 가상 좌표와 모의 HTTP 응답을 사용한다. 실제 장치와 채널 수신 결과는 [실기 기록](../progress_2026-11-06.md)을 참고한다.

## 실행

한 PC에서는 전체 테스트를 한 번에 한 개만 실행한다. 구성요소 검사가 UDP 19100~19102를
공유하므로 여러 복사본을 동시에 실행하면 한쪽에서 패킷을 받지 못할 수 있다.

```bash
python tests/run_all.py       # pytest 없이도 동작
python tests/run_all.py -v    # 전체 스택 트레이스
pytest tests/                 # pytest가 있으면 그대로 동작
```

테스트에는 프로젝트의 실행 패키지가 필요하다. [설치 안내](../../README.md)를 참고한다.

`run_all.py` 는 `test_*` 로 시작하는 모듈 수준 함수를 찾아 실행하는 최소 러너다.

---

## `tests/test_tipover_fsm.py` — 전도 판정 FSM (14종)

**가상 시계를 주입**해 실시간을 기다리지 않는다. 20초짜리 시나리오가 수 ms에 끝난다.

```python
class Rig:
    def feed(self, seconds, accel, roll, pitch, gyro, valid, hz=100)
    def impact(self, g=4.0)
```

| 테스트 | 무엇을 지키는가 |
| :--- | :--- |
| `test_normal_walking_never_triggers` | 정상 보행에서 아무 일도 없다 |
| **`test_impact_while_upright_is_released`** | **기울기 관문** — 없으면 횡단보도에서 신고가 간다 |
| `test_fall_confirmed_when_motionless` | 충격 + 쓰러짐 + 무응답 → 확정 |
| `test_user_cancel_during_asking` | 응답 대기 중 취소 |
| **`test_user_cancel_before_popup_is_not_lost`** | **명령 유실 회귀** — 상태 전이와 같은 틱에 도착해도 유실 안 됨 |
| **`test_movement_releases_but_needs_time_separation`** | **노이즈 2샘플로 전도가 취소되지 않는다** |
| `test_posture_recovery_releases` | 스스로 일어나면 해제 |
| **`test_rearm_cooldown_prevents_repeat_alerts`** | **반복 통보 회귀** |
| `test_sos_bypasses_fsm` | SOS는 판정을 건너뛴다 |
| `test_dead_imu_does_not_advance_fsm` | 죽은 센서로 확정이 나가지 않는다 |
| `test_reset_after_report` | 신고 후 리셋 |
| `test_confirm_sends_exactly_once` | 같은 사고로 두 번 신고하지 않는다 |
| `test_sos_reports_once_with_dead_imu` | IMU 단절 상태의 SOS도 확정 알림 큐에 한 번 등록 |
| `test_confirmed_event_survives_imu_loss_before_delivery` | 확정 직후 IMU가 끊겨도 이미 확정된 신고는 전달 |

**굵게 표시된 4개는 실제로 발생했던 버그의 회귀 테스트다.** 이 테스트가 깨지면
과거 버그가 되살아난 것이므로 반드시 원인을 찾을 것.

---

## `tests/test_components.py` — 구성요소 (19종)

| 영역 | 테스트 |
| :--- | :--- |
| UDP 링크 | 상태 왕복, 명령 3연발 중복 제거, seq 역전 폐기 + 재시작 수용, 링크 끊김 시 값 은닉 |
| NMEA | 체크섬, RTK 품질 파싱, 체크섬 없는 문장 거부, fix 상실 시 좌표 보존 |
| LiDAR | `u16le`/`u12` 언패킹, 체크섬 3종 |
| 경보 | 등급 우선순위, 히스테리시스, 정지 중 무음 |
| 알림 | **플레이스홀더 URL 거부(회귀)**, 디스크 스풀 |
| 배터리 | 전압 곡선 단조성, **측정 불가 시 None 반환(회귀)** |
| 시뮬레이터 | 전 시나리오 출력 범위 검사 |
| 스키마 | 왕복 보존, `tilt_deg` 계산 |

### 타이밍에 흔들리지 않게

```python
def wait_for(predicate, timeout=3.0, interval=0.02)
```

**고정 `sleep` 은 CI에서 반드시 깨진다.** 실제로 한 번 깨져서 이 헬퍼를 도입했다.
새 비동기 테스트를 쓸 때 `time.sleep()` 대신 이것을 쓸 것.

---

## 테스트를 추가할 때

`tests/test_safety_notifications.py`의 10종은 LiDAR 좌우/링크 고장, 비활성 모드,
Discord 봇·웹훅 요청, 429 재시도, 인증 실패 시 스풀 보존, IMU 없는 SOS부터
전송까지의 경로, 비밀값 로그 차단과 리다이렉트 거부를 확인한다.
HTTP는 모의 객체로 대체하므로 실제 메시지를 발송하지 않는다.

- ⚠ **회귀 테스트에는 "무엇이 깨졌었는지"를 docstring에 남길 것.**
  숫자만 있는 테스트는 반년 뒤에 아무도 왜 있는지 모른다.
- ⚠ 포트를 쓰는 테스트는 **실제 포트와 다른 번호**를 쓸 것 (19100번대).
- ⚠ `config` 값을 바꿨으면 테스트 끝에 되돌릴 것. 모듈 전역이라 다음 테스트에 샌다.
- 새 테스트 모듈을 만들면 `run_all.py` 의 `MODULES` 리스트에 추가.

## 현재 러너 등록 모듈

아래는 소스 정적 집계이며 이번 갱신에서 테스트를 실행한 결과가 아니다.

- `test_tipover_fsm`: 14개
- `test_components`: 19개
- `test_safety_notifications`: 10개

기존 14/19/10개 설명은 해당 초기 모듈 구성을 설명한다. 추가 테스트와 현재 집계는 위 목록을 따른다.
