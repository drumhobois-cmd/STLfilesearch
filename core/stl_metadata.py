import struct
import os
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import numpy as np

class STLMetadata:
    @staticmethod
    def extract_metadata(filepath: str) -> Dict[str, Any]:
        """Extract metadata from STL file (ASCII or binary)."""
        path = Path(filepath)
        if not path.exists():
            return {"error": "File not found"}

        file_size = path.stat().st_size
        metadata = {
            "filename": path.name,
            "file_size": file_size,
            "file_size_human": STLMetadata._human_size(file_size),
            "file_type": "unknown",
            "solid_name": "",
            "triangle_count": 0,
            "bounds": {"x": 0, "y": 0, "z": 0},
            "volume": 0,
            "author": "",
            "created_by": ""
        }

        # Try to detect and parse
        try:
            # First check if it's ASCII by looking for "solid" in first 1KB
            with open(filepath, 'rb') as f:
                header = f.read(1024).decode('utf-8', errors='ignore')
                if "solid" in header.lower():
                    result = STLMetadata._parse_ascii(filepath)
                    if result:
                        metadata.update(result)
                        metadata["file_type"] = "ascii"
                        return metadata

            # Fallback to binary parsing (standard STL binary format)
            result = STLMetadata._parse_binary(filepath)
            if result:
                metadata.update(result)
                metadata["file_type"] = "binary"
        except Exception as e:
            metadata["error"] = str(e)

        return metadata

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"

    @staticmethod
    def _parse_ascii(filepath: str) -> Optional[Dict[str, Any]]:
        """Parse ASCII STL file."""
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            lines = content.splitlines()

            # Extract solid name from "solid <name>" line
            solid_name = ""
            for line in lines[:10]:
                if line.lower().startswith("solid"):
                    parts = line.split(maxsplit=1)
                    if len(parts) > 1:
                        solid_name = parts[1].strip()
                    else:
                        solid_name = "unnamed"
                    break

            # Count facets
            triangle_count = sum(1 for line in lines if line.lower().strip().startswith("facet"))

            # Extract bounds - need to parse vertices
            vertices = []
            for i, line in enumerate(lines):
                line_lower = line.lower().strip()
                if line_lower.startswith("vertex"):
                    parts = line.split()
                    if len(parts) >= 4:
                        try:
                            x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                            vertices.append([x, y, z])
                        except ValueError:
                            continue

            bounds = {"x": 0, "y": 0, "z": 0}
            if vertices:
                vertices_array = np.array(vertices)
                min_vals = vertices_array.min(axis=0)
                max_vals = vertices_array.max(axis=0)
                bounds = {
                    "min_x": float(min_vals[0]),
                    "min_y": float(min_vals[1]),
                    "min_z": float(min_vals[2]),
                    "max_x": float(max_vals[0]),
                    "max_y": float(max_vals[1]),
                    "max_z": float(max_vals[2]),
                    "x": float(max_vals[0] - min_vals[0]),
                    "y": float(max_vals[1] - min_vals[1]),
                    "z": float(max_vals[2] - min_vals[2])
                }

            return {
                "solid_name": solid_name,
                "triangle_count": triangle_count,
                "bounds": bounds,
                "vertex_count": len(vertices)
            }
        except Exception as e:
            print(f"ASCII parse error: {e}")
            return None

    @staticmethod
    def _parse_binary(filepath: str) -> Optional[Dict[str, Any]]:
        """Parse binary STL file."""
        try:
            with open(filepath, 'rb') as f:
                # Read 80-byte header
                header = f.read(80)

                # Try to extract solid name from header (often null-terminated)
                solid_name = header.decode('utf-8', errors='ignore').strip('\x00').strip()
                if len(solid_name) > 50:  # Probably not a name
                    solid_name = ""

                # Read triangle count (little-endian uint32)
                triangle_count_data = f.read(4)
                if len(triangle_count_data) < 4:
                    return None
                triangle_count = struct.unpack('<I', triangle_count_data)[0]

                # Read triangles and compute bounds
                vertices = []
                for _ in range(triangle_count):
                    # Normal vector (3 floats) - skip
                    f.read(12)
                    # 3 vertices (each 3 floats)
                    for _ in range(3):
                        vertex_data = f.read(12)
                        if len(vertex_data) < 12:
                            break
                        x, y, z = struct.unpack('<fff', vertex_data)
                        vertices.append([x, y, z])
                    # Attribute byte count (2 bytes) - skip
                    f.read(2)

                bounds = {"x": 0, "y": 0, "z": 0}
                if vertices:
                    vertices_array = np.array(vertices)
                    min_vals = vertices_array.min(axis=0)
                    max_vals = vertices_array.max(axis=0)
                    bounds = {
                        "min_x": float(min_vals[0]),
                        "min_y": float(min_vals[1]),
                        "min_z": float(min_vals[2]),
                        "max_x": float(max_vals[0]),
                        "max_y": float(max_vals[1]),
                        "max_z": float(max_vals[2]),
                        "x": float(max_vals[0] - min_vals[0]),
                        "y": float(max_vals[1] - min_vals[1]),
                        "z": float(max_vals[2] - min_vals[2])
                    }

                return {
                    "solid_name": solid_name if solid_name else "unnamed",
                    "triangle_count": triangle_count,
                    "bounds": bounds,
                    "vertex_count": len(vertices)
                }
        except Exception as e:
            print(f"Binary parse error: {e}")
            return None

    @staticmethod
    def get_thumbnail_data(filepath: str, sample_rate: int = 10) -> Optional[Dict[str, Any]]:
        """Extract simplified surface data for quick preview."""
        meta = STLMetadata.extract_metadata(filepath)
        if "error" in meta or meta.get("triangle_count", 0) == 0:
            return None

        return {
            "vertices": [],  # Would need full parsing for this
            "bounds": meta.get("bounds", {}),
            "triangles": meta.get("triangle_count", 0)
        }

    @staticmethod
    def get_vertices(filepath: str, max_points: int = 5000) -> np.ndarray:
        """Return vertices from STL, optionally downsampled for quick preview."""
        # Try ASCII
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                header = f.read(1024)
                if "solid" in header.lower():
                    f.seek(0)
                    vertices = []
                    for line in f:
                        line_lower = line.lower().strip()
                        if line_lower.startswith('vertex'):
                            parts = line.split()
                            if len(parts) >= 4:
                                try:
                                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                                    vertices.append([x, y, z])
                                except:
                                    pass
                    if vertices:
                        arr = np.array(vertices)
                        if len(arr) > max_points:
                            step = len(arr) // max_points + 1
                            arr = arr[::step]
                        return arr
        except Exception as e:
            print(f"ASCII vertex extraction error: {e}")

        # Binary
        try:
            with open(filepath, 'rb') as f:
                f.read(80)
                triangle_count_data = f.read(4)
                if len(triangle_count_data) < 4:
                    return np.empty((0,3))
                triangle_count = struct.unpack('<I', triangle_count_data)[0]
                vertices = []
                for _ in range(triangle_count):
                    f.read(12)  # normal
                    for _ in range(3):
                        vertex_data = f.read(12)
                        if len(vertex_data) < 12:
                            break
                        x, y, z = struct.unpack('<fff', vertex_data)
                        vertices.append([x, y, z])
                    f.read(2)
                arr = np.array(vertices)
                if len(arr) > max_points:
                    step = len(arr) // max_points + 1
                    arr = arr[::step]
                return arr
        except Exception as e:
            print(f"Binary vertex extraction error: {e}")

        return np.empty((0,3))
