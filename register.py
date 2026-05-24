import cv2
import face_recognition
import pickle
import os

# Folder to save encodings
ENCODINGS_FILE = "encodings/faces.pkl"

def register_face(name):
    print(f"[INFO] Starting camera for: {name}")
    cap = cv2.VideoCapture(0)  # 0 = default webcam

    print("[INFO] Press 'S' to capture your face, 'Q' to quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Camera not found")
            break

        cv2.imshow("Register Face - Press S to capture", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('s'):
            # Detect face in frame
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            boxes = face_recognition.face_locations(rgb_frame)

            if not boxes:
                print("[WARNING] No face detected. Try again.")
                continue

            # Get face encoding
            encoding = face_recognition.face_encodings(rgb_frame, boxes)[0]

            # Load existing encodings if any
            if os.path.exists(ENCODINGS_FILE):
                with open(ENCODINGS_FILE, "rb") as f:
                    data = pickle.load(f)
            else:
                data = {"names": [], "encodings": []}

            # Add new face
            data["names"].append(name)
            data["encodings"].append(encoding)

            # Save back
            with open(ENCODINGS_FILE, "wb") as f:
                pickle.dump(data, f)

            print(f"[SUCCESS] Face registered for: {name}")
            break

        elif key == ord('q'):
            print("[INFO] Quit without saving.")
            break

    cap.release()
    cv2.destroyAllWindows()

# Run it
if __name__ == "__main__":
    person_name = input("Enter your name: ")
    register_face(person_name)