from __future__ import annotations

import os
import random
from enum import Enum, auto
from typing import List

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QMovie, QColor, QPainter, QPainterPath
from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
GIF_PATH = os.path.join(ASSETS_DIR, "images", "monster.gif")


class MonsterState(Enum):
    IDLE = auto()
    WARNING = auto()
    ALERT = auto()


class MonsterWindow(QWidget):
    def __init__(self, messages: List[str]) -> None:
        super().__init__()
        self._messages = messages
        self._state = MonsterState.IDLE
        self._setup_window()
        self._setup_ui()
        self._position_bottom_right()

    def _setup_window(self) -> None:
        # Tool flag can cause the window to hide on macOS when app loses focus;
        # use WindowStaysOnTopHint alone for reliable always-visible overlay.
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(220, 280)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # Speech bubble label
        self._bubble = QLabel("")
        self._bubble.setWordWrap(True)
        self._bubble.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._bubble.setStyleSheet(
            "QLabel {"
            "  background-color: #FFFFFF;"
            "  color: #222222;"
            "  border-radius: 12px;"
            "  padding: 8px 10px;"
            "  font-size: 13px;"
            "  font-weight: bold;"
            "}"
        )
        self._bubble.hide()
        layout.addWidget(self._bubble)

        # Monster GIF
        self._gif_label = QLabel()
        self._gif_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._gif_label.setFixedSize(180, 180)
        # Ensure the label itself doesn't draw its own opaque background
        self._gif_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._movie = QMovie(GIF_PATH)
        self._movie.setScaledSize(self._gif_label.size())
        self._gif_label.setMovie(self._movie)
        self._movie.start()
        layout.addWidget(self._gif_label)

    def _position_bottom_right(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        margin = 16
        x = geo.x() + geo.width() - self.width() - margin
        y = geo.y() + geo.height() - self.height() - margin
        self.move(x, y)

    def paintEvent(self, event) -> None:
        # Paint a dark semi-transparent rounded card as the window background
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0.0, 0.0, float(self.width()), float(self.height()), 18.0, 18.0)
        painter.fillPath(path, QColor(30, 30, 30, 210))

    def showEvent(self, event) -> None:
        # Re-position after show in case geometry changed
        self._position_bottom_right()
        super().showEvent(event)

    def set_state(self, state: MonsterState) -> None:
        if self._state == state:
            return
        self._state = state

        if state == MonsterState.IDLE:
            self._bubble.hide()
            self._bubble.setText("")
        elif state == MonsterState.WARNING:
            msg = random.choice(self._messages) if self._messages else "Hey! Focus! 👀"
            self._bubble.setText(msg)
            self._bubble.show()
        elif state == MonsterState.ALERT:
            if not self._bubble.isVisible():
                msg = random.choice(self._messages) if self._messages else "FOCUS!!"
                self._bubble.setText(msg)
                self._bubble.show()

    def update_messages(self, messages: List[str]) -> None:
        self._messages = messages
