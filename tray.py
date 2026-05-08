from __future__ import annotations

import os
from typing import Callable

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

TRAY_ICON_PATH = os.path.join(os.path.dirname(__file__), "assets", "images", "tray_icon.png")


class TrayManager:
    def __init__(
        self,
        on_start: Callable,
        on_stop: Callable,
        on_settings: Callable,
        on_quit: Callable,
    ) -> None:
        self._tray = QSystemTrayIcon()
        self._tray.setIcon(QIcon(TRAY_ICON_PATH))
        self._tray.setToolTip("Focus Monster")

        menu = QMenu()

        title = menu.addAction("Focus Monster")
        title.setEnabled(False)

        self._status_action = menu.addAction("◌ Status: Stopped")
        self._status_action.setEnabled(False)
        menu.addSeparator()

        self._start_action = menu.addAction("Start Monitoring")
        self._start_action.triggered.connect(on_start)

        self._stop_action = menu.addAction("Stop Monitoring")
        self._stop_action.triggered.connect(on_stop)
        self._stop_action.setEnabled(False)
        menu.addSeparator()

        settings_action = menu.addAction("Settings...")
        settings_action.triggered.connect(on_settings)
        menu.addSeparator()

        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(on_quit)

        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_activated)
        self._on_settings = on_settings
        self._tray.show()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._on_settings()

    def set_monitoring(self, active: bool) -> None:
        if active:
            self._status_action.setText("● Status: Monitoring")
            self._tray.setToolTip("Focus Monster — monitoring active")
        else:
            self._status_action.setText("◌ Status: Stopped")
            self._tray.setToolTip("Focus Monster — stopped")
        self._start_action.setEnabled(not active)
        self._stop_action.setEnabled(active)
