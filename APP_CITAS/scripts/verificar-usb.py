"""Consulta de solo lectura desde el celular físico, pasando por adb reverse."""
from pathlib import Path
import argparse
import json
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--serial", required=True)
args = parser.parse_args()
adb = Path.home() / "AppData/Local/Android/Sdk/platform-tools/adb.exe"
prefix = [str(adb), "-s", args.serial]
result = subprocess.run([*prefix, "shell", "curl", "--fail", "--silent", "--show-error", "--max-time", "8",
                         "http://127.0.0.1:8000/api/v1/intereses"], check=True, capture_output=True, timeout=15)
catalog = json.loads(result.stdout.decode("utf-8"))
assert len(catalog) == 9
print("OK: celular físico -> USB -> API -> MariaDB; 200 y nueve intereses")
