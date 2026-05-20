import os
from pathlib import Path
from typing import List, Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QApplication,
    QMenu, QAction, QFileDialog, QMessageBox, QAbstractItemView
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QFont, QColor

from core.stl_metadata import STLMetadata


class FileListWidget(QWidget):
    file_selected = pyqtSignal(str)  # Emitted when single file selected
    files_dropped = pyqtSignal(list)  # Emitted when files dropped
    scan_started = pyqtSignal(int)   # Emitted before scanning begins
    scan_progress = pyqtSignal(int)  # Emitted during scanning
    scan_finished = pyqtSignal()     # Emitted after scanning completes

    def __init__(self):
        super().__init__()
        self.current_folder = None
        self.files: List[str] = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list_widget.setDragEnabled(True)
        self.list_widget.setAcceptDrops(True)
        self.list_widget.dragEnterEvent = self.drag_enter_event
        self.list_widget.dropEvent = self.drop_event
        self.list_widget.itemSelectionChanged.connect(self.on_selection_changed)
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self.show_context_menu)

        layout.addWidget(self.list_widget)

    def drag_enter_event(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def drop_event(self, event):
        filepaths = [url.toLocalFile() for url in event.mimeData().urls()]
        self.files_dropped.emit(filepaths)
        event.acceptProposedAction()

    def add_folder(self, folderpath: str):
        """Scan folder for STL files."""
        folder = Path(folderpath)
        if not folder.is_dir():
            return

        self.current_folder = folder
        self.files.clear()
        self.list_widget.clear()

        stl_files = list(folder.rglob("*.stl")) + list(folder.rglob("*.STL"))
        total = len(stl_files)

        if total == 0:
            self.scan_finished.emit()
            return

        self.scan_started.emit(total)

        for i, filepath in enumerate(stl_files):
            self.files.append(str(filepath))
            self._add_item(str(filepath))
            self.scan_progress.emit(i + 1)
            if i % 10 == 0:
                QApplication.processEvents()

        self.scan_finished.emit()

    def add_file(self, filepath: str):
        """Add a single file to the list."""
        if filepath not in self.files:
            self.files.append(filepath)
            self._add_item(filepath)

    def _add_item(self, filepath: str):
        path = Path(filepath)
        item = QListWidgetItem(path.name)
        item.setData(Qt.UserRole, filepath)

        # Quick tooltip with just file size (no heavy parsing)
        try:
            size = os.path.getsize(filepath)
            human = STLMetadata._human_size(size)
            item.setToolTip(f"{path.name}\n{human}")
        except Exception:
            item.setToolTip(path.name)

        self.list_widget.addItem(item)

    def on_selection_changed(self):
        items = self.list_widget.selectedItems()
        if items:
            filepath = items[0].data(Qt.UserRole)
            self.file_selected.emit(filepath)
        else:
            self.file_selected.emit(None)

    def get_selected_files(self) -> List[str]:
        """Return list of currently selected file paths."""
        items = self.list_widget.selectedItems()
        return [item.data(Qt.UserRole) for item in items]

    def remove_file(self, filepath: str):
        """Remove a file from the list (after sorting)."""
        if filepath in self.files:
            self.files.remove(filepath)
            for i in range(self.list_widget.count()):
                item = self.list_widget.item(i)
                if item.data(Qt.UserRole) == filepath:
                    self.list_widget.takeItem(i)
                    break

    def show_context_menu(self, position):
        item = self.list_widget.itemAt(position)
        if not item:
            return

        menu = QMenu()
        open_action = QAction("Open With...", self)
        open_action.triggered.connect(lambda: self.open_file(item.data(Qt.UserRole)))
        menu.addAction(open_action)

        show_in_folder = QAction("Show in Folder", self)
        show_in_folder.triggered.connect(lambda: self.show_in_folder(item.data(Qt.UserRole)))
        menu.addAction(show_in_folder)

        remove_action = QAction("Remove from List", self)
        remove_action.triggered.connect(lambda: self.remove_file(item.data(Qt.UserRole)))
        menu.addAction(remove_action)

        menu.exec_(self.list_widget.viewport().mapToGlobal(position))

    def open_file(self, filepath: str):
        import subprocess
        try:
            os.startfile(filepath)  # Windows
        except Exception:
            try:
                subprocess.run(['xdg-open', filepath])  # Linux
            except Exception:
                pass

    def show_in_folder(self, filepath: str):
        import subprocess
        folder = str(Path(filepath).parent)
        try:
            os.startfile(folder)  # Windows
        except Exception:
            try:
                subprocess.run(['xdg-open', folder])  # Linux
            except Exception:
                pass

    def refresh_current_folder(self):
        """Rescan current folder to show undone files."""
        if self.current_folder:
            self.add_folder(str(self.current_folder))
