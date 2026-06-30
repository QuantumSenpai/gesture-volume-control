# Gesture Volume Controller — Project Log / Chat Export
**Project:** Gesture Volume Controller (OpenCV + MediaPipe + Pycaw)
**OS:** Windows | **IDE:** VS Code | **Python:** 3.11.9

---

## 1. Project Folder Structure

```
Gesture_Volume_Controller/
├── .venv/                     # virtual environment (already created & working)
├── main.py                    # main control flow
├── hand_tracking_module.py    # HandDetector class (MediaPipe wrapper)
└── requirements.txt           # pinned dependencies
```

---

## 2. Final `requirements.txt` (IMPORTANT — versions are pinned, do not change)

```
opencv-python
mediapipe==0.10.14
numpy
pycaw==20230407
comtypes
```

⚠️ Latest versions of `mediapipe` (0.10.35) and `pycaw` (20240210) BROKE the legacy API used in this code. Had to downgrade both. Do NOT `pip install --upgrade` these two without re-checking.

---

## 3. `hand_tracking_module.py` (full code — working)

```python
"""
hand_tracking_module.py
------------------------
Reusable HandDetector class using MediaPipe.
Detects hand landmarks (21 points) from a webcam frame.
"""

import cv2
import mediapipe as mp


class HandDetector:
    def __init__(self, detection_confidence=0.7, tracking_confidence=0.7, max_hands=1):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.results = None

    def find_hands(self, frame, draw=True):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(rgb_frame)

        if self.results.multi_hand_landmarks:
            for hand_landmarks in self.results.multi_hand_landmarks:
                if draw:
                    self.mp_draw.draw_landmarks(
                        frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                    )
        return frame

    def find_position(self, frame, hand_index=0):
        landmark_list = []

        if self.results.multi_hand_landmarks:
            try:
                target_hand = self.results.multi_hand_landmarks[hand_index]
            except IndexError:
                return landmark_list

            height, width, _ = frame.shape
            for idx, lm in enumerate(target_hand.landmark):
                cx, cy = int(lm.x * width), int(lm.y * height)
                landmark_list.append([idx, cx, cy])

        return landmark_list
```

---

## 4. `main.py` (full code — working, detection confirmed via screenshot)

```python
"""
main.py
--------
Gesture Volume Controller
Thumb aur Index finger ke beech ki distance naap kar
Windows ka system volume control karta hai.

Flow:
1. Webcam se frames lo
2. HandDetector se hand detect karo
3. Thumb tip (id=4) aur Index tip (id=8) ke coordinates nikalo
4. Euclidean distance nikalo (math.hypot)
5. np.interp se distance ko volume range me map karo
6. pycaw se system volume set karo
"""

import cv2
import time
import math
import numpy as np

from hand_tracking_module import HandDetector

from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume


# ---------- STEP 1: Pycaw setup ----------
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume_control = cast(interface, POINTER(IAudioEndpointVolume))

vol_range = volume_control.GetVolumeRange()
min_vol, max_vol = vol_range[0], vol_range[1]


# ---------- STEP 2: Webcam + Detector ----------
cam_width, cam_height = 640, 480

cap = cv2.VideoCapture(0)
cap.set(3, cam_width)
cap.set(4, cam_height)

detector = HandDetector(detection_confidence=0.75, max_hands=1)

prev_time = 0
min_distance, max_distance = 20, 200

vol_bar = 400
vol_percentage = 0


while True:
    success, frame = cap.read()
    if not success:
        print("Webcam se frame nahi mil raha, check connection.")
        break

    frame = cv2.flip(frame, 1)

    frame = detector.find_hands(frame)
    landmark_list = detector.find_position(frame)

    if len(landmark_list) != 0:
        x1, y1 = landmark_list[4][1], landmark_list[4][2]
        x2, y2 = landmark_list[8][1], landmark_list[8][2]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

        cv2.circle(frame, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
        cv2.circle(frame, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 255), 3)
        cv2.circle(frame, (cx, cy), 8, (255, 0, 255), cv2.FILLED)

        length = math.hypot(x2 - x1, y2 - y1)

        vol = np.interp(length, [min_distance, max_distance], [min_vol, max_vol])
        vol_bar = np.interp(length, [min_distance, max_distance], [400, 150])
        vol_percentage = np.interp(length, [min_distance, max_distance], [0, 100])

        volume_control.SetMasterVolumeLevel(vol, None)

        if length < min_distance:
            cv2.circle(frame, (cx, cy), 8, (0, 255, 0), cv2.FILLED)

    cv2.rectangle(frame, (50, 150), (85, 400), (255, 0, 0), 3)
    cv2.rectangle(frame, (50, int(vol_bar)), (85, 400), (255, 0, 0), cv2.FILLED)
    cv2.putText(frame, f'{int(vol_percentage)} %', (40, 450),
                cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 3)

    curr_time = time.time()
    fps = 1 / (curr_time - prev_time) if prev_time else 0
    prev_time = curr_time
    cv2.putText(frame, f'FPS: {int(fps)}', (480, 50),
                cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 255, 0), 2)

    cv2.imshow("Gesture Volume Controller", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
```

