"""Prueba opcional del APK demo: chispa -> match -> mensaje -> bloqueo."""
from pathlib import Path
import argparse
import re
import subprocess
import time
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument('--serial', default='emulator-5554')
parser.add_argument('--onboarding', action='store_true', help='Completa y verifica un perfil local de prueba')
args = parser.parse_args()
if args.onboarding:
    raise SystemExit("El onboarding ahora usa la API: ejecutar scripts/probar-api.py con el backend activo")
root = Path(__file__).resolve().parents[1]
sdk = Path.home() / 'AppData/Local/Android/Sdk'
adb = sdk / 'platform-tools/adb.exe'

def ejecutar(*command):
    return subprocess.check_output([str(adb), '-s', args.serial, *command], timeout=45)

def nodos():
    ejecutar('shell', 'uiautomator', 'dump', '--compressed', '/sdcard/lumbre-verificacion.xml')
    return list(ET.fromstring(ejecutar('shell', 'cat', '/sdcard/lumbre-verificacion.xml')).iter('node'))

def encontrar(label):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        for node in nodos():
            if node.get('text') == label or node.get('content-desc') == label:
                return node
        time.sleep(0.5)
    raise AssertionError('No se encontro: ' + label)

def tocar(label, campo=False):
    node=encontrar(label)
    if campo:
        node=next(n for n in nodos() if n.get('class')=='android.widget.EditText' and any(c.get('content-desc')==label for c in n.iter('node')))
    bounds = node.get('bounds')
    x1, y1, x2, y2 = map(int, re.findall(r'\d+', bounds))
    ejecutar('shell', 'input', 'tap', str((x1 + x2) // 2), str((y1 + y2) // 2))

ejecutar('install', '-r', str(root / 'app/build/outputs/apk/debug/app-debug.apk'))
if args.onboarding:
    if not args.serial.startswith('emulator-'):
        raise ValueError('--onboarding solo se admite en emuladores: reinicializa datos de prueba')
    ejecutar('shell', 'pm', 'clear', 'pe.lumbre.citas')
ejecutar('shell', 'am', 'force-stop', 'pe.lumbre.citas')
ejecutar('shell', 'am', 'start', '-W', '-n', 'pe.lumbre.citas/.MainActivity')
tools = root / '.tools'
tools.mkdir(exist_ok=True)
def captura(nombre):
    (tools / (nombre+'.png')).write_bytes(ejecutar('exec-out','screencap','-p'))
def escribir(label,text):
    tocar(label,campo=True)
    ejecutar('shell','input','text',text)
    ejecutar('shell','input','keyevent','KEYCODE_BACK')

if args.onboarding:
    encontrar('Crear cuenta');captura('prototipo-bienvenida')
    tocar('Crear cuenta');encontrar('Paso 1 de 6');captura('prototipo-paso1')
    escribir('Tu correo','prueba@example.invalid');tocar('Siguiente')
    encontrar('Paso 2 de 6');captura('prototipo-paso2')
    escribir('Nombre','Ana');escribir('Apellido','Prueba');tocar('Siguiente')
    encontrar('Paso 3 de 6');captura('prototipo-paso3');tocar('Mujer');tocar('Siguiente')
    encontrar('Paso 4 de 6');escribir('Mi vibra','Me%sgusta%sel%scafe');tocar('Café');tocar('Cine');captura('prototipo-paso4');tocar('Siguiente')
    encontrar('Paso 5 de 6');captura('prototipo-paso5');tocar('Siguiente')
    encontrar('Paso 6 de 6');captura('prototipo-paso6');tocar('Finalizar')
else:
    if any(n.get('text')=='Explorar demo' for n in nodos()): tocar('Explorar demo')
encontrar('Me interesa')
(tools / 'descubrir.png').write_bytes(ejecutar('exec-out', 'screencap', '-p'))
tocar('Mapa');encontrar('Mapa de lumbre');captura('prototipo-mapa')
tocar('Descubrir');tocar('Me interesa')
tocar('Chispas');encontrar('Valentina, 26');captura('prototipo-chispas')
tocar('Chat');encontrar('Chats');captura('prototipo-chats')
tocar('Valentina, 26')
tocar('Mensaje',campo=True)
ejecutar('shell', 'input', 'text', 'Hola%sdesde%sprueba')
tocar('Enviar')
encontrar('Hola desde prueba')
(tools / 'chat.png').write_bytes(ejecutar('exec-out', 'screencap', '-p'))
tocar('Bloquear')
tocar('Confirmar')
encontrar('Esta conversación está cerrada.')
assert not any(node.get('text') == 'Enviar' for node in nodos())
tocar('Perfil');encontrar('Editar perfil');captura('prototipo-perfil')
if args.onboarding:
    encontrar('Ana, 28')
    ejecutar('shell','am','force-stop','pe.lumbre.citas')
    ejecutar('shell','am','start','-W','-n','pe.lumbre.citas/.MainActivity')
    encontrar('Me interesa');tocar('Perfil');encontrar('Ana, 28')
print('Prueba de extremo a extremo en emulador: OK')
