from typing import List, Optional
import os

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMenu, QAction, QMessageBox, QAbstractItemView, QInputDialog,
    QColorDialog, QFileDialog
)
from PyQt5.QtCore import Qt, pyqtSignal, QMimeData
from PyQt5.QtGui import QIcon, QColor, QBrush, QFont

from config.categories import Category


class CategoryPanel(QWidget):
    category_clicked = pyqtSignal(str)  # Emitted when category selected
    category_dropped = pyqtSignal(str)  # Emitted when files dropped on category
    category_activated = pyqtSignal(str)  # Emitted when category double-clicked

    def __init__(self, category_manager):
        super().__init__()
        self.category_manager = category_manager
        self.init_ui()
        self.refresh()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Title
        title_layout = QVBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 5)
        title_label = QLabel("Categories")
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)

        # Category list
        self.list_widget = QListWidget()
        self.list_widget.setDragEnabled(False)  # We receive drops, don't initiate
        self.list_widget.setAcceptDrops(True)
        self.list_widget.dropEvent = self.drop_event
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        self.list_widget.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self.show_context_menu)

        layout.addWidget(self.list_widget)

    def refresh(self):
        """Reload categories from manager."""
        self.list_widget.clear()
        categories = self.category_manager.get_all()

        for category in categories:
            item = QListWidgetItem(category.name)
            item.setData(Qt.UserRole, category.name)

            # Set color indicator on the left
            color = QColor(category.icon_color)
            item.setForeground(QBrush(color))

            # Add file count hint in tooltip
            folder_count = 0
            if category.folder_path:
                try:
                    folder = Path(category.folder_path)
                    if folder.exists():
                        folder_count = len(list(folder.glob("*.stl")))
                except Exception:
                    pass

            tooltip = f"{category.description or 'No description'}"
            if folder_count:
                tooltip += f"\nFiles in folder: {folder_count}"
            item.setToolTip(tooltip)

            self.list_widget.addItem(item)

    def drop_event(self, event):
        """Handle files dropped on a category."""
        item = self.list_widget.itemAt(event.pos())
        if item:
            category_name = item.data(Qt.UserRole)
            self.category_dropped.emit(category_name)
            event.acceptProposedAction()
        else:
            event.ignore()

    def on_item_clicked(self, item):
        category_name = item.data(Qt.UserRole)
        self.category_clicked.emit(category_name)

    def on_item_double_clicked(self, item):
        category_name = item.data(Qt.UserRole)
        self.category_activated.emit(category_name)

    def show_context_menu(self, position):
        item = self.list_widget.itemAt(position)
        menu = QMenu()

        if item:
            category_name = item.data(Qt.UserRole)
            edit_action = QAction("Edit Category", self)
            edit_action.triggered.connect(lambda: self.edit_category(category_name))
            menu.addAction(edit_action)

            delete_action = QAction("Delete Category", self)
            delete_action.triggered.connect(lambda: self.delete_category(category_name))
            menu.addAction(delete_action)
        else:
            add_action = QAction("Add Category", self)
            add_action.triggered.connect(self.add_category)
            menu.addAction(add_action)

        menu.exec_(self.list_widget.viewport().mapToGlobal(position))

    def add_category(self):
        from .dialogs.add_category import AddCategoryDialog

        dialog = AddCategoryDialog(self.category_manager, self)
        if dialog.exec_():
            self.refresh()

    def edit_category(self, category_name: str):
        from .dialogs.add_category import AddCategoryDialog

        category = self.category_manager.get(category_name)
        if not category:
            return

        dialog = AddCategoryDialog(self.category_manager, self, category)
        if dialog.exec_():
            self.refresh()

    def delete_category(self, category_name: str):
        reply = QMessageBox.question(
            self,
            "Delete Category",
            f"Are you sure you want to delete the category '{category_name}'?\n"
            "This will NOT delete any files.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.category_manager.delete(category_name)
            self.refresh()

    def get_selected_category(self) -> Optional[str]:
        items = self.list_widget.selectedItems()
        if items:
            return items[0].data(Qt.UserRole)
        return None

# Import Path for context menu
from pathlib import Path
