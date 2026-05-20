# STL File Sorter

A desktop application for organizing 3D print files (.stl) into categories with metadata extraction and auto-sorting capabilities.

## Features

- **Modern GUI**: Built with PyQt5 for a clean, responsive interface
- **STL Metadata Extraction**: Automatically reads STL file properties:
  - Model name (solid name)
  - Triangle count
  - Bounding box dimensions
  - File size
  - Vertex count
- **Category Management**:
  - Create custom categories with colors
  - Virtual categories (tag-based) or folder-synced
  - Auto-sort rules based on filename patterns
  - Drag-and-drop file assignment
- **Sorting Operations**:
  - Manual sorting by dragging files to categories
  - Multi-select batch operations
  - Auto-suggest based on metadata and filename
  - Undo last sort operation
- **File Browser**: Browse folders, preview STL metadata

## Installation

1. **Install Python 3.8+** if not already installed

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   Or install individually:
   ```bash
   pip install PyQt5 trimesh numpy
   ```

3. **Run the application**:
   ```bash
   python main.py
   ```

## Usage

### First Run

1. Launch the application: `python main.py`
2. Click "Add Folder" to select a folder containing STL files
3. Files appear in the left panel

### Sorting Files

**Manual Sorting:**
- Select one or more STL files from the file list
- Drag them onto a category in the right panel
- Or select files and click the category in the panel, then confirm destination

**Auto-Sorting:**
- Select files to sort
- Click "Auto-Sort Selected" on the toolbar
- The app suggests categories based on rules
- Confirm to execute

**Undo:**
- Click "Undo Last" to reverse the most recent sort operation

### Managing Categories

- **Add Category**: Right-click empty area in category panel → "Add Category"
- **Edit Category**: Right-click a category → "Edit Category"
- **Delete Category**: Right-click a category → "Delete Category"

Category properties:
- **Name**: Display name
- **Description**: Optional description
- **Folder Path**: Where sorted files are moved (leave empty for virtual-only)
- **Virtual Only**: Tag without folder sync
- **Color**: Visual identifier
- **Auto-sort Rules**: Regex patterns on filename to auto-assign

## Project Structure

```
stl_file_sorter/
├── main.py              # Application entry point
├── requirements.txt     # Dependencies
├── config/
│   ├── settings.py     # Settings management
│   └── categories.py   # Category definitions and rules
├── core/
│   ├── stl_metadata.py # STL file parsing
│   └── sorter.py       # File sorting operations
├── gui/
│   ├── main_window.py  # Main application window
│   ├── widgets/        # Custom UI components
│   └── dialogs/        # Dialog windows
├── data/               # User data (created at runtime)
│   ├── settings.json   # User preferences
│   └── categories.json # Category definitions
└── resources/          # Stylesheets, icons
```

## How Auto-Sorting Works

The app uses configurable rules to suggest categories:
- **Filename Pattern**: Regex matched against filename (e.g., `gear_.*` for gear files)
- **Metadata Conditions**: Match against extracted metadata fields
- Rules are evaluated in order; first match wins

Default categories include patterns for:
- **Mechanical**: gears, bearings, bolts
- **Figures**: characters, miniatures, statues  
- **Functional**: organizers, holders, tools
- **Decorations**: vases, planters, art

## Data Storage

All user data is stored in the `data/` directory:
- `settings.json`: Theme, preferences, recent folders
- `categories.json`: Category definitions and auto-sort rules
- `history.json`: Sort history for undo functionality

You can back up this folder to preserve your configuration.

## Troubleshooting

**"No module named 'PyQt5'"**
- Run `pip install PyQt5`

**"Cannot parse STL file"**
- The file may be corrupted or use an unusual format
- Check that it's a valid STL file

**Files not appearing after adding folder**
- Ensure the folder contains .stl files
- Check file permissions

## Future Enhancements

- 3D model preview (wireframe rendering)
- Batch rename support
- Export/import category configurations
- File duplicate detection
- Integration with slicing software
- Folder watcher for auto-import

## License

MIT License - feel free to modify and distribute.
