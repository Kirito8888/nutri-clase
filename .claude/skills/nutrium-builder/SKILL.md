---
name: nutrium-builder
description: Construye módulos funcionales de un software de gestión nutricional estilo Nutrium empaquetable como un .exe portátil para Windows.
---

# Guía de desarrollo del clon de Nutrium (.exe Windows)

## Arquitectura y Stack técnico
- **Backend y empaquetado:** Python 3 + Flask + SQLite (para persistencia local en un archivo `nutrium.db`) preparado para compilarse con PyInstaller (`--onefile`).
- **Frontend:** HTML5, Tailwind CSS (vía CDN o local para funcionar offline) y Alpine.js / Vanilla JS + Chart.js para gráficos de evolución.
- **Arranque automático:** El archivo principal `app.py` debe buscar un puerto libre en `127.0.0.1`, abrir automáticamente el navegador por defecto con `webbrowser.open()` tras 1 segundo y servir la aplicación.
- **Rutas compatibles con PyInstaller:** Usar siempre una función `resource_path()` con `sys._MEIPASS` para cargar las carpetas `templates` y `static` cuando esté empaquetado.

## Diseño visual (Estilo Nutrium)
- Paleta clínica limpia: fondo gris claro (`#F8FAFC`), tarjetas blancas (`#FFFFFF`) con bordes sutiles, color primario verde esmeralda (`#10B981` / `#059669`) y texto gris oscuro (`#1E293B`).
- Barra lateral fija (Inicio, Pacientes, Agenda, Alimentos, Recetas, Mensajes) y área principal dinámica.

## Reglas de construcción
1. Entrega siempre código completo, autocontenido y funcional sin dependencias externas que fallen sin internet.
2. Implementa cálculos reales: IMC, Tasa Metabólica Basal (Mifflin-St Jeor), Gasto Energético Total y reparto de macronutrientes (gramos y kcal).
3. Precarga la base de datos SQLite en el primer arranque con pacientes de ejemplo y una tabla inicial de alimentos comunes en español.
