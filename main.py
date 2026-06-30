import cv2
import time
import math
import numpy as np

from hand_tracking_module import HandDetector

# pycaw -> Windows ka system audio control karne ke liye
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume


# ---------- STEP 1: Pycaw setup (Windows audio ko "hook" karna) ----------
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume_control = cast(interface, POINTER(IAudioEndpointVolume))


# ---------- STEP 2: Webcam aur Hand Detector ready karo ----------
cam_width, cam_height = 640, 480

cap = cv2.VideoCapture(0)
cap.set(3, cam_width)
cap.set(4, cam_height)

detector = HandDetector(detection_confidence=0.75, max_hands=1)

prev_time = 0  # FPS calculate karne ke liye

# Distance ki min/max range -- ye apne webcam/hath ke hisaab se
# thoda adjust karna pad sakta hai (calibration)
min_distance, max_distance = 25, 140

vol_bar = 400      # screen pe volume bar ki height (visual feedback)
vol_percentage = 0


while True:
    success, frame = cap.read()
    if not success:
        print("Webcam se frame nahi mil raha, check connection.")
        break

    frame = cv2.flip(frame, 1)  # mirror effect, natural lagta hai

    # ---------- STEP 3: Hand detect karo ----------
    frame = detector.find_hands(frame)
    landmark_list = detector.find_position(frame)

    if len(landmark_list) != 0:
        # Thumb tip = id 4, Index tip = id 8
        x1, y1 = landmark_list[4][1], landmark_list[4][2]
        x2, y2 = landmark_list[8][1], landmark_list[8][2]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2  # dono ke beech ka center

        # Visual feedback -- circles aur connecting line
        cv2.circle(frame, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
        cv2.circle(frame, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 255), 3)
        cv2.circle(frame, (cx, cy), 8, (255, 0, 255), cv2.FILLED)

        # ---------- STEP 4: Distance nikalo ----------
        length = math.hypot(x2 - x1, y2 - y1)
        print(length)

        if length > 15:
            vol_bar = np.interp(length, [min_distance, max_distance], [400, 150])
            vol_percentage = np.interp(length, [min_distance, max_distance], [0, 100])
            volume_control.SetMasterVolumeLevelScalar(vol_percentage / 100, None)
        
        if length < min_distance:
            cv2.circle(frame, (cx, cy), 8, (0, 255, 0), cv2.FILLED)

    # ---------- Volume bar UI (sirf visual, koi logic nahi) ----------
    cv2.rectangle(frame, (50, 150), (85, 400), (255, 0, 0), 3)
    cv2.rectangle(frame, (50, int(vol_bar)), (85, 400), (255, 0, 0), cv2.FILLED)
    cv2.putText(frame, f'{int(vol_percentage)} %', (40, 450),
                cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 3)

    # ---------- FPS counter (optional, performance check ke liye) ----------
    curr_time = time.time()
    fps = 1 / (curr_time - prev_time) if prev_time else 0
    prev_time = curr_time
    cv2.putText(frame, f'FPS: {int(fps)}', (480, 50),
                cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 255, 0), 2)

    cv2.imshow("Gesture Volume Controller", frame)

    # 'q' dabane se window band ho jayegi
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()