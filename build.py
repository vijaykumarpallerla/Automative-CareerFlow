import subprocess
import sys
import os

print(">>> Installing/Verifying PyInstaller...")
subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

command = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",
    "--console",
    "--name", "Linkedin_Automation",
    "--add-data", "templates;templates",
    "--add-data", "google.json;.",
    "--add-data", ".env;.",
    "app.py"
]

print(">>> Starting PyInstaller Build...")
subprocess.run(command)
print(">>> Build Complete! Check the 'dist' folder for Linkedin_Automation.exe")
