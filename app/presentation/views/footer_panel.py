from PyQt6.QtWidgets import (
    QVBoxLayout, QCheckBox, QLabel, QFrame, QPushButton, QHBoxLayout,
)
from PyQt6.QtCore import Qt, pyqtSignal
from app.domain.models.print_job import FooterMeta


class FooterPanel(QFrame):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("section")
        self._settings = FooterMeta()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(8, 8, 8, 8)

        # Section header with info icon
        header = QLabel("\u2139\ufe0f  Footer Information", objectName="sectionHeader")
        layout.addWidget(header)

        # Helper description
        desc = QLabel("Add system information to the bottom of each page")
        desc.setObjectName("helperText")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Toggle switch — pill-shaped via objectName
        self._enabled_cb = QCheckBox("  Enable Footer")
        self._enabled_cb.setObjectName("enableToggle")
        self._enabled_cb.toggled.connect(self._on_changed)
        layout.addWidget(self._enabled_cb)

        # Collapsible content area — all checkboxes live here
        self._content_widget = QFrame()
        self._content_widget.setObjectName("")
        content_layout = QVBoxLayout(self._content_widget)
        content_layout.setSpacing(4)
        content_layout.setContentsMargins(0, 4, 0, 0)

        self._computer_cb = QCheckBox("Computer Name")
        self._computer_cb.setChecked(True)
        self._computer_cb.toggled.connect(self._on_changed)
        content_layout.addWidget(self._computer_cb)

        self._user_cb = QCheckBox("User Name")
        self._user_cb.setChecked(True)
        self._user_cb.toggled.connect(self._on_changed)
        content_layout.addWidget(self._user_cb)

        self._timestamp_cb = QCheckBox("Timestamp (date & time)")
        self._timestamp_cb.setChecked(True)
        self._timestamp_cb.toggled.connect(self._on_changed)
        content_layout.addWidget(self._timestamp_cb)

        self._ip_cb = QCheckBox("IP Address")
        self._ip_cb.toggled.connect(self._on_changed)
        content_layout.addWidget(self._ip_cb)

        self._os_cb = QCheckBox("Operating System")
        self._os_cb.toggled.connect(self._on_changed)
        content_layout.addWidget(self._os_cb)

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
        self._computer_cb.setChecked(True)
        self._user_cb.setChecked(True)
        self._timestamp_cb.setChecked(True)
        self._ip_cb.setChecked(False)
        self._os_cb.setChecked(False)

    def get_settings(self) -> FooterMeta:
        return FooterMeta(
            include_computer_name=self._computer_cb.isChecked(),
            include_user_name=self._user_cb.isChecked(),
            include_timestamp=self._timestamp_cb.isChecked(),
            include_ip=self._ip_cb.isChecked(),
            include_os=self._os_cb.isChecked(),
            enabled=self._enabled_cb.isChecked(),
        )

    def set_settings(self, s: FooterMeta):
        self._enabled_cb.setChecked(s.enabled)
        self._computer_cb.setChecked(s.include_computer_name)
        self._user_cb.setChecked(s.include_user_name)
        self._timestamp_cb.setChecked(s.include_timestamp)
        self._ip_cb.setChecked(s.include_ip)
        self._os_cb.setChecked(s.include_os)
