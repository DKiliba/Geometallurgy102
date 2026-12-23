# DANALYTICA — Distribution & Installation Guide

**Support:** danfordkiliba@gmail.com

---

## Three ways to distribute DANALYTICA

| Method | User needs Python? | Output |
|--------|-------------------|--------|
| **Standalone .exe** | No | `DANALYTICA_Setup_Standalone.exe` |
| **ZIP + installer script** | Yes (3.10+) | `DANALYTICA-v1.0.0-win64.zip` |
| **Inno Setup (dev install)** | Yes | `DANALYTICA_Setup.exe` |

---

## Option A: Standalone .exe (recommended for public download)

Users install and run — **no Python required**.

### Build (on your development PC)

```powershell
cd "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"
.\BUILD_DANALYTICA_STANDALONE.ps1
```

This creates `dist\DANALYTICA\DANALYTICA.exe` (~500MB–1GB depending on ML libraries).

### Create Windows installer with custom icon

1. Install [Inno Setup 6](https://jrsoftware.org/isinfo.php)
2. Open `installer\danalytica_standalone.iss`
3. Build → Compile
4. Share `dist\DANALYTICA_Setup_Standalone.exe`

The installer uses `assets\danalytica.ico` (custom DANALYTICA logo).

### User experience

1. Download `DANALYTICA_Setup_Standalone.exe`
2. Run installer → Desktop shortcut with DANALYTICA icon
3. Launch → browser opens `http://127.0.0.1:5000`
4. Register / login → Launch Analytics Tool

---

## Option B: ZIP release (smaller download, requires Python)

```powershell
.\BUILD_DANALYTICA_RELEASE.ps1
```

Users unzip and run `INSTALL_DANALYTICA.bat`.

---

## Option C: Developer install from source

```powershell
.\INSTALL_DANALYTICA.bat
.\START_DANALYTICA.bat
```

---

## Brand assets

| File | Use |
|------|-----|
| `assets/danalytica_icon.png` | Marketing, website |
| `assets/danalytica.ico` | Windows shortcuts & installer |

Regenerate icon: `python tools\make_icon.py`

---

## Code signing (optional, recommended)

Unsigned `.exe` files may trigger Windows SmartScreen. For production:

1. Purchase a code signing certificate
2. Sign with `signtool sign /tr http://timestamp.digicert.com /td sha256 /fd sha256 /a DANALYTICA.exe`

---

## System requirements (publish on download page)

- Windows 10/11 (64-bit)
- 8 GB RAM (16 GB recommended for ML)
- 2 GB disk space (standalone: 3–4 GB)
- Internet browser (Chrome, Edge, Firefox)

---

## Contact

**Email:** danfordkiliba@gmail.com
