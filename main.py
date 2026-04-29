import cv2
import numpy as np
import serial
import time
import os

import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ================== CEK MODEL ==================
MODEL_PATH = 'D:/Muhammad_Ikram_Kamil/KULIAH/KULIAH_SEMESTER_4/SISTEM MIKROPROSESOR/DrowsyGuard/face_landmarker.task'

if not os.path.exists(MODEL_PATH):
    print("❌ Model tidak ditemukan!")
    exit()
else:
    print("✅ Model ditemukan")

# ================== ARDUINO ==================
try:
    arduino = serial.Serial('COM3', 9600)
    time.sleep(2)
    print("✅ Arduino terhubung")
except:
    print("⚠️ Arduino tidak terhubung")
    arduino = None

# ================== KAMERA IP ==================
cap = cv2.VideoCapture("http://10.102.247.145:8080/video")
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

if not cap.isOpened():
    print("❌ Gagal konek ke IP Webcam")
    exit()
else:
    print("✅ Kamera terhubung")

# ================== MEDIAPIPE ==================
base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    num_faces=1
)
detector = vision.FaceLandmarker.create_from_options(options)

# ================== INDEX MATA ==================
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

# ================== FUNGSI EAR ==================
def EAR(eye_points, landmarks, w, h):
    pts = []
    for p in eye_points:
        lm = landmarks[p]
        x, y = int(lm.x * w), int(lm.y * h)
        pts.append((x, y))

    A = np.linalg.norm(np.array(pts[1]) - np.array(pts[5]))
    B = np.linalg.norm(np.array(pts[2]) - np.array(pts[4]))
    C = np.linalg.norm(np.array(pts[0]) - np.array(pts[3]))

    return (A + B) / (2.0 * C)

# ================== GAMBAR MATA ==================
def draw_eye(frame, eye_points, landmarks, w, h, color):
    pts = []

    for p in eye_points:
        lm = landmarks[p]
        x, y = int(lm.x * w), int(lm.y * h)
        pts.append((x, y))

        cv2.circle(frame, (x, y), 2, (0,255,255), -1)

    for i in range(len(pts)):
        cv2.line(frame, pts[i], pts[(i+1)%len(pts)], color, 1)

    x_coords = [p[0] for p in pts]
    y_coords = [p[1] for p in pts]

    cv2.rectangle(frame,
                  (min(x_coords), min(y_coords)),
                  (max(x_coords), max(y_coords)),
                  color, 1)

# ================== PARAMETER ==================
EAR_THRESHOLD = 0.23
FRAME_LIMIT = 15
counter = 0
drowsy = False

# ================== LOOP ==================
while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Frame gagal dibaca")
        break

    frame = cv2.resize(frame, (640, 480))
    h, w, _ = frame.shape

    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame)
    result = detector.detect(mp_image)

    if result.face_landmarks:
        lm = result.face_landmarks[0]

        leftEAR = EAR(LEFT_EYE, lm, w, h)
        rightEAR = EAR(RIGHT_EYE, lm, w, h)
        ear = (leftEAR + rightEAR) / 2.0

        # warna berubah
        color = (0,255,0) if not drowsy else (0,0,255)

        # gambar mata
        draw_eye(frame, LEFT_EYE, lm, w, h, color)
        draw_eye(frame, RIGHT_EYE, lm, w, h, color)

        # logika kantuk
        if ear < EAR_THRESHOLD:
            counter += 1
            if counter >= FRAME_LIMIT:
                drowsy = True
        else:
            counter = 0
            drowsy = False

        # tampilkan EAR
        cv2.putText(frame, f"EAR: {ear:.2f}", (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)

    # ================== OUTPUT ==================
    if drowsy:
        if arduino:
            arduino.write(b'1')
        cv2.putText(frame, "NGANTUK!", (20, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)
    else:
        if arduino:
            arduino.write(b'0')
        cv2.putText(frame, "AMAN", (20, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,0,0), 3)

    cv2.imshow("Drowsy Detection", frame)

    if cv2.waitKey(1) == 27:
        break

# ================== CLEANUP ==================
cap.release()
cv2.destroyAllWindows()

if arduino:
    arduino.close()