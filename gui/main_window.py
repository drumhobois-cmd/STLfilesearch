import sys
import os
from pathlib import Path
from typing import List, Optional

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QToolBar, QStatusBar, QMessageBox, QFileDialog, QAction,
    QMenu, QListWidget, QPushButton, QLabel, QProgressBar,
    QApplication, QDialog
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QPalette, QColor

from config.settings import Settings
from config.categories import CategoryManager
from core.stl_metadata import STLMetadata
from core.sorter import FileSorter

from .widgets.file_list import FileListWidget
from .widgets.preview_panel import PreviewPanel
from .widgets.category_panel import CategoryPanel
from .dialogs.settings_dialog import SettingsDialog
from .dialogs.auto_sort_preview import AutoSortPreviewDialog


class MainWindow(QMainWindow):
    # Stylesheets
    LIGHT_STYLE = """
    QMainWindow {
        background-color: #f0f0f0;
    }
    QToolBar {
        background-color: #ffffff;
        border-bottom: 1px solid #ddd;
        spacing: 6px;
    }
    QToolButton {
        padding: 6px;
    }
    QListWidget {
        background-color: #ffffff;
        border: 1px solid #ddd;
        border-radius: 4px;
    }
    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
    }
    QPushButton:hover {
        background-color: #2980b9;
    }
    QStatusBar {
        background-color: #ecf0f1;
    }
    """

    DARK_STYLE = """
    QMainWindow {
        background-color: #2b2b2b;
    }
    QToolBar {
        background-color: #333333;
        border-bottom: 1px solid #444;
        spacing: 6px;
    }
    QToolButton {
        padding: 6px;
    }
    QListWidget {
        background-color: #3c3c3c;
        color: #ffffff;
        border: 1px solid #555;
        border-radius: 4px;
    }
    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
    }
    QPushButton:hover {
        background-color: #5dade2;
    }
    QStatusBar {
        background-color: #333333;
        color: white;
    }
    """

    def __init__(self):
        super().__init__()
        self.settings = Settings()
        self.category_manager = CategoryManager()
        self.sorter = FileSorter()
        self.current_folder = None
        self.selected_files: List[str] = []
        self.selected_category_name: Optional[str] = None

        self.init_ui()
        self.load_settings()
        self.apply_theme()

    def init_ui(self):
        self.setWindowTitle("STL File Sorter")
        self.setGeometry(100, 100, 1200, 800)

        # Central widget with splitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Horizontal)

        # Left: File list
        self.file_list = FileListWidget()
        self.file_list.file_selected.connect(self.on_file_selected)
        self.file_list.files_dropped.connect(self.on_files_dropped)
        self.file_list.scan_started.connect(self.on_scan_started)
        self.file_list.scan_progress.connect(self.on_scan_progress)
        self.file_list.scan_finished.connect(self.on_scan_finished)
        splitter.addWidget(self.file_list)

        # Center: Preview
        self.preview_panel = PreviewPanel()
        splitter.addWidget(self.preview_panel)

        # Right: Categories
        self.category_panel = CategoryPanel(self.category_manager)
        self.category_panel.category_clicked.connect(self.on_category_clicked)
        self.category_panel.category_dropped.connect(self.sort_selected_files)
        self.category_panel.category_activated.connect(self.sort_selected_files)
        splitter.addWidget(self.category_panel)

        # Set splitter sizes
        splitter.setSizes([400, 400, 300])
        main_layout.addWidget(splitter)

        # Toolbar
        self.create_toolbar()

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        # Progress bar in status bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)

    def create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Add folder action
        add_folder_action = QAction("Add Folder", self)
        add_folder_action.triggered.connect(self.add_folder)
        toolbar.addAction(add_folder_action)

        toolbar.addSeparator()

        # Auto-sort action
        auto_sort_action = QAction("Auto-Sort Selected", self)
        auto_sort_action.triggered.connect(self.auto_sort_selected)
        toolbar.addAction(auto_sort_action)

        # Undo action
        undo_action = QAction("Undo Last", self)
        undo_action.triggered.connect(self.undo_last)
        toolbar.addAction(undo_action)

        toolbar.addSeparator()

        # Assign to category action
        assign_action = QAction("Assign to Category", self)
        assign_action.triggered.connect(self.assign_selected_to_category)
        toolbar.addAction(assign_action)

        toolbar.addSeparator()

        # Settings action
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.open_settings)
        toolbar.addAction(settings_action)

        toolbar.addSeparator()

        # Exit action
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        toolbar.addAction(exit_action)

    def load_settings(self):
        # Load source folders
        folders = self.settings.source_folders
        if folders:
            for folder in folders:
                self.file_list.add_folder(folder)

    def apply_theme(self):
        theme = self.settings.theme
        if theme == "dark":
            self.setStyleSheet(self.DARK_STYLE)
        else:
            self.setStyleSheet(self.LIGHT_STYLE)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder with STL Files",
            str(Path.home())
        )
        if folder:
            self.file_list.add_folder(folder)
            # Update settings
            folders = self.settings.source_folders
            if folder not in folders:
                folders.append(folder)
                self.settings.source_folders = folders
            self.status_bar.showMessage(f"Added folder: {folder}")

    def on_file_selected(self, filepath: str):
        self.selected_files = [filepath] if filepath else []
        metadata = STLMetadata.extract_metadata(filepath) if filepath else {}
        self.preview_panel.show_metadata(metadata)
        self.status_bar.showMessage(f"Selected: {Path(filepath).name if filepath else 'None'}")

    def on_files_dropped(self, filepaths: List[str]):
        stl_files = [f for f in filepaths if f.lower().endswith('.stl')]
        if stl_files:
            for filepath in stl_files:
                self.file_list.add_file(filepath)
            self.status_bar.showMessage(f"Added {len(stl_files)} STL files")

    def on_scan_started(self, total):
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(0)
        self.status_bar.showMessage(f"Scanning folder... {total} files")

    def on_scan_progress(self, current):
        self.progress_bar.setValue(current)
        total = self.progress_bar.maximum()
        self.status_bar.showMessage(f"Scanning... {current}/{total} files processed")

    def on_scan_finished(self):
        self.progress_bar.setVisible(False)
        self.status_bar.showMessage("Scan complete")

    def on_category_clicked(self, category_name: str):
        category = self.category_manager.get(category_name)
        if category:
            self.selected_category_name = category_name
            count = len(self.file_list.get_selected_files())
            self.status_bar.showMessage(f"Category: {category_name} - {count} files selected")

    def assign_selected_to_category(self):
        category_name = self.category_panel.get_selected_category()
        if not category_name:
            QMessageBox.warning(self, "No Category", "Please select a category first.")
            return
        self.sort_selected_files(category_name)

    def sort_selected_files(self, category_name: str):
        files_to_sort = self.file_list.get_selected_files()
        if not files_to_sort:
            QMessageBox.warning(self, "No Files", "Please select files to sort.")
            return

        category = self.category_manager.get(category_name)
        if not category:
            QMessageBox.warning(self, "Invalid Category", f"Category '{category_name}' not found.")
            return

        # Determine destination (handles virtual/missing)
        destination = category.folder_path if not category.virtual else self.settings.get("default_destination", "")
        if not destination:
            folder = QFileDialog.getExistingDirectory(
                self,
                f"Select destination folder for '{category_name}'"
            )
            if not folder:
                return
            destination = folder
            category.folder_path = destination
            category.virtual = False
            self.category_manager.update(category)

        total = len(files_to_sort)
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(0)

        success_count = 0
        for i, filepath in enumerate(files_to_sort):
            success, msg = self.sorter.sort_to_category(filepath, destination, category_name)
            if success:
                success_count += 1
                self.file_list.remove_file(filepath)
            else:
                print(f"Move failed: {msg}")
            self.progress_bar.setValue(i + 1)
            QApplication.processEvents()

        self.progress_bar.setVisible(False)

        QMessageBox.information(
            self,
            "Sort Complete",
            f"Successfully sorted {success_count} of {total} files."
        )
        self.status_bar.showMessage(f"Sorted {success_count} files to '{category_name}'")
        self.category_panel.refresh()

    def auto_sort_selected(self):
          files_to_sort = self.file_list.get_selected_files()
          if not files_to_sort:
              QMessageBox.warning(self, "No Files", "Please select files to auto-sort.")
              return

          # Build suggestions for all selected files
          suggestions = {}
          for filepath in files_to_sort:
              try:
                  metadata = STLMetadata.extract_metadata(filepath)
                  suggested = self.category_manager.suggest_category(Path(filepath).name, metadata)
                  if suggested:
                      suggestions[filepath] = suggested
              except Exception as e:
                  print(f"Auto-sort suggestion error for {Path(filepath).name}: {e}")

          # Show preview dialog for user review and editing
          dialog = AutoSortPreviewDialog(files_to_sort, suggestions, self.category_manager, self)
          if dialog.exec_() != QDialog.Accepted:
              return

          assignments = dialog.get_assignments()  # list of (filepath, category_name)
          total = len(assignments)

          if total == 0:
              QMessageBox.information(self, "Nothing to Sort", "No files were assigned to categories.")
              return

          # Sorting with progress
          self.progress_bar.setVisible(True)
          self.progress_bar.setMaximum(total)
          self.progress_bar.setValue(0)

          success_count = 0
          for i, (filepath, category_name) in enumerate(assignments):
              category = self.category_manager.get(category_name)
              if not category:
                  continue

              # Determine destination
              if category.virtual or not category.folder_path:
                  dest = self.settings.get("default_destination", "")
                  if not dest:
                      dest = QFileDialog.getExistingDirectory(
                          self,
                          f"Select destination for category '{category_name}' (will be used for future files of this category)"
                      )
                      if dest:
                          category.folder_path = dest
                          category.virtual = False
                          self.category_manager.update(category)
                      else:
                          continue
                  else:
                      category.folder_path = dest
                      category.virtual = False
                      self.category_manager.update(category)

              success, msg = self.sorter.sort_to_category(filepath, category.folder_path, category_name)
              if success:
                  success_count += 1
                  self.file_list.remove_file(filepath)
              else:
                  print(f"Sort failed {filepath}: {msg}")

              self.progress_bar.setValue(i + 1)
              QApplication.processEvents()

          self.progress_bar.setVisible(False)

          QMessageBox.information(
              self,
              "Auto-Sort Complete",
              f"Successfully sorted {success_count} of {total} files."
          )
          self.status_bar.showMessage(f"Auto-sorted {success_count} files")
          self.category_panel.refresh()
          self.selected_files = []

    def undo_last(self):
        success, msg = self.sorter.undo_last_sort()
        if success:
            self.file_list.refresh_current_folder()
            QMessageBox.information(self, "Undo", msg)
            self.status_bar.showMessage("Undo successful")
        else:
            QMessageBox.warning(self, "Undo Failed", msg)
            self.status_bar.showMessage("Undo failed")

    def open_settings(self):
        dialog = SettingsDialog(self.settings, self)
        dialog.exec_()
        self.apply_theme()

    def closeEvent(self, event):
        # Save window geometry
        self.settings.set("window_geometry", {
            "x": self.x(),
            "y": self.y(),
            "width": self.width(),
            "height": self.height()
        })
        self.settings.save()
        event.accept()

    # Stylesheets (unchanged from original)
    LIGHT_STYLE = """
    QMainWindow {
        background-color: #f0f0f0;
    }
    QToolBar {
        background-color: #ffffff;
        border-bottom: 1px solid #ddd;
        spacing: 6px;
    }
    QToolButton {
        padding: 6px;
    }
    QListWidget {
        background-color: #ffffff;
        border: 1px solid #ddd;
        border-radius: 4px;
    }
    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
    }
    QPushButton:hover {
        background-color: #2980b9;
    }
    QStatusBar {
        background-color: #ecf0f1;
    }
    """

    DARK_STYLE = """
    QMainWindow {
        background-color: #2b2b2b;
    }
    QToolBar {
        background-color: #333333;
        border-bottom: 1px solid #444;
        spacing: 6px;
    }
    QToolButton {
        padding: 6px;
    }
    QListWidget {
        background-color: #3c3c3c;
        color: #ffffff;
        border: 1px solid #555;
        border-radius: 4px;
    }
    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
    }
    QPushButton:hover {
        background-color: #5dade2;
    }
    QStatusBar {
        background-color: #333333;
        color: white;
    }
    """