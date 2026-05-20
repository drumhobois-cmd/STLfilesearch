from PyQt5.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QPushButton, QCheckBox,
    QHBoxLayout, QFileDialog, QComboBox, QDialogButtonBox
)
from PyQt5.QtCore import Qt


class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Settings")
        self.init_ui()

    def init_ui(self):
        layout = QFormLayout(self)

        # Theme selection
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["light", "dark"])
        self.theme_combo.setCurrentText(self.settings.theme)
        layout.addRow("Theme:", self.theme_combo)

        # Default destination folder
        self.dest_edit = QLineEdit(self.settings.get("default_destination", ""))
        self.dest_edit.setPlaceholderText("Default destination for virtual categories")
        dest_layout = QHBoxLayout()
        dest_layout.addWidget(self.dest_edit)
        dest_btn = QPushButton("Browse...")
        dest_btn.clicked.connect(self.browse_dest)
        dest_layout.addWidget(dest_btn)
        layout.addRow("Default Destination:", dest_layout)

        # Auto-sort enabled
        self.auto_sort_check = QCheckBox()
        self.auto_sort_check.setChecked(self.settings.get("auto_sort_enabled", True))
        layout.addRow("Enable Auto-suggest:", self.auto_sort_check)

        # Show 3D preview
        self.show_3d_check = QCheckBox()
        self.show_3d_check.setChecked(self.settings.get("show_3d_preview", True))
        layout.addRow("Show 3D Preview:", self.show_3d_check)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)

    def browse_dest(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Default Destination")
        if folder:
            self.dest_edit.setText(folder)

    def accept(self):
        self.settings.set("theme", self.theme_combo.currentText())
        self.settings.set("default_destination", self.dest_edit.text())
        self.settings.set("auto_sort_enabled", self.auto_sort_check.isChecked())
        self.settings.set("show_3d_preview", self.show_3d_check.isChecked())
        self.settings.save()
        super().accept()
