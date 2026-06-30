import cv2
import mediapipe as mp


class HandDetector:
    def __init__(self, detection_confidence=0.7, tracking_confidence=0.7, max_hands=1):
        # MediaPipe ka Hands solution load kar rahe hai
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
        """
        Frame ko BGR se RGB me convert karke MediaPipe ko deta hai
        (kyuki OpenCV BGR use karta hai, MediaPipe RGB chahta hai).
        Agar draw=True hai to landmarks aur connections frame pe draw kar deta hai.
        """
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
        """
        Ek hath ke saare 21 landmarks ki pixel-coordinates (x, y) list me return karta hai.
        Format: [[id, x, y], [id, x, y], ...]

        Important IDs jo humein chahiye:
        - id 4  -> Thumb tip
        - id 8  -> Index finger tip
        """
        landmark_list = []

        if self.results.multi_hand_landmarks:
            try:
                target_hand = self.results.multi_hand_landmarks[hand_index]
            except IndexError:
                return landmark_list

            height, width, _ = frame.shape
            for idx, lm in enumerate(target_hand.landmark):
                # lm.x aur lm.y 0-1 ke beech normalized hote hai,
                # unhe actual pixel coordinates me convert kar rahe hai
                cx, cy = int(lm.x * width), int(lm.y * height)
                landmark_list.append([idx, cx, cy])

        return landmark_list