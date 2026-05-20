from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QDialogButtonBox, QComboBox
)
from PyQt5.QtCore import Qt
from pathlib import Path

class AutoSortPreviewDialog(QDialog):
    def __init__(self, files, suggestions, category_manager, parent=None):
        super().__init__(parent)
        self.files = files
        self.suggestions = suggestions  # dict: filepath -> category_name
        self.category_manager = category_manager
        self.setWindowTitle("Review Auto-Sort Assignments")
        self.setMinimumWidth(700)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Table: File | Suggested Category (editable)
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["File", "Category"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)

        categories = [cat.name for cat in self.category_manager.get_all()]
        self.table.setRowCount(len(self.files))

        for row, filepath in enumerate(self.files):
            name = Path(filepath).name
            file_item = QTableWidgetItem(name)
            file_item.setFlags(file_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 0, file_item)

            suggested = self.suggestions.get(filepath, "Uncategorized")
            combo = QComboBox()
            combo.addItems(categories)
            idx = combo.findText(suggested)
            if idx >= 0:
                combo.setCurrentIndex(idx)
            self.table.setCellWidget(row, 1, combo)

        layout.addWidget(self.table)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def get_assignments(self):
        assignments = []
        for row, filepath in enumerate(self.files):
            combo = self.table.cellWidget(row, 1)
            category_name = combo.currentText()
            assignments.append((filepath, category_name))
        return assignments