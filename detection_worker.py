from __future__ import annotations

import time
from collections import deque
from statistics import median
from typing import Deque

import cv2
from PyQt6.QtCore import QObject, pyqtSignal

from config import AppConfig
from pose_estimator import PoseEstimator


class DetectionWorker(QObject):
    pose_updated = pyqtSignal(float)
    looking_down = pyqtSignal()
    looking_up = pyqtSignal()
    camera_error = pyqtSignal(str)
    stopped = pyqtSignal()

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self._config = config
        self._running = False

    def request_stop(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        cap = cv2.VideoCapture(self._config.detection.camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not cap.isOpened():
            self.camera_error.emit(
                "Cannot access camera.\n"
                "Go to System Settings → Privacy & Security → Camera\n"
                "and allow access for this application."
            )
            self.stopped.emit()
            return

        estimator = PoseEstimator()
        cfg = self._config.detection
        frame_interval = 1.0 / cfg.detection_fps
        smooth_window: Deque[float] = deque(
            maxlen=max(1, int(cfg.detection_fps * 0.5))
        )
        hysteresis = 5.0
        threshold = cfg.threshold_degrees
        _prev_down = False

        while self._running:
            t0 = time.monotonic()
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            pitch = estimator.estimate(frame)
            if pitch is not None:
                smooth_window.append(pitch)
                smoothed = median(smooth_window)
                self.pose_updated.emit(smoothed)

                # Hysteresis: clear threshold is 5° below trigger threshold
                if smoothed > threshold:
                    is_down = True
                elif smoothed < threshold - hysteresis:
                    is_down = False
                else:
                    is_down = _prev_down  # stay in current state

                if is_down and not _prev_down:
                    self.looking_down.emit()
                elif not is_down and _prev_down:
                    self.looking_up.emit()
                _prev_down = is_down

            elapsed = time.monotonic() - t0
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

        cap.release()
        estimator.close()
        self.stopped.emit()
