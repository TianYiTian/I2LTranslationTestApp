# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Communication Guidelines

**IMPORTANT**: Always respond in Chinese (简体中文) when communicating with the user. Use Chinese for explanations, confirmations, questions, and all conversational text.

## Project Overview

This is an I2 Localization Translation Tool that extracts, modifies, and re-packages localization data from Unity `.assets` files. The project provides a PySide6-based GUI with integrated translation capabilities for managing I2 Localization format data.

**Key Dependencies:**
- UnityPy 1.22.2 - For reading/writing Unity asset bundles
- PySide6 6.8.1 - For the Qt GUI application
- Python 3.11.9

## Common Commands

### Running the Application
```bash
python _main_.py
```

### Using the Virtual Environment
```bash
# Activate virtual environment (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Building Executable
The repository contains `pyI2L.exe` which is a packaged version of the application.

## Architecture

### Module Structure

**I2LProcessor/** - Core localization data processing
- `I2.py` - Defines the I2 Localization data structure with nested classes:
  - `Field` - Individual localization string with UTF-8 encoding and 4-byte alignment
  - `Record` - Keyed array of localization strings (Term + translations)
  - `Header` - I2 format preamble (fixed pattern: int32[0, 0, 1])
  - `Body` - Container of Records with configurable padding (default 16 bytes)
  - `Languages` - Language enumeration with name/code pairs
  - `Raw` - UnityPy raw data prefix (44 bytes)
  - `I2` - Top-level container for entire localization table
- `utils.py` - Binary utilities for 32-bit little-endian int conversion and 4-byte alignment
- `__init__.py` - High-level API functions:
  - `read_assets(file)` - Extract I2 data from Unity assets
  - `write_assets(file, bundle_file, data)` - Inject modified I2 data back into assets
  - `read_bundle(file)` - Parse Unity SerializedFile
  - `get_i2l_asset(bundle)` - Locate I2Languages MonoBehaviour object

**MyQtUI/** - PySide6 GUI application with translation features
- `Backend.py` - Qt backend bridge exposing Python functionality to QML:
  - `open_file(file_url)` - Load assets file
  - `save_file(file_url)` - Save modified assets
  - `check_can_save()` - Validate current state
  - `translate_selected_rows()` - Trigger translation for selected table rows
  - Uses Qt Signals/Slots pattern with QThread for async operations
- `CustomTableModel.py` - QAbstractTableModel implementation for displaying I2 localization data
  - Provides editable table view with sortable columns
  - Handles Term and language column data
  - Supports row selection and data modification
- `TranslationWorker.py` - QThread worker for asynchronous translation tasks
  - Performs batch translation using translation APIs
  - Emits progress signals for UI updates
  - Handles translation errors and retries
- `ConfigManager.py` - Configuration management for translation settings
  - Stores API keys and translation preferences
  - Persists user settings across sessions
- `Main.qml` - Primary application window with Material design
  - MenuBar with "打开" (Open), "保存" (Save), and translation actions
  - TableView for displaying and editing localization data
  - FileDialog for .assets file selection
  - CustomMessageDialog for user feedback
  - TranslateDialog for configuring translation options
- `CustomMessageDialog.qml` - Custom dialog component for displaying messages
- `TranslateDialog.qml` - Dialog for translation configuration and execution
- `__init__.py` - Application entry point (`show_window()`)

### Data Flow

1. **Reading**: Unity .assets file → UnityPy SerializedFile → MonoBehaviour "I2Languages" → Raw bytes → I2 object hierarchy → QTableModel
2. **Editing**: User edits table → QTableModel updates → I2 object modification in-memory
3. **Translation**: Selected rows → TranslationWorker (QThread) → API calls → Update table data
4. **Writing**: I2 object → Raw bytes → MonoBehaviour raw data → Unity SerializedFile → .assets file

### Critical Implementation Details

**Binary Format:**
- All integers are 32-bit little-endian
- Strings are UTF-8 with length prefix and 4-byte alignment padding
- Records have 16-byte padding between entries (configurable via `Body.padding`)
- I2Languages section has fixed preamble `int32[0, 1, 0]` or `int32[0, 0, 0]`
- Languages stored as paired Fields (name, code) with 4-byte separators

**UnityPy Integration:**
- Target object type: `MonoBehaviour` with `m_Name == "I2Languages"`
- Uses `obj.get_raw_data()` and `obj.set_raw_data()` for binary manipulation
- Raw data includes 44-byte UnityPy-specific prefix (`Raw` class)

**Qt/QML Pattern:**
- Python Backend registered as context property named "backend"
- CustomTableModel registered for table data display
- QML imports QtQuick.Controls Material style for modern UI
- File paths need `file:///` prefix stripped in Backend
- QThread workers for long-running operations (translation)

**Translation System:**
- Asynchronous translation using QThread workers
- Support for multiple translation providers (configurable)
- Progress tracking and error handling
- Batch processing with retry logic

## File Artifacts

- `*.assets` - Unity asset bundle files (resources1.assets, resources100.assets, etc.)
- `*.assets.csv` - CSV exports of localization data (legacy feature)
- `output*.txt` - Debug output files
- `pyI2L.exe` - Compiled executable version of the application
- `requirements.txt` - Python package dependencies
- `_main_.py` - Application entry point script

## Development Notes

- The application uses Material Design for consistent UI styling
- Translation features are integrated into the main table view
- Configuration is persisted using ConfigManager
- All file operations go through the I2LProcessor module
- The QML frontend communicates with Python backend via signals and slots
