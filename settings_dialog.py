from __future__ import annotations

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPlainTextEdit,
    QSlider,
    QSpinBox,
    QVBoxLayout,
)
from PyQt6.QtCore import Qt

from config import AppConfig

_SENSITIVITY_MAP = {"Low (25°)": 25.0, "Medium (20°)": 20.0, "High (15°)": 15.0}


class SettingsDialog(QDialog):
    def __init__(self, config: AppConfig, parent=None) -> None:
        super().__init__(parent)
        self._config = config
        self.setWindowTitle("Focus Monster — Settings")
        self.setMinimumWidth(380)
        self._build_ui()
        self._load_values()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(12)

        # Detection group
        det_box = QGroupBox("Detection")
        det_form = QFormLayout(det_box)

        self._sensitivity = QComboBox()
        self._sensitivity.addItems(list(_SENSITIVITY_MAP.keys()))
        det_form.addRow("Sensitivity:", self._sensitivity)

        self._warning_spin = QSpinBox()
        self._warning_spin.setRange(1, 60)
        self._warning_spin.setSuffix(" sec")
        det_form.addRow("Show message after:", self._warning_spin)

        self._alert_spin = QSpinBox()
        self._alert_spin.setRange(5, 300)
        self._alert_spin.setSuffix(" sec")
        det_form.addRow("Play sound after:", self._alert_spin)

        self._camera_combo = QComboBox()
        for i in range(4):
            self._camera_combo.addItem(f"Camera {i}", i)
        det_form.addRow("Camera:", self._camera_combo)

        root.addWidget(det_box)

        # Sound group
        snd_box = QGroupBox("Sound")
        snd_form = QFormLayout(snd_box)

        self._sound_check = QCheckBox("Enable sound")
        snd_form.addRow(self._sound_check)

        self._volume_slider = QSlider(Qt.Orientation.Horizontal)
        self._volume_slider.setRange(0, 100)
        self._volume_label = QLabel("80%")
        self._volume_slider.valueChanged.connect(
            lambda v: self._volume_label.setText(f"{v}%")
        )
        snd_form.addRow("Volume:", self._volume_slider)
        snd_form.addRow("", self._volume_label)

        root.addWidget(snd_box)

        # Messages group
        msg_box = QGroupBox("Custom Messages (one per line)")
        msg_layout = QVBoxLayout(msg_box)
        self._messages_edit = QPlainTextEdit()
        self._messages_edit.setFixedHeight(120)
        msg_layout.addWidget(self._messages_edit)
        root.addWidget(msg_box)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _load_values(self) -> None:
        cfg = self._config

        # Sensitivity — find closest match
        closest = "Medium (20°)"
        for label, deg in _SENSITIVITY_MAP.items():
            if abs(deg - cfg.detection.threshold_degrees) < 3:
                closest = label
                break
        idx = self._sensitivity.findText(closest)
        if idx >= 0:
            self._sensitivity.setCurrentIndex(idx)

        self._warning_spin.setValue(cfg.detection.warning_duration)
        self._alert_spin.setValue(cfg.detection.alert_duration)

        cam_idx = self._camera_combo.findData(cfg.detection.camera_index)
        if cam_idx >= 0:
            self._camera_combo.setCurrentIndex(cam_idx)

        self._sound_check.setChecked(cfg.monster.sound_enabled)
        self._volume_slider.setValue(int(cfg.monster.sound_volume * 100))
        self._messages_edit.setPlainText("\n".join(cfg.monster.messages))

    def _save(self) -> None:
        cfg = self._config

        cfg.detection.threshold_degrees = _SENSITIVITY_MAP.get(
            self._sensitivity.currentText(), 20.0
        )
        cfg.detection.warning_duration = self._warning_spin.value()
        cfg.detection.alert_duration = self._alert_spin.value()
        cfg.detection.camera_index = self._camera_combo.currentData()

        cfg.monster.sound_enabled = self._sound_check.isChecked()
        cfg.monster.sound_volume = self._volume_slider.value() / 100.0

        raw = self._messages_edit.toPlainText().strip()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
        if lines:
            cfg.monster.messages = lines

        self.accept()
