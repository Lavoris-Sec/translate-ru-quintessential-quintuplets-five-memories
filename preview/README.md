> Архивный документ ранней версии. Актуальный установщик и проверка описаны в [README](../README.md).

# Experimental rebuild sources, not a finished installer

The recipes take clean resources obtained from the user's Steam copy.
Do not place original archives, PSBs, fonts, extracted artworks, runtime
dependencies, EXEs or checksums in this repository. No game launch is needed.

- Humming patch: Python 3.11 and fontTools 4.61.1; pass the folder with the original font pair, a compatible local FreeMote toolkit, and a fresh output directory.
- Confession graphics callback: inside an isolated builder, pass original raw stock PSB bytes, the resource key, an existing local scratch folder, FreeMote path and optional font directory. Offline-tested with Pillow 12.1.1, NumPy 2.4.2 and OpenCV 4.13.0; uses Trebuchet MS already installed on Windows.
- HUD/option recipes are offline utilities. The opted-in active HUD uses a texture shared with the Japanese locale; this is not English-only. It is not automatically applied by Preview.ps1.
- The internal text/font preview takes exact clean Steam archive hashes and uses installed PowerShell 7, Python 3.11, Node.js, fontTools and FreeMote. Setup.cs is only its extractor/launcher. To assemble the internal payload, place Preview.ps1 at the payload root; include translation/, the relevant scripts/, scripts/rebuild/Patch-HummingFont.py as scripts/Patch-HummingFont.py, and Verify-Preview.py as scripts/Verify-Preview.py. Full UI asset orchestration, dependency bundling and the public v1 installer are still pending. No installer is included.
- Install-LocalPackage.cmd is for an already assembled trusted verified local package, not a clean-Steam public installer.