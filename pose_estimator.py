from __future__ import annotations

import math
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np

# 6 stable Face Mesh landmark indices for PnP solve
_LANDMARK_INDICES = [1, 152, 263, 33, 61, 291]

# Canonical 3D face model (mm), matching landmark order above
_FACE_3D = np.array(
    [
        [0.0, 0.0, 0.0],       # 1   nose tip
        [0.0, -63.6, -12.5],   # 152 chin
        [-43.3, 32.7, -26.0],  # 263 left eye outer
        [43.3, 32.7, -26.0],   # 33  right eye outer
        [-28.9, -28.9, -24.1], # 61  left mouth corner
        [28.9, -28.9, -24.1],  # 291 right mouth corner
    ],
    dtype=np.float64,
)


class PoseEstimator:
    def __init__(self) -> None:
        self._face_mesh = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

    def estimate(self, frame_bgr: np.ndarray) -> Optional[float]:
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        results = self._face_mesh.process(rgb)

        if not results.multi_face_landmarks:
            return None

        lm = results.multi_face_landmarks[0].landmark
        face_2d = np.array(
            [[lm[i].x * w, lm[i].y * h] for i in _LANDMARK_INDICES],
            dtype=np.float64,
        ).reshape(-1, 1, 2)

        focal = float(w)
        K = np.array(
            [[focal, 0, w / 2.0], [0, focal, h / 2.0], [0, 0, 1]], dtype=np.float64
        )
        dist = np.zeros((4, 1), dtype=np.float64)

        ok, rvec, _ = cv2.solvePnP(
            _FACE_3D, face_2d, K, dist, flags=cv2.SOLVEPNP_ITERATIVE
        )
        if not ok:
            return None

        R, _ = cv2.Rodrigues(rvec)
        sy = math.sqrt(R[0, 0] ** 2 + R[1, 0] ** 2)
        pitch = math.atan2(-R[2, 0], sy)
        return math.degrees(pitch)  # positive = head tilted forward/down

    def close(self) -> None:
        self._face_mesh.close()


if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    estimator = PoseEstimator()
    print("Press Ctrl+C to quit. Tilt head forward to see pitch go positive.")
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
            pitch = estimator.estimate(frame)
            label = f"pitch: {pitch:.1f}°" if pitch is not None else "no face"
            print(f"\r{label}          ", end="", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        estimator.close()
