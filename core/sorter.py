import os
import shutil
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass, asdict

@dataclass
class SortAction:
    timestamp: str
    source_path: str
    destination_path: str
    category: str
    action_type: str  # "move" or "copy"

class FileSorter:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.history_file = self.data_dir / "history.json"
        self._history = self._load_history()
        self._max_history = 50

    def _load_history(self) -> List[Dict[str, Any]]:
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading history: {e}")
        return []

    def _save_history(self):
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self._history[-self._max_history:], f, indent=2)
        except Exception as e:
            print(f"Error saving history: {e}")

    def _add_to_history(self, action: SortAction):
        self._history.append(asdict(action))
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]
        self._save_history()

    def sort_to_category(self, source_path: str, category_folder: str, category_name: str,
                         move: bool = True) -> Tuple[bool, str]:
        """Move or copy a file to a category folder."""
        try:
            src = Path(source_path)
            if not src.exists():
                return False, "Source file not found"

            dst_dir = Path(category_folder)
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst = dst_dir / src.name

            # Handle filename conflict
            counter = 1
            original_stem = dst.stem
            while dst.exists():
                dst = dst_dir / f"{original_stem}_{counter}{dst.suffix}"
                counter += 1

            if move:
                shutil.move(str(src), str(dst))
                action_type = "move"
            else:
                shutil.copy2(str(src), str(dst))
                action_type = "copy"

            action = SortAction(
                timestamp=datetime.now().isoformat(),
                source_path=str(src),
                destination_path=str(dst),
                category=category_name,
                action_type=action_type
            )
            self._add_to_history(action)

            return True, str(dst)
        except Exception as e:
            return False, str(e)

    def batch_sort(self, file_paths: List[str], category_folder: str, category_name: str,
                   move: bool = True) -> Dict[str, Tuple[bool, str]]:
        """Sort multiple files to a category."""
        results = {}
        for filepath in file_paths:
            results[filepath] = self.sort_to_category(filepath, category_folder, category_name, move)
        return results

    def auto_sort(self, file_path: str, category_manager, metadata: Dict[str, Any]) -> Optional[str]:
        """Auto-suggest category based on metadata."""
        filename = Path(file_path).name
        suggested = category_manager.suggest_category(filename, metadata)
        return suggested

    def undo_last_sort(self) -> Tuple[bool, str]:
        """Undo the last sort operation (move file back)."""
        if not self._history:
            return False, "No sort history available"

        last_action = self._history.pop()
        try:
            src = Path(last_action["destination_path"])
            dst = Path(last_action["source_path"])

            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
                self._save_history()
                return True, f"Moved {src.name} back to original location"
            else:
                return False, "Source file no longer exists"
        except Exception as e:
            return False, str(e)

    def move_to_folder(self, source_path: str, destination_folder: str) -> Tuple[bool, str]:
        """Move file to arbitrary folder."""
        try:
            src = Path(source_path)
            if not src.exists():
                return False, "Source file not found"

            dst_dir = Path(destination_folder)
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst = dst_dir / src.name

            shutil.move(str(src), str(dst))
            return True, str(dst)
        except Exception as e:
            return False, str(e)

    def get_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent sort history."""
        return self._history[-limit:]

    def is_stl_file(self, filepath: str) -> bool:
        """Check if file is an STL file."""
        return Path(filepath).suffix.lower() == '.stl'
