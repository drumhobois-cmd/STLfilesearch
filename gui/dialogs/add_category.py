from typing import Optional

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QTextEdit, QPushButton, QColorDialog,
    QFileDialog, QMessageBox, QCheckBox, QLabel,
    QListWidget, QListWidgetItem, QDialogButtonBox,
    QGroupBox, QTabWidget, QWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QComboBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

from config.categories import Category, AutoSortRule, RuleType


class AddCategoryDialog(QDialog):
    def __init__(self, category_manager, parent=None, category: Optional[Category] = None):
        super().__init__(parent)
        self.category_manager = category_manager
        self.category = category
        self.setWindowTitle("Add Category" if not category else "Edit Category")
        self.setMinimumWidth(450)
        self.init_ui()
        if category:
            self.load_category(category)

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs for Basic settings and Auto-sort rules
        tabs = QTabWidget()
        layout.addWidget(tabs)

        # Basic Tab
        basic_tab = QWidget()
        basic_layout = QFormLayout(basic_tab)

        self.name_edit = QLineEdit()
        basic_layout.addRow("Name:", self.name_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(60)
        basic_layout.addRow("Description:", self.description_edit)

        self.folder_path_edit = QLineEdit()
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(self.folder_path_edit)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_folder)
        folder_layout.addWidget(browse_btn)
        basic_layout.addRow("Folder Path:", folder_layout)

        self.virtual_checkbox = QCheckBox("Virtual only (no folder sync)")
        self.virtual_checkbox.toggled.connect(self.toggle_folder_visible)
        basic_layout.addRow("", self.virtual_checkbox)

        color_layout = QHBoxLayout()
        self.color_button = QPushButton()
        self.color_button.setFixedSize(50, 25)
        self.color_button.setStyleSheet("background-color: #3498db; border: 1px solid #ccc;")
        self.color_button.clicked.connect(self.choose_color)
        color_layout.addWidget(self.color_button)
        color_layout.addWidget(QLabel("Category Color"))
        color_layout.addStretch()
        basic_layout.addRow("", color_layout)

        tabs.addTab(basic_tab, "Basic")

        # Auto-sort Rules Tab
        rules_tab = QWidget()
        rules_layout = QVBoxLayout(rules_tab)

        rules_layout.addWidget(QLabel("Auto-sort rules (applied in order):"))

        self.rules_table = QTableWidget()
        self.rules_table.setColumnCount(3)
        self.rules_table.setHorizontalHeaderLabels(["Type", "Pattern", "Action"])
        self.rules_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.rules_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.rules_table.setSelectionBehavior(QTableWidget.SelectRows)
        rules_layout.addWidget(self.rules_table)

        rules_btn_layout = QHBoxLayout()
        add_rule_btn = QPushButton("Add Rule")
        add_rule_btn.clicked.connect(self.add_rule)
        rules_btn_layout.addWidget(add_rule_btn)

        edit_rule_btn = QPushButton("Edit Rule")
        edit_rule_btn.clicked.connect(self.edit_rule)
        rules_btn_layout.addWidget(edit_rule_btn)

        remove_rule_btn = QPushButton("Remove Rule")
        remove_rule_btn.clicked.connect(self.remove_rule)
        rules_btn_layout.addWidget(remove_rule_btn)

        rules_btn_layout.addStretch()
        rules_layout.addLayout(rules_btn_layout)

        tabs.addTab(rules_tab, "Auto-sort Rules")

        # Dialog buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

        self.setLayout(layout)

    def load_category(self, category: Category):
        self.name_edit.setText(category.name)
        self.description_edit.setPlainText(category.description)
        self.folder_path_edit.setText(category.folder_path or "")
        self.virtual_checkbox.setChecked(category.virtual)
        self.current_color = QColor(category.icon_color)
        self.update_color_button()

        # Load rules
        self.rules = category.rules.copy() if category.rules else []
        self.refresh_rules_table()

    def toggle_folder_visible(self, virtual: bool):
        self.folder_path_edit.setEnabled(not virtual)
        # Find browse button and toggle it
        for child in self.folder_path_edit.parent().findChildren(QPushButton):
            if child.text() == "Browse...":
                child.setEnabled(not virtual)
                break

    def choose_color(self):
        color = QColorDialog.getColor(
            QColor(self.current_color) if hasattr(self, 'current_color') else QColor("#3498db"),
            self,
            "Select Category Color"
        )
        if color.isValid():
            self.current_color = color
            self.update_color_button()

    def update_color_button(self):
        if hasattr(self, 'current_color'):
            self.color_button.setStyleSheet(
                f"background-color: {self.current_color.name()}; border: 1px solid #ccc;"
            )

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Category Folder")
        if folder:
            self.folder_path_edit.setText(folder)

    def add_rule(self):
        self.edit_rule_dialog()

    def edit_rule(self):
        selected = self.rules_table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        rule = self.rules[row]
        self.edit_rule_dialog(rule, row)

    def edit_rule_dialog(self, rule: Optional[dict] = None, index: Optional[int] = None):
        dialog = QDialog(self)
        dialog.setWindowTitle("Edit Rule" if rule else "Add Rule")
        layout = QFormLayout(dialog)

        type_combo = QComboBox()
        type_combo.addItems(["Filename Pattern", "Metadata Condition"])
        layout.addRow("Type:", type_combo)

        pattern_edit = QLineEdit(rule.get("pattern", "") if rule else "")
        layout.addRow("Pattern / Field:", pattern_edit)

        value_edit = QLineEdit(str(rule.get("value", "")) if rule else "")
        layout.addRow("Value:", value_edit)

        field_combo = QComboBox()
        field_combo.addItems(["author", "triangle_count", "solid_name"])
        layout.addRow("Metadata Field:", field_combo)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addRow(button_box)

        # Set current values if editing
        if rule:
            type_idx = 0 if rule.get("type") == RuleType.FILENAME_PATTERN.value else 1
            type_combo.setCurrentIndex(type_idx)
            field_combo.setEnabled(type_idx == 1)
            if rule.get("field"):
                idx = field_combo.findText(rule["field"])
                if idx >= 0:
                    field_combo.setCurrentIndex(idx)
            value_edit.setText(str(rule.get("value", "")))

        def update_field_visibility():
            field_combo.setEnabled(type_combo.currentIndex() == 1)

        type_combo.currentIndexChanged.connect(update_field_visibility)
        update_field_visibility()

        if dialog.exec_():
            rule_type = RuleType.FILENAME_PATTERN.value if type_combo.currentIndex() == 0 else RuleType.METADATA_CONDITION.value
            new_rule = {
                "type": rule_type,
                "pattern": pattern_edit.text(),
                "value": value_edit.text(),
                "field": field_combo.currentText() if type_combo.currentIndex() == 1 else ""
            }
            if index is not None:
                self.rules[index] = new_rule
            else:
                self.rules.append(new_rule)
            self.refresh_rules_table()

    def remove_rule(self):
        selected = self.rules_table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        del self.rules[row]
        self.refresh_rules_table()

    def refresh_rules_table(self):
        self.rules_table.setRowCount(len(self.rules))
        for i, rule in enumerate(self.rules):
            type_text = "Filename Pattern" if rule.get("type") == RuleType.FILENAME_PATTERN.value else "Metadata"
            pattern = rule.get("pattern", "")
            field = rule.get("field", "")
            value = rule.get("value", "")

            if rule.get("type") == RuleType.FILENAME_PATTERN.value:
                action = f"Match: {pattern}"
            else:
                action = f"{field} == {value}"

            self.rules_table.setItem(i, 0, QTableWidgetItem(type_text))
            self.rules_table.setItem(i, 1, QTableWidgetItem(pattern))
            self.rules_table.setItem(i, 2, QTableWidgetItem(action))

    def accept(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Invalid Input", "Please enter a category name.")
            return

        if self.category_manager.get(name) and (not self.category or self.category.name != name):
            QMessageBox.warning(self, "Duplicate", f"Category '{name}' already exists.")
            return

        try:
            self.result_category = Category(
                name=name,
                description=self.description_edit.toPlainText(),
                folder_path=self.folder_path_edit.text() if not self.virtual_checkbox.isChecked() else "",
                virtual=self.virtual_checkbox.isChecked(),
                icon_color=self.current_color.name() if hasattr(self, 'current_color') else "#3498db",
                rules=self.rules if hasattr(self, 'rules') else self.category.rules if self.category else []
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to create category: {e}")
            return

        super().accept()

    def get_category(self):
        return getattr(self, 'result_category', None)
