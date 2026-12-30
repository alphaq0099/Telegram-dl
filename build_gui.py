import os
import sys
import subprocess
import shutil

if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

try:
    from utils.config import APP_VERSION
except Exception:
    APP_VERSION = "3.10.0"

def build_gui_executable():
    """Packages the Flet Telegram Downloader GUI into a standalone Windows executable without a console window."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    gui_script = os.path.join(current_dir, "telegram-dl-gui.py")

    if not os.path.exists(gui_script):
        print(f"Error: GUI script not found at {gui_script}")
        sys.exit(1)

    print(f"Building standalone Telegram Downloader Desktop GUI (v{APP_VERSION})...")
    print("Windowed mode: Active (no debug console will appear)")

    icon_path = os.path.join(current_dir, "assets", "icon.ico")
    assets_path = os.path.join(current_dir, "assets")

    flet_bin = shutil.which("flet") or os.path.join(os.path.dirname(sys.executable), "Scripts", "flet.exe")
    if not os.path.exists(flet_bin):
        flet_bin = "flet"

    cmd = [
        flet_bin, "pack",
        gui_script,
        "--name", "Telegram-DL-GUI",
        "--product-name", "Telegram Downloader",
        "--product-version", APP_VERSION,
        "--file-version", f"{APP_VERSION}.0",
        "--file-description", "Telegram Downloader & Media Manager Desktop",
        "-y"
    ]

    if os.path.exists(icon_path):
        cmd.extend(["--icon", icon_path])
        print(f"[ICON] Embedded custom icon: {icon_path}")

    if os.path.exists(assets_path):
        # On Windows, path separator for --add-data is semicolon ';'
        cmd.extend(["--add-data", f"{assets_path};assets"])

    try:
        subprocess.run(cmd, check=True)
        dist_exe = os.path.join(current_dir, "dist", "Telegram-DL-GUI.exe")
        print("\n[SUCCESS] Build completed successfully!")
        print(f"[OUTPUT] Executable located at: {dist_exe}")

        # Clean up build directory and spec file if present
        build_dir = os.path.join(current_dir, "build")
        spec_file = os.path.join(current_dir, "Telegram-DL-GUI.spec")
        if os.path.exists(build_dir):
            shutil.rmtree(build_dir, ignore_errors=True)
        if os.path.exists(spec_file):
            os.remove(spec_file)

    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] Build failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    build_gui_executable()
