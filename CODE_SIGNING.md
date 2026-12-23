# Code Signing for DANALYTICA (Reduce Windows SmartScreen Warnings)

When users download `DANALYTICA_Setup_Standalone.exe`, Windows SmartScreen may show **"Windows protected your PC"** if the file is unsigned. Code signing fixes this.

**Support:** danfordkiliba@gmail.com

---

## Why sign?

| Status | User experience |
|--------|-----------------|
| **Unsigned** | SmartScreen warning; users must click "More info" → "Run anyway" |
| **Signed (valid cert)** | Installer runs normally; builds reputation over time |
| **EV certificate** | Immediate SmartScreen trust (higher cost) |

---

## Step 1: Get a code signing certificate

### Option A — Standard OV certificate (recommended start)
Providers: [DigiCert](https://www.digcert.com/signing/code-signing), [Sectigo](https://sectigo.com/ssl-certificates-tls/code-signing), [SSL.com](https://www.ssl.com/code-signing/)

- Cost: ~$200–400/year
- Requires business or individual identity verification
- Reputation builds after ~50+ installs

### Option B — Microsoft Azure Trusted Signing
- Cloud-based; no USB token
- See [Azure Trusted Signing](https://learn.microsoft.com/en-us/azure/trusted-signing/)

### Option C — EV (Extended Validation)
- Highest trust immediately
- Requires hardware token (USB)
- ~$400–600/year

---

## Step 2: Install the certificate

1. Complete purchase and identity verification
2. Download/install certificate to **Windows Certificate Store**
3. Find thumbprint:

```powershell
Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Format-Table Subject, Thumbprint, NotAfter
```

---

## Step 3: Install Windows SDK (signtool)

Download [Windows SDK](https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/) and include **Windows SDK Signing Tools for Desktop Apps**.

Or use Visual Studio Build Tools.

---

## Step 4: Sign after building

```powershell
# Build standalone
.\BUILD_DANALYTICA_STANDALONE.ps1

# Set your certificate thumbprint (once per session)
$env:DANALYTICA_CERT_THUMBPRINT = "YOUR_THUMBPRINT_HERE"

# Sign exe + installer
.\tools\SIGN_DANALYTICA.ps1 -SignInstaller
```

---

## Step 5: Build signed installer

1. Run `BUILD_DANALYTICA_STANDALONE.ps1`
2. Run `SIGN_DANALYTICA.ps1` on `dist\DANALYTICA\DANALYTICA.exe`
3. Compile `installer\danalytica_standalone.iss` in Inno Setup
4. Run `SIGN_DANALYTICA.ps1 -SignInstaller` on `dist\DANALYTICA_Setup_Standalone.exe`

**Always sign the installer last** (after Inno Setup compile).

---

## Automatic signing (optional)

If `DANALYTICA_CERT_THUMBPRINT` is set, `BUILD_DANALYTICA_STANDALONE.ps1` will attempt signing after PyInstaller completes.

---

## Without a certificate (temporary)

Users can still install by:
1. Right-click installer → **Properties** → **Unblock** (if present)
2. On SmartScreen: **More info** → **Run anyway**

Publish a SHA256 hash on your download page so users can verify integrity:

```powershell
Get-FileHash dist\DANALYTICA_Setup_Standalone.exe -Algorithm SHA256
```

---

## Checklist before public release

- [ ] Code signing certificate purchased and installed
- [ ] `DANALYTICA.exe` signed
- [ ] `DANALYTICA_Setup_Standalone.exe` signed
- [ ] SHA256 hash published on download page
- [ ] Contact email: danfordkiliba@gmail.com on download page
