# Watermark Print Pro — User Manual

## Overview

Watermark Print Pro is a desktop application for watermarking and printing PDF and DOCX documents. Add text watermarks and system footer information (PC name, username, timestamp, IP, OS) to your documents before printing.

---

## System Requirements

- **OS**: Windows 10 or later
- **CPU**: 1 GHz or faster
- **RAM**: 512 MB minimum (1 GB recommended)
- **Disk**: 150 MB free space
- **Optional**: Microsoft Word or LibreOffice (for DOCX file support)

---

## Installation

1. Copy `WatermarkPrintPro.exe` to any folder on your PC
2. Double-click to launch — no installation required
3. A shortcut can be created by right-clicking the exe and selecting **Pin to taskbar** or **Send to > Desktop**

---

## Quick Start

1. Launch the application
2. Click **Open Document** (or drag & drop PDF/DOCX files onto the window)
3. Select a file from the left panel to preview
4. Enable **Watermark** and/or **Footer** from the right settings panel
5. Select a printer
6. Click **Print Document**

---

## Interface Layout

```
┌─────────────────────────────────────────────────────────────┐
│  🖨 Watermark Print Pro                                      │
├──────────┬──────────────────────────────┬───────────────────┤
│  📁 Files │       📺 Preview             │  🖨 Printer        │
│           │                              │                   │
│ [Open]    │   [Page preview area]        │ [Printer list]    │
│           │                              │ [Refresh] [Settings│
│ [file1]   │                              │ Copies: [1]       │
│ [file2]   │                              │ ☐ Collate         │
│           │                              │                   │
│ ✏ footer  │  ◀ 1 of 5 ▶   Zoom: ─═══─   │ ✎ Watermark       │
│           │                              │ [Enable Watermark]│
│           │                              │ Text: [DRAFT]     │
│           │                              │ Size: [48] Opacity│
│           │                              │ Position: [Center]│
│           │                              │ Rotation: [-45°]  │
│           │                              │                   │
│           │                              │ ℹ Footer          │
│           │                              │ [Enable Footer]   │
│           │                              │ ☐ Computer Name   │
│           │                              │ ☐ User Name       │
│           │                              │ ☐ Timestamp       │
│           │                              │ ☐ IP Address      │
│           │                              │ ☐ Operating System│
│           │                              │                   │
│           │                              │ [🖨 Print Document]│
├──────────┴──────────────────────────────┴───────────────────┤
│  Ready                                   3 printer(s) found │
└─────────────────────────────────────────────────────────────┘
```

---

## File Management

### Opening Files
- Click **Open Document** and select one or more PDF/DOCX files
- Or drag & drop files from File Explorer onto any part of the window

### File List
- Files appear in the left panel after opening
- Click a file to preview it
- Use **Clear All** to remove all loaded files
- Press **Delete** to remove the selected file

### Supported Formats
- **PDF** — Portable Document Format
- **DOCX** — Microsoft Word document (requires Word or LibreOffice installed for conversion)

---

## Watermark Settings

Enable the **Watermark** toggle to show watermark options:

| Setting | Description |
|---------|-------------|
| **Text** | The watermark text (e.g., "DRAFT", "CONFIDENTIAL") |
| **Font Size** | Text size (8–200) |
| **Opacity** | Transparency level (5%–100%) |
| **Position** | Center, Top Left, Top Right, Bottom Left, Bottom Right, or Tile |
| **Rotation** | Text rotation angle (-180° to 180°) |

Click **Reset to Defaults** to restore default watermark values.

---

## Footer Information

Enable the **Footer** toggle to show footer options. Selected information is printed at the bottom of each page:

- **Computer Name** — The Windows PC name
- **User Name** — The current Windows user
- **Timestamp** — Current date and time
- **IP Address** — The PC's IP address
- **Operating System** — OS version (e.g., Windows 11)

---

## Printing

### Printer Selection
- Printers appear automatically on startup
- Click **Refresh** to re-scan for printers
- **Settings** opens the system print dialog for advanced options
- Printer status is shown with a green (ready) or red (offline) indicator

### Print Options
- **Copies**: Number of copies (1–999)
- **Collate**: When printing multiple copies, pages are grouped

### Print Progress
- A progress bar appears during printing
- Click **Cancel** to stop
- A success or failure message appears when done

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open document(s) |
| `Ctrl+P` | Print current document |
| `Delete` | Remove selected file from list |
| `Escape` | Cancel drag-drop overlay |

---

## Navigation & Preview

- Use **◀** and **▶** buttons to navigate pages
- Drag the **Zoom** slider to zoom in/out (25%–300%)
- Hold **Ctrl** and scroll the mouse wheel to zoom quickly
- Drag the preview with the hand cursor to pan around

---

## Tips

- Load multiple files and select them one at a time to preview each
- Adjust watermark opacity to make it visible but not distracting (25% is a good starting point)
- Watermark and footer settings apply to ALL pages in the document
- The splitter between panels can be dragged to resize them

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| **Can't open DOCX file** | Install Microsoft Word or LibreOffice for DOCX support |
| **No printers detected** | Ensure a printer is installed and turned on, then click **Refresh** |
| **Print button is disabled** | Select a file from the list and a printer from the dropdown |
| **Application won't start** | Extract the exe to a local folder (not a network drive) |
| **Watermark not showing** | Enable the Watermark toggle and enter text |

---

## Building from Source

If you need to rebuild the exe after code changes:

### Prerequisites

- Python 3.12+
- pip

### Steps

```bash
# Install dependencies
pip install -r requirements.txt

# Build the exe
pyinstaller WatermarkPrintPro.spec
```

The exe will be at `dist\WatermarkPrintPro.exe` — no Python needed to run it.

---

## Version

**Watermark Print Pro v1.0**

For support, contact your system administrator.
