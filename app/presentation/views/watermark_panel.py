from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QSpinBox, QSlider, QCheckBox, QComboBox, QFrame, QPushButton,
)
from PyQt6.QtCore import Qt, pyqtSignal
from app.domain.models.print_job import WatermarkSettings, WatermarkPosition


class WatermarkPanel(QFrame):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("section")
        self._settings = WatermarkSettings()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(8, 8, 8, 8)

        # Section header with pen icon
        header = QLabel("\u270e  Watermark", objectName="sectionHeader")
        layout.addWidget(header)

        # Helper description
        desc = QLabel("Add a text watermark across each page")
        desc.setObjectName("helperText")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Toggle switch — pill-shaped via objectName
        self._enabled_cb = QCheckBox("  Enable Watermark")
        self._enabled_cb.setObjectName("enableToggle")
        self._enabled_cb.toggled.connect(self._on_changed)
        layout.addWidget(self._enabled_cb)

        # Collapsible content area — all settings live here
        self._content_widget = QWidget()
        content_layout = QVBoxLayout(self._content_widget)
        content_layout.setSpacing(6)
        content_layout.setContentsMargins(0, 4, 0, 0)

        # Text input
        text_label = QLabel("Text")
        text_label.setObjectName("inputLabel")
        content_layout.addWidget(text_label)
        self._text_edit = QLineEdit("DRAFT")
        self._text_edit.setPlaceholderText("Enter watermark text")
        self._text_edit.textChanged.connect(self._on_changed)
        content_layout.addWidget(self._text_edit)

        # Font size + opacity — side by side
        size_layout = QHBoxLayout()
        size_layout.setSpacing(8)
        size_label = QLabel("Font Size")
        size_label.setObjectName("inputLabel")
        size_layout.addWidget(size_label)
        self._size_spin = QSpinBox()
        self._size_spin.setRange(8, 200)
        self._size_spin.setValue(48)
        self._size_spin.valueChanged.connect(self._on_changed)
        size_layout.addWidget(self._size_spin)
        size_layout.addStretch()

        op_label = QLabel("Opacity")
        op_label.setObjectName("inputLabel")
        size_layout.addWidget(op_label)
        self._opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self._opacity_slider.setRange(5, 100)
        self._opacity_slider.setValue(25)
        self._opacity_slider.valueChanged.connect(self._on_changed)
        size_layout.addWidget(self._opacity_slider)

        self._opacity_label = QLabel("25%")
        self._opacity_label.setObjectName("opacityLabel")
        self._opacity_label.setFixedWidth(30)
        self._opacity_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._opacity_slider.valueChanged.connect(
            lambda v: self._opacity_label.setText(f"{v}%")
        )
        size_layout.addWidget(self._opacity_label)
        content_layout.addLayout(size_layout)

        # Position + rotation — side by side
        pos_rot_layout = QHBoxLayout()
        pos_rot_layout.setSpacing(8)

        pos_group = QVBoxLayout()
        pos_group.setSpacing(3)
        pos_label = QLabel("Position")
        pos_label.setObjectName("inputLabel")
        pos_group.addWidget(pos_label)
        self._pos_combo = QComboBox()
        for label in ["Center", "Top Left", "Top Right", "Bottom Left", "Bottom Right", "Tile"]:
            self._pos_combo.addItem(label)
        self._pos_combo.currentIndexChanged.connect(self._on_changed)
        pos_group.addWidget(self._pos_combo)
        pos_rot_layout.addLayout(pos_group)

        rot_group = QVBoxLayout()
        rot_group.setSpacing(3)
        rot_label = QLabel("Rotation")
        rot_label.setObjectName("inputLabel")
        rot_group.addWidget(rot_label)
        self._rotation_spin = QSpinBox()
        self._rotation_spin.setRange(-180, 180)
        self._rotation_spin.setValue(-45)
        self._rotation_spin.setSuffix("\u00b0")
        self._rotation_spin.valueChanged.connect(self._on_changed)
        rot_group.addWidget(self._rotation_spin)
        pos_rot_layout.addLayout(rot_group)

        pos_rot_layout.addStretch()
        content_layout.addLayout(pos_rot_layout)

        # Reset button — danger style
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        clear_btn = QPushButton("Reset to Defaults", objectName="clearButton")
        clear_btn.clicked.connect(self._reset)
        btn_row.addWidget(clear_btn)
        btn_row.addStretch()
        content_layout.addLayout(btn_row)

        self._content_widget.setVisible(False)
        self._enabled_cb.toggled.connect(self._on_enable_toggled)

        layout.addWidget(self._content_widget)

    def _on_enable_toggled(self, checked: bool):
        self._content_widget.setVisible(checked)

    def _on_changed(self):
        self.changed.emit()

    def _reset(self):
        self._text_edit.setText("DRAFT")
        self._size_spin.setValue(48)
        self._opacity_slider.setValue(25)
        self._rotation_spin.setValue(-45)
        self._pos_combo.setCurrentIndex(0)

    def get_settings(self) -> WatermarkSettings:
        positions = [
            WatermarkPosition.CENTER,
            WatermarkPosition.TOP_LEFT,
            WatermarkPosition.TOP_RIGHT,
            WatermarkPosition.BOTTOM_LEFT,
            WatermarkPosition.BOTTOM_RIGHT,
            WatermarkPosition.TILE,
        ]
        return WatermarkSettings(
            text=self._text_edit.text(),
            font_size=self._size_spin.value(),
            opacity=self._opacity_slider.value() / 100.0,
            rotation=float(self._rotation_spin.value()),
            position=positions[self._pos_combo.currentIndex()],
            enabled=self._enabled_cb.isChecked(),
        )

    def set_settings(self, s: WatermarkSettings):
        self._enabled_cb.setChecked(s.enabled)
        self._text_edit.setText(s.text)
        self._size_spin.setValue(s.font_size)
        self._opacity_slider.setValue(int(s.opacity * 100))
        self._rotation_spin.setValue(int(s.rotation))
        positions = [
            WatermarkPosition.CENTER,
            WatermarkPosition.TOP_LEFT,
            WatermarkPosition.TOP_RIGHT,
            WatermarkPosition.BOTTOM_LEFT,
            WatermarkPosition.BOTTOM_RIGHT,
            WatermarkPosition.TILE,
        ]
        if s.position in positions:
            self._pos_combo.setCurrentIndex(positions.index(s.position))
