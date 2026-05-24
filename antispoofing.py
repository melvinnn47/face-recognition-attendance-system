import cv2
import numpy as np

# Eye aspect ratio threshold - below this = eyes closed
EAR_THRESHOLD = 0.25
# Number of frames eyes must be closed to count as a blink
BLINK_FRAMES = 2

def eye_aspect_ratio(eye_points):
    """Calculate Eye Aspect Ratio (EAR) to detect blinks"""
    # Vertical distances
    A = np.linalg.norm(eye_points[1] - eye_points[5])
    B = np.linalg.norm(eye_points[2] - eye_points[4])
    # Horizontal distance
    C = np.linalg.norm(eye_points[0] - eye_points[3])
    ear = (A + B) / (2.0 * C)
    return ear

def get_eye_points(landmarks, eye_indices):
    """Extract eye landmark coordinates"""
    return np.array([(landmarks.part(i).x, landmarks.part(i).y) 
                     for i in eye_indices], dtype=np.float64)

class LivenessDetector:
    def __init__(self):
        import dlib
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor(
            "antispoofing_model/shape_predictor_68_face_landmarks.dat"
        )
        # dlib 68-point landmark indices for eyes
        self.LEFT_EYE  = list(range(42, 48))
        self.RIGHT_EYE = list(range(36, 42))

        self.blink_count = 0
        self.frame_counter = 0
        self.is_live = False

    def detect(self, frame):
        """Returns (is_live, blink_count, message)"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.detector(gray)

        if len(faces) == 0:
            return False, self.blink_count, "No face detected"

        shape = self.predictor(gray, faces[0])

        left_eye  = get_eye_points(shape, self.LEFT_EYE)
        right_eye = get_eye_points(shape, self.RIGHT_EYE)

        left_ear  = eye_aspect_ratio(left_eye)
        right_ear = eye_aspect_ratio(right_eye)
        avg_ear   = (left_ear + right_ear) / 2.0

        if avg_ear < EAR_THRESHOLD:
            self.frame_counter += 1
        else:
            if self.frame_counter >= BLINK_FRAMES:
                self.blink_count += 1
            self.frame_counter = 0

        # Person is live after 2 blinks
        if self.blink_count >= 2:
            self.is_live = True

        msg = f"Blinks: {self.blink_count}/2 - {'LIVE ✓' if self.is_live else 'Blink to verify...'}"
        return self.is_live, self.blink_count, msg