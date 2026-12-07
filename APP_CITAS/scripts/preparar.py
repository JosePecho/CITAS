"""Prepara JDK 17 local y SDK 36 en Windows sin modificar el Java del sistema."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / '.tools'
SDK = Path(os.environ.get('ANDROID_HOME', str(Path.home() / 'AppData/Local/Android/Sdk')))
TOOLS.mkdir(exist_ok=True)

def descargar(url, destino):
    print('Descargando ' + destino.name, flush=True)
    with urllib.request.urlopen(url, timeout=120) as response, destino.open('wb') as out:
        while chunk := response.read(1024 * 1024):
            out.write(chunk)

def extraer(archivo, destino):
    with zipfile.ZipFile(archivo) as archive:
        for member in archive.infolist():
            target = (destino / member.filename).resolve()
            if not target.is_relative_to(destino.resolve()):
                raise ValueError('Ruta de archivo insegura')
        archive.extractall(destino)

def jdk():
    if list(TOOLS.glob('jdk-*/bin/java.exe')):
        return
    with urllib.request.urlopen('https://api.github.com/repos/adoptium/temurin17-binaries/releases/latest', timeout=120) as response:
        assets = json.load(response)['assets']
    package = next(a for a in assets if a['name'].startswith('OpenJDK17U-jdk_x64_windows_hotspot_') and a['name'].endswith('.zip'))
    checksum_asset = next(a for a in assets if a['name'] == package['name'] + '.sha256.txt')
    with urllib.request.urlopen(checksum_asset['browser_download_url'], timeout=120) as response:
        expected = response.read().decode().split()[0]
    archive = TOOLS / 'jdk17.zip'
    descargar(package['browser_download_url'], archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
        raise ValueError('Checksum del JDK incorrecto')
    extraer(archive, TOOLS)
    archive.unlink()

def sdk():
    target = SDK / 'platforms/android-36'
    if (target / 'android.jar').exists():
        return
    with urllib.request.urlopen('https://dl.google.com/android/repository/repository2-3.xml', timeout=120) as response:
        tree = ET.fromstring(response.read())
    package = next(p for p in tree.findall('remotePackage') if p.attrib.get('path') == 'platforms;android-36')
    complete = package.find('archives/archive/complete')
    archive = TOOLS / 'platform36.zip'
    descargar('https://dl.google.com/android/repository/' + complete.findtext('url'), archive)
    checksum = complete.find('checksum')
    if hashlib.new(checksum.attrib.get('type', 'sha1'), archive.read_bytes()).hexdigest() != checksum.text:
        raise ValueError('Checksum del SDK incorrecto')
    staging = TOOLS / 'platform36'
    extraer(archive, staging)
    extracted = next(p.parent for p in staging.rglob('android.jar'))
    target.parent.mkdir(parents=True, exist_ok=True)
    extracted.rename(target)
    archive.unlink()

def wrapper():
    for remote, local in (
        ('gradlew', 'gradlew'), ('gradlew.bat', 'gradlew.bat'),
        ('gradle/wrapper/gradle-wrapper.jar', 'gradle/wrapper/gradle-wrapper.jar'),
    ):
        path = ROOT / local
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            descargar('https://raw.githubusercontent.com/gradle/gradle/v8.13.0/' + remote, path)

with ThreadPoolExecutor(max_workers=3) as pool:
    for future in [pool.submit(jdk), pool.submit(sdk), pool.submit(wrapper)]:
        future.result()
(ROOT / 'local.properties').write_text('sdk.dir=' + SDK.as_posix().replace(':', r'\:') + '\n', encoding='utf-8', newline='\n')
print('Preparacion completa. Ejecuta .\\compilar.ps1', flush=True)
