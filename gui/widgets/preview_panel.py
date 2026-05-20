from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QLabel
)
from PyQt5.QtCore import Qt
import numpy as np

try:
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    FigureCanvas = None
    Figure = None

from core.stl_metadata import STLMetadata


class PreviewPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.current_metadata = None
        self.current_vertices = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Metadata tab
        self.metadata_widget = QWidget()
        meta_layout = QVBoxLayout(self.metadata_widget)
        meta_layout.setContentsMargins(0, 0, 0, 0)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Property", "Value"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        meta_layout.addWidget(self.table)

        self.tabs.addTab(self.metadata_widget, "Metadata")

        # 3D View tab
        self.view3d_widget = QWidget()
        view3d_layout = QVBoxLayout(self.view3d_widget)
        view3d_layout.setContentsMargins(0, 0, 0, 0)

        if MATPLOTLIB_AVAILABLE:
            self.figure = Figure()
            self.canvas = FigureCanvas(self.figure)
            view3d_layout.addWidget(self.canvas)
        else:
            error_label = QLabel(
                "Matplotlib is required for 3D preview.\n"
                "Please install it with:\n"
                "  pip install matplotlib"
            )
            error_label.setAlignment(Qt.AlignCenter)
            view3d_layout.addWidget(error_label)

        self.tabs.addTab(self.view3d_widget, "3D View")

    def show_metadata(self, metadata: dict):
        self.current_metadata = metadata
        self.current_vertices = None

        if not metadata or "error" in metadata:
            self.table.setRowCount(1)
            self.table.setItem(0, 0, QTableWidgetItem("Error"))
            self.table.setItem(0, 1, QTableWidgetItem(metadata.get("error", "No file selected")))
        else:
            self.populate_table(metadata)

        # Load vertices for 3D view (in background could be added later)
        if metadata and "filename" in metadata:
            try:
                vertices = STLMetadata.get_vertices(metadata["filename"], max_points=5000)
                self.current_vertices = vertices if vertices.size > 0 else None
                self.draw_3d()
            except Exception as e:
                print(f"Failed to get vertices: {e}")
                self.current_vertices = None
                self.draw_3d()  # clear
        else:
            self.current_vertices = None
            self.draw_3d()

        # Switch to metadata tab by default
        self.tabs.setCurrentIndex(0)

    def populate_table(self, metadata: dict):
        rows = []
        rows.append(("File Name", metadata.get("filename", "")))
        rows.append(("File Size", metadata.get("file_size_human", "")))
        rows.append(("File Type", metadata.get("file_type", "unknown").upper()))

        solid_name = metadata.get("solid_name", "")
        if solid_name:
            rows.append(("Model Name", solid_name))

        rows.append(("Triangles", f"{metadata.get('triangle_count', 0):,}"))
        rows.append(("Vertices", f"{metadata.get('vertex_count', 0):,}"))

        bounds = metadata.get("bounds", {})
        if bounds:
            rows.append(("Bounds", ""))
            if "min_x" in bounds:
                rows.append(("  Min (X, Y, Z)", f"({bounds.get('min_x', 0):.2f}, {bounds.get('min_y', 0):.2f}, {bounds.get('min_z', 0):.2f})"))
            if "max_x" in bounds:
                rows.append(("  Max (X, Y, Z)", f"({bounds.get('max_x', 0):.2f}, {bounds.get('max_y', 0):.2f}, {bounds.get('max_z', 0):.2f})"))
            if "x" in bounds:
                rows.append(("  Size (X, Y, Z)", f"({bounds.get('x', 0):.2f} mm, {bounds.get('y', 0):.2f} mm, {bounds.get('z', 0):.2f} mm)"))

        if metadata.get("author"):
            rows.append(("Author", metadata["author"]))
        if metadata.get("created_by"):
            rows.append(("Created By", metadata["created_by"]))

        self.table.setRowCount(len(rows))
        for i, (prop, val) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(prop))
            val_item = QTableWidgetItem(str(val))
            self.table.setItem(i, 1, val_item)
            # Bold section headers like "Bounds"
            if prop in ["Bounds", ""]:
                font = val_item.font()
                font.setBold(True)
                val_item.use(font)

    def draw_3d(self):
        if not MATPLOTLIB_AVAILABLE:
            return
        self.figure.clear()
        ax = self.figure.add_subplot(111, projection='3d')
        if self.current_vertices is not None and self.current_vertices.size > 0:
            verts = self.current_vertices
            ax.scatter(verts[:,0], verts[:,1], verts[:,2], s=1, alpha=0.6, c='b')
            ax.set_xlabel('X')
            ax.set_ylabel('Y')
            ax.set_zlabel('Z')
            # Set limits based on metadata if available
            if self.current_metadata:
                bounds = self.current_metadata.get("bounds", {})
                if "min_x" in bounds:
                    ax.set_xlim(bounds["min_x"], bounds["max_x"])
                    ax.set_ylim(bounds["min_y"], bounds["max_y"])
                    ax.set_zlim(bounds["min_z"], bounds["max_z"])
        self.canvas.draw()
