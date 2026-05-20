import json
import os
from pathlib import Path
from typing import Dict, Any, List

class Settings:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.settings_file = self.data_dir / "settings.json"
        self._settings = self._load()

    def _load(self) -> Dict[str, Any]:
        default = {
            "source_folders": [],
            "default_destination": "",
            "theme": "light",
            "recent_files": [],
            "window_geometry": None,
            "last_category": "",
            "auto_sort_enabled": True,
            "show_3d_preview": True,
            "max_recent_files": 10
        }
        if self.settings_file.exists():
            try:
                with open(self.settings_file, 'r') as f:
                    user = json.load(f)
                    default.update(user)
            except Exception as e:
                print(f"Error loading settings: {e}")
        return default

    def save(self):
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self._settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def get(self, key: str, default=None):
        return self._settings.get(key, default)

    def set(self, key: str, value):
        self._settings[key] = value
        self.save()

    @property
    def source_folders(self) -> List[str]:
        return self._settings.get("source_folders", [])

    @source_folders.setter
    def source_folders(self, folders: List[str]):
        self._settings["source_folders"] = folders
        self.save()

    @property
    def theme(self) -> str:
        return self._settings.get("theme", "light")

    @theme.setter
    def theme(self, value: str):
        self._settings["theme"] = value
        self.save()

    def add_recent_file(self, filepath: str):
        recent = self._settings.get("recent_files", [])
        if filepath in recent:
            recent.remove(filepath)
        recent.insert(0, filepath)
        max_len = self._settings.get("max_recent_files", 10)
        self._settings["recent_files"] = recent[:max_len]
        self.save()
