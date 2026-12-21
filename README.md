# Nutri-clase (clon de Nutrium)

App de gestión nutricional local (Flask + SQLite). Sin internet, sin instalar nada.

## Uso en Windows (recomendado)
1. Ve a **Releases → "Nutrium (última versión)"** y descarga `Nutrium.exe`.
2. Colócalo donde quieras y haz doble clic. Se abre el navegador con la web.
3. Los datos se guardan en `nutrium.db`, junto al `.exe`.

> Windows SmartScreen puede avisar de "editor desconocido" (el .exe no está firmado): *Más información → Ejecutar de todos modos*.
> Algunos antivirus marcan falsos positivos en ejecutables de PyInstaller.

El `.exe` lo construye GitHub Actions (`.github/workflows/build-exe.yml`) en cada cambio a `main`; también puedes lanzarlo a mano desde la pestaña *Actions*.

## Alternativas
- **`Iniciar.bat`**: crea un entorno virtual, instala Flask y abre la app (requiere Python 3.10+).
- **`build_exe.bat`**: construye `dist\Nutrium.exe` en tu propio PC (requiere Python 3.10+).
- Desarrollo: `pip install -r requirements.txt && python app.py`.

Variables opcionales: `PORT` (puerto fijo), `NO_BROWSER=1` (no abrir navegador).
