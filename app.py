from __future__ import annotations

import os

from PyQt6.QtCore import QThread, QTimer
from PyQt6.QtWidgets import QApplication, QMessageBox

from audio_player import AudioPlayer
from config import AppConfig
from detection_worker import DetectionWorker
from monster_window import MonsterState, MonsterWindow
from tray import TrayManager

SOUND_PATH = os.path.join(os.path.dirname(__file__), "assets", "sounds", "monster_roar.wav")


class FocusMonsterApp:
    def __init__(self, qapp: QApplication) -> None:
        self._qapp = qapp
        self._qapp.setQuitOnLastWindowClosed(False)

        self._config = AppConfig.load()
        self._audio = AudioPlayer()

        self._monster = MonsterWindow(self._config.monster.messages)
        self._monster.show()

        self._tray = TrayManager(
            on_start=self.start_monitoring,
            on_stop=self.stop_monitoring,
            on_settings=self.show_settings,
            on_quit=self.quit_app,
        )

        self._thread: QThread | None = None
        self._worker: DetectionWorker | None = None

        self._countdown_timer = QTimer()
        self._countdown_timer.setInterval(1000)
        self._countdown_timer.timeout.connect(self._on_tick)
        self._seconds_looking_down = 0
        self._in_cooldown = False
        self._cooldown_timer = QTimer()
        self._cooldown_timer.setSingleShot(True)
        self._cooldown_timer.timeout.connect(self._end_cooldown)

        if self._config.start_monitoring_on_launch:
            self.start_monitoring()

    def start_monitoring(self) -> None:
        if self._thread and self._thread.isRunning():
            return
        self._seconds_looking_down = 0
        self._in_cooldown = False

        self._thread = QThread()
        self._worker = DetectionWorker(self._config)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.stopped.connect(self._thread.quit)
        self._worker.looking_down.connect(self._on_looking_down)
        self._worker.looking_up.connect(self._on_looking_up)
        self._worker.camera_error.connect(self._on_camera_error)

        self._thread.start()
        self._tray.set_monitoring(True)

    def stop_monitoring(self) -> None:
        self._countdown_timer.stop()
        self._seconds_looking_down = 0
        self._monster.set_state(MonsterState.IDLE)
        if self._worker:
            self._worker.request_stop()
        self._tray.set_monitoring(False)

    def _on_looking_down(self) -> None:
        if self._in_cooldown:
            return
        self._seconds_looking_down = 0
        self._countdown_timer.start()

    def _on_looking_up(self) -> None:
        self._countdown_timer.stop()
        self._seconds_looking_down = 0
        if not self._in_cooldown:
            self._monster.set_state(MonsterState.IDLE)

    def _on_tick(self) -> None:
        if self._in_cooldown:
            self._countdown_timer.stop()
            return
        self._seconds_looking_down += 1
        cfg = self._config.detection

        if self._seconds_looking_down == cfg.warning_duration:
            self._monster.set_state(MonsterState.WARNING)

        if self._seconds_looking_down >= cfg.alert_duration:
            self._monster.set_state(MonsterState.ALERT)
            if self._config.monster.sound_enabled:
                self._audio.play(SOUND_PATH, self._config.monster.sound_volume)
            self._countdown_timer.stop()
            self._in_cooldown = True
            self._cooldown_timer.start(self._config.detection.cooldown_duration * 1000)

    def _end_cooldown(self) -> None:
        self._in_cooldown = False
        self._seconds_looking_down = 0

    def _on_camera_error(self, message: str) -> None:
        self.stop_monitoring()
        box = QMessageBox()
        box.setWindowTitle("Focus Monster — Camera Error")
        box.setText(message)
        box.setIcon(QMessageBox.Icon.Warning)
        box.exec()

    def show_settings(self) -> None:
        from settings_dialog import SettingsDialog
        dialog = SettingsDialog(self._config)
        if dialog.exec():
            self._config.save()
            self._monster.update_messages(self._config.monster.messages)
            # Restart worker to pick up new detection settings
            if self._thread and self._thread.isRunning():
                self.stop_monitoring()
                self.start_monitoring()

    def quit_app(self) -> None:
        self.stop_monitoring()
        if self._thread:
            self._thread.wait(3000)
        self._qapp.quit()
