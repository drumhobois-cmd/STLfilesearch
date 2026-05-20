import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

class RuleType(Enum):
    FILENAME_PATTERN = "filename_pattern"
    METADATA_CONDITION = "metadata_condition"
    DIMENSION_RANGE = "dimension_range"

@dataclass
class AutoSortRule:
    type: str
    pattern: str  # regex for filename or field for metadata
    value: Any  # For comparison or the category to assign
    field: Optional[str] = None  # For metadata: 'author', 'size', 'dimensions'

    def matches(self, filename: str, metadata: Dict[str, Any]) -> bool:
        try:
            if self.type == RuleType.FILENAME_PATTERN.value:
                return bool(re.search(self.pattern, filename, re.IGNORECASE))
            elif self.type == RuleType.METADATA_CONDITION.value:
                meta_value = metadata.get(self.field)
                if meta_value is None:
                    return False
                if isinstance(meta_value, (int, float)):
                    return float(meta_value) == float(self.value)
                return str(meta_value).lower() == str(self.value).lower()
            elif self.type == RuleType.DIMENSION_RANGE.value:
                dims = metadata.get("bounds")
                if not dims:
                    return False
                # dims is dict with x, y, z max extents
                size = max(dims.get("x", 0), dims.get("y", 0), dims.get("z", 0))
                return self.pattern <= size <= self.value
        except Exception as e:
            print(f"Rule match error: {e}")
        return False

@dataclass
class Category:
    name: str
    description: str = ""
    folder_path: str = ""
    virtual: bool = True
    icon_color: str = "#3498db"
    rules: List[Dict[str, Any]] = None
    subcategories: List[str] = None

    def __post_init__(self):
        if self.rules is None:
            self.rules = []
        if self.subcategories is None:
            self.subcategories = []

class CategoryManager:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.categories_file = self.data_dir / "categories.json"
        self._categories = self._load()
        self._ensure_category_folders()

    def _load(self) -> Dict[str, Category]:
        categories = {}
        if self.categories_file.exists():
            try:
                with open(self.categories_file, 'r') as f:
                    data = json.load(f)
                    for name, cat_data in data.items():
                        categories[name] = Category(**cat_data)
            except Exception as e:
                print(f"Error loading categories: {e}")
        # Ensure default categories exist
        defaults = {
            "Mechanical": Category(
                name="Mechanical",
                description="Mechanical parts, gears, bolts, functional components",
                folder_path=str(self.data_dir / "categories" / "Mechanical"),
                virtual=False,
                icon_color="#e74c3c",
                rules=[
                    {
                        "type": RuleType.FILENAME_PATTERN.value,
                        "pattern": r"(gear|bearing|bolt|screw|nut|washer| mechanical|machine)",
                        "value": ""
                    }
                ]
            ),
            "Figures": Category(
                name="Figures",
                description=" figurines, characters, statues",
                folder_path=str(self.data_dir / "categories" / "Figures"),
                virtual=False,
                icon_color="#9b59b6",
                rules=[
                    {
                        "type": RuleType.FILENAME_PATTERN.value,
                        "pattern": r"(dragon|skeleton|warrior|knight|wizard|character|miniature| bust|statue)",
                        "value": ""
                    }
                ]
            ),
            "Functional": Category(
                name="Functional",
                description="Functional prints: organizers, holders, tools",
                folder_path=str(self.data_dir / "categories" / "Functional"),
                virtual=False,
                icon_color="#2ecc71",
                rules=[
                    {
                        "type": RuleType.FILENAME_PATTERN.value,
                        "pattern": r"(holder| organizer|tray|box|case|rack|tool|functional|print_in_place)",
                        "value": ""
                    }
                ]
            ),
            "Decorations": Category(
                name="Decorations",
                description="Decorative items, ornaments, art pieces",
                folder_path=str(self.data_dir / "categories" / "Decorations"),
                virtual=False,
                icon_color="#f39c12",
                rules=[
                    {
                        "type": RuleType.FILENAME_PATTERN.value,
                        "pattern": r"(decor|ornament|vase|planter|art| decorative|wall|hanging)",
                        "value": ""
                    }
                ]
            ),
            " uncategorized": Category(
                name="Uncategorized",
                description="Files that haven't been sorted yet",
                folder_path=str(self.data_dir / "categories" / "Uncategorized"),
                virtual=False,
                icon_color="#95a5a6"
            )
        }
        for name, cat in defaults.items():
            if name not in categories:
                categories[name] = cat
        return categories

    def _ensure_category_folders(self):
        for cat in self._categories.values():
            if not cat.virtual and cat.folder_path:
                Path(cat.folder_path).mkdir(parents=True, exist_ok=True)

    def save(self):
        data = {name: asdict(cat) for name, cat in self._categories.items()}
        try:
            with open(self.categories_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving categories: {e}")

    def get_all(self) -> List[Category]:
        return list(self._categories.values())

    def get(self, name: str) -> Optional[Category]:
        return self._categories.get(name)

    def add(self, category: Category) -> bool:
        if category.name in self._categories:
            return False
        self._categories[category.name] = category
        if not category.virtual and category.folder_path:
            Path(category.folder_path).mkdir(parents=True, exist_ok=True)
        self.save()
        return True

    def update(self, category: Category) -> bool:
        if category.name not in self._categories:
            return False
        self._categories[category.name] = category
        if not category.virtual and category.folder_path:
            Path(category.folder_path).mkdir(parents=True, exist_ok=True)
        self.save()
        return True

    def delete(self, name: str) -> bool:
        if name not in self._categories:
            return False
        del self._categories[name]
        self.save()
        return True

    def get_category_for_file(self, filename: str, metadata: Dict[str, Any]) -> Optional[Category]:
        """Auto-suggest category based on rules."""
        for cat in self._categories.values():
            for rule_data in cat.rules:
                try:
                    rule = AutoSortRule(**rule_data)
                    if rule.matches(filename, metadata):
                        return cat
                except Exception as e:
                    print(f"Rule evaluation error: {e}")
        return None

    def suggest_category(self, filename: str, metadata: Dict[str, Any]) -> Optional[str]:
        """Return suggested category name or None."""
        cat = self.get_category_for_file(filename, metadata)
        return cat.name if cat else None