---

## 5. Issues Faced & Fixes (chronological)

| # | Error | Cause | Fix |
|---|-------|-------|-----|
| 1 | `AttributeError: 'AudioDevice' object has no attribute 'Activate'` | Latest pycaw (20240210) changed internal API — `GetSpeakers()` returns a wrapper object, not raw COM device | `pip uninstall pycaw -y` → `pip install pycaw==20230407` |
| 2 | `AttributeError: module 'mediapipe' has no attribute 'solutions'` | Latest mediapipe (0.10.35) removed legacy `mp.solutions` API, moved to new Tasks API | `pip uninstall mediapipe -y` → `pip install mediapipe==0.10.14` |
| 3 | Hand detection works perfectly (landmarks, line, % bar all moving — confirmed at 68% in screenshot), but **laptop's actual system volume does not change** | Suspected: pycaw is targeting wrong/non-default audio output device, OR Windows-level volume lock/issue unrelated to code | **UNRESOLVED — currently debugging.** Confirmed `AudioUtilities.GetSpeakers()` returns a valid `IMMDevice` COM pointer (not null) — so pycaw is finding *a* device. Next step pending: user needs to test if dragging the **taskbar volume slider manually** changes laptop volume or not, to isolate whether this is a Windows audio settings issue or a pycaw/code issue. **Answer not yet received from user.** |

---

## 6. Current Status / Where We Left Off

- Code runs without crashing.
- Webcam opens, hand tracking works, purple landmarks + line + blue volume bar + percentage all update correctly in real time (confirmed via screenshot, showed 68%).
- **Problem:** Real laptop speaker volume is NOT changing even though the on-screen bar/percentage moves correctly.
- **Next diagnostic step (not yet done by user):** Click the taskbar speaker icon (bottom-right of Windows, near WiFi/battery), manually drag that volume slider, and check:
  - (a) Does manual slider change laptop volume? → If NO, the issue is Windows audio settings (wrong default device, vendor software lock, etc.) — NOT a code problem.
  - (b) Does manual slider work fine, but only Python's `SetMasterVolumeLevel` fails silently? → Then we need to add debug prints / check exceptions around that call, and possibly check `AudioUtilities.GetAllDevices()` to find and explicitly target the correct default output device instead of relying on `GetSpeakers()`.

### Likely next code-side fix if (b) is confirmed:
```python
# Debug: list all audio devices to find correct default
devices_list = AudioUtilities.GetAllDevices()
for d in devices_list:
    print(d.FriendlyName, d.id)
```
This helps confirm whether `GetSpeakers()` is grabbing the laptop's internal speaker or some other registered output device (HDMI, virtual cable, etc.).

---

## 7. How to Resume

1. Open VS Code in `Gesture_Volume_Controller` folder.
2. Activate venv: `venv\Scripts\activate` (should show `(.venv)` prefix).
3. Confirm interpreter selected is the venv one (`Ctrl+Shift+P` → Python: Select Interpreter).
4. Run: `python main.py`
5. To exit: click on webcam window → press `q`, or `Ctrl+C` in terminal.
6. Continue debugging from Section 6 above — answer the taskbar slider test question first.

---

## 8. Conceptual Notes (user is ~50% vibe-coding, building real understanding alongside)

- `np.interp(value, [in_min, in_max], [out_min, out_max])` — linearly maps a value from one range into another. Used 3 times here: once for actual system volume (dB range), once for the visual bar height (pixel range), once for the % display (0-100).
- pycaw wraps Windows COM `IAudioEndpointVolume` interface — `SetMasterVolumeLevel` expects dB values (negative numbers, e.g. -65.25 to 0.0), NOT percentages directly.
- Library version pinning (`==`) is critical — two separate breakages in this session (pycaw, mediapipe) were both caused by installing "latest" instead of a known-working pinned version. This is a good real-world lesson for reproducibility, worth remembering for CV/interview discussions on dependency management.
