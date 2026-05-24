from attendance import init_db, mark_attendance
import cv2
import face_recognition
import pickle
import os
from datetime import datetime
from antispoofing import LivenessDetector

ENCODINGS_FILE = "encodings/faces.pkl"

def load_encodings():
    if not os.path.exists(ENCODINGS_FILE):
        print("[ERROR] No encodings found. Run register.py first.")
        return None
    with open(ENCODINGS_FILE, "rb") as f:
        return pickle.load(f)

def recognize_faces():
    data = load_encodings()
    if data is None:
        return

    print("[INFO] Starting webcam... Press 'Q' to quit")
    cap = cv2.VideoCapture(0)

    # One liveness detector per session
    liveness = LivenessDetector()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Camera not accessible")
            break

        # --- Liveness Check ---
        is_live, blink_count, liveness_msg = liveness.detect(frame)

        color = (0, 255, 0) if is_live else (0, 165, 255)
        cv2.putText(frame, liveness_msg, (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        # Only recognize if person is verified live
        if is_live:
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            boxes = face_recognition.face_locations(rgb_small)
            encodings = face_recognition.face_encodings(rgb_small, boxes)

            for encoding, box in zip(encodings, boxes):
                matches = face_recognition.compare_faces(data["encodings"], encoding, tolerance=0.5)
                name = "Unknown"

                if True in matches:
                    matched_indexes = [i for i, m in enumerate(matches) if m]
                    face_distances = face_recognition.face_distance(data["encodings"], encoding)
                    best_match = min(matched_indexes, key=lambda i: face_distances[i])
                    name = data["names"][best_match]

                mark_attendance(name)

                top, right, bottom, left = [v * 4 for v in box]
                box_color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), box_color, 2)
                cv2.rectangle(frame, (left, bottom - 30), (right, bottom), box_color, cv2.FILLED)
                cv2.putText(frame, name, (left + 6, bottom - 6),
                            cv2.FONT_HERSHEY_DUPLEX, 0.7, (255, 255, 255), 1)
        else:
            cv2.putText(frame, "Liveness check required", (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

        # Timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, timestamp, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        cv2.imshow("Face Recognition - Press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    recognize_faces()