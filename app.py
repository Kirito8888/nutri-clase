"""Nutrium clon - app Flask + SQLite, lista para empaquetar con PyInstaller."""
import os
import socket
import sqlite3
import sys
import threading
import webbrowser
from datetime import date, time, timedelta

from flask import Flask, g, jsonify, render_template, request


def resource_path(rel):
    """Ruta a recursos de solo lectura (templates/static), compatible con PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def data_dir():
    """Carpeta escribible para nutrium.db (junto al .exe si está empaquetado)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DB_PATH = os.path.join(data_dir(), "nutrium.db")

app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static"),
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS pacientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    apellidos TEXT NOT NULL,
    sexo TEXT NOT NULL CHECK (sexo IN ('M','F')),
    fecha_nacimiento TEXT NOT NULL,
    email TEXT,
    telefono TEXT,
    altura_cm REAL NOT NULL,
    peso_kg REAL NOT NULL,
    actividad REAL NOT NULL DEFAULT 1.375,
    objetivo TEXT
);
CREATE TABLE IF NOT EXISTS consultas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL DEFAULT '',
    motivo TEXT,
    peso_kg REAL,
    notas TEXT,
    estado TEXT NOT NULL DEFAULT 'programada'
);
CREATE TABLE IF NOT EXISTS medidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    peso_kg REAL NOT NULL,
    altura_cm REAL NOT NULL,
    cintura_cm REAL,
    cadera_cm REAL,
    brazo_cm REAL,
    grasa_pct REAL,
    notas TEXT
);
CREATE TABLE IF NOT EXISTS alimentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL,
    kcal REAL NOT NULL,
    proteinas REAL NOT NULL,
    carbohidratos REAL NOT NULL,
    grasas REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS dietas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    kcal_objetivo REAL NOT NULL,
    pct_proteinas REAL NOT NULL,
    pct_carbohidratos REAL NOT NULL,
    pct_grasas REAL NOT NULL,
    descripcion TEXT
);
CREATE TABLE IF NOT EXISTS plan_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dieta_id INTEGER NOT NULL REFERENCES dietas(id) ON DELETE CASCADE,
    comida TEXT NOT NULL CHECK (comida IN ('desayuno','media_manana','comida','merienda','cena')),
    alimento_id INTEGER NOT NULL REFERENCES alimentos(id) ON DELETE CASCADE,
    gramos REAL NOT NULL CHECK (gramos > 0)
);
"""

ESTADOS = ("programada", "realizada", "cancelada")
COMIDAS = ("desayuno", "media_manana", "comida", "merienda", "cena")

# (nombre, categoría, kcal, proteínas, carbohidratos, grasas) por 100 g
ALIMENTOS = [
    ("Arroz blanco cocido", "Cereales", 130, 2.7, 28, 0.3),
    ("Pan integral", "Cereales", 247, 13, 41, 3.4),
    ("Avena en copos", "Cereales", 389, 16.9, 66, 6.9),
    ("Pasta cocida", "Cereales", 158, 5.8, 31, 0.9),
    ("Patata cocida", "Verduras", 87, 1.9, 20, 0.1),
    ("Tomate", "Verduras", 18, 0.9, 3.9, 0.2),
    ("Zanahoria", "Verduras", 41, 0.9, 10, 0.2),
    ("Brócoli", "Verduras", 34, 2.8, 7, 0.4),
    ("Espinacas", "Verduras", 23, 2.9, 3.6, 0.4),
    ("Manzana", "Frutas", 52, 0.3, 14, 0.2),
    ("Plátano", "Frutas", 89, 1.1, 23, 0.3),
    ("Naranja", "Frutas", 47, 0.9, 12, 0.1),
    ("Pechuga de pollo", "Carnes", 165, 31, 0, 3.6),
    ("Ternera magra", "Carnes", 170, 26, 0, 7),
    ("Salmón", "Pescados", 208, 20, 0, 13),
    ("Merluza", "Pescados", 82, 17.8, 0, 0.9),
    ("Atún en lata al natural", "Pescados", 116, 26, 0, 1),
    ("Huevo", "Huevos y lácteos", 143, 12.6, 0.7, 9.5),
    ("Leche semidesnatada", "Huevos y lácteos", 46, 3.4, 4.8, 1.6),
    ("Yogur natural", "Huevos y lácteos", 61, 3.5, 4.7, 3.3),
    ("Queso fresco", "Huevos y lácteos", 98, 11, 3.4, 4.3),
    ("Lentejas cocidas", "Legumbres", 116, 9, 20, 0.4),
    ("Garbanzos cocidos", "Legumbres", 164, 8.9, 27, 2.6),
    ("Aceite de oliva", "Grasas", 884, 0, 0, 100),
    ("Almendras", "Frutos secos", 579, 21, 22, 50),
    ("Nueces", "Frutos secos", 654, 15, 14, 65),
    ("Jamón serrano", "Carnes", 241, 31, 0, 13),
    ("Tortilla de patata", "Huevos y lácteos", 150, 6.5, 10, 9.5),
    ("Sardinas", "Pescados", 135, 19, 0, 6),
    ("Pimiento rojo", "Verduras", 31, 1, 6, 0.3),
]

PACIENTES = [
    ("María", "García López", "F", "1990-04-12", "maria.garcia@example.com", "600111222", 165, 68.0, 1.375, "Pérdida de peso"),
    ("Juan", "Martínez Ruiz", "M", "1985-09-30", "juan.martinez@example.com", "600333444", 178, 84.5, 1.55, "Ganancia muscular"),
    ("Lucía", "Fernández Soto", "F", "1998-01-22", "lucia.fernandez@example.com", "600555666", 160, 55.0, 1.2, "Mantenimiento"),
    ("Carlos", "Sánchez Gil", "M", "1972-11-05", "carlos.sanchez@example.com", "600777888", 172, 92.0, 1.375, "Control de colesterol"),
]


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    db.execute("PRAGMA foreign_keys = ON")
    # Migración: bases de datos creadas antes de la Agenda no tienen la columna hora.
    if "hora" not in [r[1] for r in db.execute("PRAGMA table_info(consultas)")]:
        db.execute("ALTER TABLE consultas ADD COLUMN hora TEXT NOT NULL DEFAULT ''")
    if db.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO pacientes (nombre, apellidos, sexo, fecha_nacimiento, email, telefono,"
            " altura_cm, peso_kg, actividad, objetivo) VALUES (?,?,?,?,?,?,?,?,?,?)",
            PACIENTES,
        )
        hoy = date.today()
        consultas = [
            (1, (hoy - timedelta(days=30)).isoformat(), "10:00", "Primera visita", 70.5, "Valoración inicial.", "realizada"),
            (1, (hoy - timedelta(days=2)).isoformat(), "10:30", "Seguimiento", 68.0, "Buena adherencia.", "realizada"),
            (1, (hoy + timedelta(days=12)).isoformat(), "10:00", "Seguimiento", None, "", "programada"),
            (2, (hoy - timedelta(days=14)).isoformat(), "17:00", "Primera visita", 83.0, "Plan de hipertrofia.", "realizada"),
            (2, (hoy + timedelta(days=1)).isoformat(), "17:30", "Revisión de dieta", None, "", "programada"),
            (3, (hoy + timedelta(days=5)).isoformat(), "12:00", "Primera visita", None, "", "programada"),
            (4, (hoy - timedelta(days=7)).isoformat(), "09:30", "Control analítica", 93.0, "Reducir grasas saturadas.", "realizada"),
            (4, hoy.isoformat(), "09:00", "Seguimiento", None, "", "programada"),
            (3, hoy.isoformat(), "11:30", "Revisión de dieta", None, "", "programada"),
        ]
        db.executemany(
            "INSERT INTO consultas (paciente_id, fecha, hora, motivo, peso_kg, notas, estado) VALUES (?,?,?,?,?,?,?)",
            consultas,
        )
        db.executemany(
            "INSERT INTO dietas (paciente_id, nombre, kcal_objetivo, pct_proteinas, pct_carbohidratos,"
            " pct_grasas, descripcion) VALUES (?,?,?,?,?,?,?)",
            [
                (1, "Déficit moderado", 1600, 25, 45, 30, "Desayuno ligero, cena temprana."),
                (2, "Superávit limpio", 3000, 25, 50, 25, "5 comidas al día, proteína en cada una."),
                (4, "Mediterránea baja en grasa saturada", 2100, 20, 50, 30, "Más legumbres y pescado azul."),
            ],
        )
    # Historial de medidas: se genera una vez a partir de consultas con peso (y el peso actual).
    if db.execute("SELECT COUNT(*) FROM medidas").fetchone()[0] == 0:
        db.execute(
            "INSERT INTO medidas (paciente_id, fecha, peso_kg, altura_cm, notas)"
            " SELECT c.paciente_id, c.fecha, c.peso_kg, p.altura_cm, 'Desde consulta'"
            " FROM consultas c JOIN pacientes p ON p.id = c.paciente_id WHERE c.peso_kg IS NOT NULL"
        )
        db.execute(
            "INSERT INTO medidas (paciente_id, fecha, peso_kg, altura_cm, notas)"
            " SELECT p.id, ?, p.peso_kg, p.altura_cm, 'Medida inicial' FROM pacientes p"
            " WHERE NOT EXISTS (SELECT 1 FROM medidas m WHERE m.paciente_id = p.id)",
            (date.today().isoformat(),),
        )
    db.executemany(
        "INSERT OR IGNORE INTO alimentos (nombre, categoria, kcal, proteinas, carbohidratos, grasas)"
        " VALUES (?,?,?,?,?,?)",
        ALIMENTOS,
    )
    db.commit()
    db.close()


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------- Cálculos nutricionales ----------
def edad(fecha_nac):
    n = date.fromisoformat(fecha_nac)
    h = date.today()
    return h.year - n.year - ((h.month, h.day) < (n.month, n.day))


def calcular(peso, altura_cm, anios, sexo, actividad, pct=(25, 50, 25)):
    """IMC, TMB (Mifflin-St Jeor), GET y reparto de macros (g y kcal)."""
    imc = peso / (altura_cm / 100) ** 2
    tmb = 10 * peso + 6.25 * altura_cm - 5 * anios + (5 if sexo == "M" else -161)
    get = tmb * actividad
    kcal_p, kcal_c, kcal_g = (get * p / 100 for p in pct)
    if imc < 18.5:
        cat = "Bajo peso"
    elif imc < 25:
        cat = "Normopeso"
    elif imc < 30:
        cat = "Sobrepeso"
    else:
        cat = "Obesidad"
    return {
        "imc": round(imc, 1),
        "categoria_imc": cat,
        "tmb": round(tmb),
        "get": round(get),
        "macros": {
            "proteinas": {"g": round(kcal_p / 4), "kcal": round(kcal_p)},
            "carbohidratos": {"g": round(kcal_c / 4), "kcal": round(kcal_c)},
            "grasas": {"g": round(kcal_g / 9), "kcal": round(kcal_g)},
        },
    }


def num(v, nombre, minimo, maximo, obligatorio=False):
    """Convierte a float validando rango; devuelve None si está vacío y no es obligatorio."""
    if v is None or str(v).strip() == "":
        if obligatorio:
            raise ValueError(f"{nombre} es obligatorio")
        return None
    x = float(v)
    if not minimo <= x <= maximo:
        raise ValueError(f"{nombre} debe estar entre {minimo} y {maximo}")
    return x


def sincronizar_ultima_medida(db, pid):
    """El peso/altura del paciente reflejan siempre su medida más reciente."""
    m = db.execute(
        "SELECT peso_kg, altura_cm FROM medidas WHERE paciente_id = ? ORDER BY fecha DESC, id DESC LIMIT 1",
        (pid,),
    ).fetchone()
    if m:
        db.execute("UPDATE pacientes SET peso_kg = ?, altura_cm = ? WHERE id = ?", (m["peso_kg"], m["altura_cm"], pid))


def medida_dict(row):
    d = dict(row)
    d["imc"] = round(d["peso_kg"] / (d["altura_cm"] / 100) ** 2, 1)
    d["icc"] = round(d["cintura_cm"] / d["cadera_cm"], 2) if d["cintura_cm"] and d["cadera_cm"] else None
    return d


def paciente_dict(row):
    d = dict(row)
    d["edad"] = edad(d["fecha_nacimiento"])
    d["calculos"] = calcular(d["peso_kg"], d["altura_cm"], d["edad"], d["sexo"], d["actividad"])
    return d


# ---------- Rutas ----------
@app.route("/")
def index():
    return render_template("index.html")


CITA_SQL = (
    "SELECT c.*, p.nombre || ' ' || p.apellidos AS paciente FROM consultas c"
    " JOIN pacientes p ON p.id = c.paciente_id"
)


@app.route("/api/resumen")
def resumen():
    """Datos del panel de Inicio: el día de hoy, la semana y lo que requiere atención."""
    db = get_db()
    hoy = date.today()
    h, en7 = hoy.isoformat(), (hoy + timedelta(days=7)).isoformat()
    rows = lambda sql, *a: [dict(r) for r in db.execute(sql, a)]
    one = lambda sql, *a: db.execute(sql, a).fetchone()[0]
    return jsonify(
        hoy=h,
        pacientes=one("SELECT COUNT(*) FROM pacientes"),
        alimentos=one("SELECT COUNT(*) FROM alimentos"),
        dietas=one("SELECT COUNT(*) FROM dietas"),
        citas_hoy=rows(CITA_SQL + " WHERE c.fecha = ? AND c.estado != 'cancelada' ORDER BY c.hora, c.id", h),
        citas_semana=one(
            "SELECT COUNT(*) FROM consultas WHERE fecha > ? AND fecha <= ? AND estado = 'programada'", h, en7
        ),
        proximas=rows(CITA_SQL + " WHERE c.fecha > ? AND c.estado = 'programada' ORDER BY c.fecha, c.hora LIMIT 5", h),
        # Citas ya pasadas que siguen sin marcarse como realizadas o canceladas.
        sin_cerrar=rows(CITA_SQL + " WHERE c.fecha < ? AND c.estado = 'programada' ORDER BY c.fecha, c.hora", h),
        # Pacientes sin ninguna cita programada desde hoy.
        sin_cita=rows(
            "SELECT id, nombre || ' ' || apellidos AS paciente, objetivo FROM pacientes p WHERE NOT EXISTS"
            " (SELECT 1 FROM consultas c WHERE c.paciente_id = p.id AND c.estado = 'programada' AND c.fecha >= ?)"
            " ORDER BY apellidos", h,
        ),
    )


def leer_paciente(d):
    """Valida y normaliza los datos de un paciente (alta o edición)."""
    if d.get("sexo") not in ("M", "F"):
        raise ValueError("sexo no válido")
    date.fromisoformat(d["fecha_nacimiento"])
    return (
        d["nombre"].strip(), d["apellidos"].strip(), d["sexo"], d["fecha_nacimiento"],
        d.get("email", ""), d.get("telefono", ""),
        num(d["altura_cm"], "Altura", 50, 250, True), num(d["peso_kg"], "Peso", 2, 500, True),
        num(d.get("actividad") or 1.375, "Actividad", 1, 2.5), d.get("objetivo", ""),
    )


@app.route("/api/pacientes", methods=["GET", "POST"])
def pacientes():
    db = get_db()
    if request.method == "POST":
        d = request.get_json(force=True)
        try:
            v = leer_paciente(d)
            cur = db.execute(
                "INSERT INTO pacientes (nombre, apellidos, sexo, fecha_nacimiento, email, telefono,"
                " altura_cm, peso_kg, actividad, objetivo) VALUES (?,?,?,?,?,?,?,?,?,?)", v,
            )
            db.execute(
                "INSERT INTO medidas (paciente_id, fecha, peso_kg, altura_cm, notas) VALUES (?,?,?,?,?)",
                (cur.lastrowid, date.today().isoformat(), v[7], v[6], "Medida inicial"),
            )
            db.commit()
        except (KeyError, ValueError, TypeError, sqlite3.IntegrityError) as e:
            db.rollback()
            return jsonify(error=f"Datos no válidos: {e}"), 400
        return jsonify(id=cur.lastrowid), 201
    q = f"%{request.args.get('q', '')}%"
    rows = db.execute(
        "SELECT * FROM pacientes WHERE nombre || ' ' || apellidos LIKE ? ORDER BY apellidos", (q,)
    )
    return jsonify([paciente_dict(r) for r in rows])


@app.route("/api/pacientes/<int:pid>", methods=["GET", "PUT", "DELETE"])
def paciente(pid):
    db = get_db()
    row = db.execute("SELECT * FROM pacientes WHERE id = ?", (pid,)).fetchone()
    if row is None:
        return jsonify(error="Paciente no encontrado"), 404
    if request.method == "DELETE":
        db.execute("DELETE FROM pacientes WHERE id = ?", (pid,))
        db.commit()
        return "", 204
    if request.method == "PUT":
        d = request.get_json(force=True)
        try:
            # Peso y altura se editan en Medidas; aquí se conservan los actuales.
            d = {**d, "peso_kg": row["peso_kg"], "altura_cm": row["altura_cm"]}
            db.execute(
                "UPDATE pacientes SET nombre=?, apellidos=?, sexo=?, fecha_nacimiento=?, email=?, telefono=?,"
                " altura_cm=?, peso_kg=?, actividad=?, objetivo=? WHERE id=?", (*leer_paciente(d), pid),
            )
            db.commit()
        except (KeyError, ValueError, TypeError, sqlite3.IntegrityError) as e:
            db.rollback()
            return jsonify(error=f"Datos no válidos: {e}"), 400
        row = db.execute("SELECT * FROM pacientes WHERE id = ?", (pid,)).fetchone()
    d = paciente_dict(row)
    d["consultas"] = [
        dict(r) for r in db.execute("SELECT * FROM consultas WHERE paciente_id = ? ORDER BY fecha DESC", (pid,))
    ]
    d["dietas"] = [dict(r) for r in db.execute("SELECT * FROM dietas WHERE paciente_id = ?", (pid,))]
    d["medidas"] = [
        medida_dict(r)
        for r in db.execute("SELECT * FROM medidas WHERE paciente_id = ? ORDER BY fecha, id", (pid,))
    ]
    return jsonify(d)


@app.route("/api/pacientes/<int:pid>/medidas", methods=["POST"])
def medidas_alta(pid):
    db = get_db()
    if db.execute("SELECT 1 FROM pacientes WHERE id = ?", (pid,)).fetchone() is None:
        return jsonify(error="Paciente no encontrado"), 404
    d = request.get_json(force=True)
    try:
        fecha = d.get("fecha") or date.today().isoformat()
        date.fromisoformat(fecha)
        db.execute(
            "INSERT INTO medidas (paciente_id, fecha, peso_kg, altura_cm, cintura_cm, cadera_cm, brazo_cm,"
            " grasa_pct, notas) VALUES (?,?,?,?,?,?,?,?,?)",
            (pid, fecha, num(d.get("peso_kg"), "Peso", 2, 500, True), num(d.get("altura_cm"), "Altura", 50, 250, True),
             num(d.get("cintura_cm"), "Cintura", 20, 300), num(d.get("cadera_cm"), "Cadera", 20, 300),
             num(d.get("brazo_cm"), "Brazo", 5, 100), num(d.get("grasa_pct"), "% grasa", 1, 80), d.get("notas", "")),
        )
        sincronizar_ultima_medida(db, pid)
        db.commit()
    except (ValueError, TypeError, sqlite3.IntegrityError) as e:
        db.rollback()
        return jsonify(error=f"Datos no válidos: {e}"), 400
    return jsonify(ok=True), 201


@app.route("/api/pacientes/<int:pid>/medidas/<int:mid>", methods=["DELETE"])
def medidas_baja(pid, mid):
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM medidas WHERE paciente_id = ?", (pid,)).fetchone()[0] <= 1:
        return jsonify(error="El paciente debe conservar al menos una medida"), 400
    db.execute("DELETE FROM medidas WHERE id = ? AND paciente_id = ?", (mid, pid))
    sincronizar_ultima_medida(db, pid)
    db.commit()
    return "", 204


def leer_cita(d):
    """Valida y normaliza los datos de una cita (alta o edición)."""
    fecha = d["fecha"]
    date.fromisoformat(fecha)
    hora = (d.get("hora") or "").strip()
    if hora:
        time.fromisoformat(hora)
        hora = hora[:5]
    estado = d.get("estado") or "programada"
    if estado not in ESTADOS:
        raise ValueError("estado no válido")
    return (
        int(d["paciente_id"]), fecha, hora, (d.get("motivo") or "").strip(),
        num(d.get("peso_kg"), "Peso", 2, 500), d.get("notas") or "", estado,
    )


@app.route("/api/consultas", methods=["GET", "POST"])
def consultas():
    db = get_db()
    if request.method == "POST":
        d = request.get_json(force=True)
        try:
            cur = db.execute(
                "INSERT INTO consultas (paciente_id, fecha, hora, motivo, peso_kg, notas, estado)"
                " VALUES (?,?,?,?,?,?,?)", leer_cita(d),
            )
            db.commit()
        except (KeyError, ValueError, TypeError, sqlite3.IntegrityError) as e:
            db.rollback()
            return jsonify(error=f"Datos no válidos: {e}"), 400
        return jsonify(id=cur.lastrowid), 201
    # Rango opcional ?desde=YYYY-MM-DD&hasta=YYYY-MM-DD (ambos incluidos).
    desde, hasta = request.args.get("desde"), request.args.get("hasta")
    try:
        for f in (desde, hasta):
            if f:
                date.fromisoformat(f)
    except ValueError:
        return jsonify(error="Fecha no válida"), 400
    rows = db.execute(
        CITA_SQL + " WHERE (? IS NULL OR c.fecha >= ?) AND (? IS NULL OR c.fecha <= ?) ORDER BY c.fecha, c.hora, c.id",
        (desde, desde, hasta, hasta),
    )
    return jsonify([dict(r) for r in rows])


@app.route("/api/consultas/<int:cid>", methods=["PUT", "DELETE"])
def consulta(cid):
    db = get_db()
    row = db.execute("SELECT * FROM consultas WHERE id = ?", (cid,)).fetchone()
    if row is None:
        return jsonify(error="Cita no encontrada"), 404
    if request.method == "DELETE":
        db.execute("DELETE FROM consultas WHERE id = ?", (cid,))
        db.commit()
        return "", 204
    try:
        # Los campos que no se envían se conservan (p. ej. solo cambiar el estado).
        d = {**dict(row), **request.get_json(force=True)}
        db.execute(
            "UPDATE consultas SET paciente_id=?, fecha=?, hora=?, motivo=?, peso_kg=?, notas=?, estado=? WHERE id=?",
            (*leer_cita(d), cid),
        )
        db.commit()
    except (KeyError, ValueError, TypeError, sqlite3.IntegrityError) as e:
        db.rollback()
        return jsonify(error=f"Datos no válidos: {e}"), 400
    return jsonify(ok=True)


@app.route("/api/alimentos")
def alimentos():
    q = f"%{request.args.get('q', '')}%"
    rows = get_db().execute(
        "SELECT * FROM alimentos WHERE nombre LIKE ? OR categoria LIKE ? ORDER BY categoria, nombre", (q, q)
    )
    return jsonify([dict(r) for r in rows])


@app.route("/api/dietas")
def dietas():
    rows = get_db().execute(
        "SELECT d.*, p.nombre || ' ' || p.apellidos AS paciente FROM dietas d"
        " JOIN pacientes p ON p.id = d.paciente_id ORDER BY d.id"
    )
    return jsonify([dieta_dict(r) for r in rows])


def dieta_dict(row):
    d = dict(row)
    k = d["kcal_objetivo"]
    d["macros"] = {
        "proteinas_g": round(k * d["pct_proteinas"] / 100 / 4),
        "carbohidratos_g": round(k * d["pct_carbohidratos"] / 100 / 4),
        "grasas_g": round(k * d["pct_grasas"] / 100 / 9),
    }
    return d


@app.route("/api/dietas", methods=["POST"])
def dietas_alta():
    db = get_db()
    d = request.get_json(force=True)
    try:
        pct = [num(d.get(k), k, 0, 100, True) for k in ("pct_proteinas", "pct_carbohidratos", "pct_grasas")]
        if round(sum(pct)) != 100:
            raise ValueError("los porcentajes deben sumar 100")
        cur = db.execute(
            "INSERT INTO dietas (paciente_id, nombre, kcal_objetivo, pct_proteinas, pct_carbohidratos,"
            " pct_grasas, descripcion) VALUES (?,?,?,?,?,?,?)",
            (int(d["paciente_id"]), d["nombre"].strip() or None, num(d.get("kcal_objetivo"), "Kcal", 500, 10000, True),
             *pct, d.get("descripcion", "")),
        )
        db.commit()
    except (KeyError, ValueError, TypeError, AttributeError, sqlite3.IntegrityError) as e:
        db.rollback()
        return jsonify(error=f"Datos no válidos: {e}"), 400
    return jsonify(id=cur.lastrowid), 201


@app.route("/api/dietas/<int:did>", methods=["GET", "DELETE"])
def dieta(did):
    db = get_db()
    row = db.execute(
        "SELECT d.*, p.nombre || ' ' || p.apellidos AS paciente FROM dietas d"
        " JOIN pacientes p ON p.id = d.paciente_id WHERE d.id = ?", (did,)
    ).fetchone()
    if row is None:
        return jsonify(error="Dieta no encontrada"), 404
    if request.method == "DELETE":
        db.execute("DELETE FROM dietas WHERE id = ?", (did,))
        db.commit()
        return "", 204
    d = dieta_dict(row)
    d["items"] = [
        dict(r) for r in db.execute(
            "SELECT comida, alimento_id, gramos FROM plan_items WHERE dieta_id = ? ORDER BY id", (did,)
        )
    ]
    return jsonify(d)


@app.route("/api/dietas/<int:did>/plan", methods=["PUT"])
def dieta_plan(did):
    """Sustituye el plan completo (comida, alimento, gramos). Los totales se calculan en el cliente."""
    db = get_db()
    if db.execute("SELECT 1 FROM dietas WHERE id = ?", (did,)).fetchone() is None:
        return jsonify(error="Dieta no encontrada"), 404
    try:
        items = request.get_json(force=True)["items"]
        filas = []
        for it in items:
            if it["comida"] not in COMIDAS:
                raise ValueError("comida no válida")
            if db.execute("SELECT 1 FROM alimentos WHERE id = ?", (int(it["alimento_id"]),)).fetchone() is None:
                raise ValueError("alimento no existe")
            filas.append((did, it["comida"], int(it["alimento_id"]), num(it["gramos"], "Gramos", 1, 5000, True)))
        db.execute("DELETE FROM plan_items WHERE dieta_id = ?", (did,))
        db.executemany("INSERT INTO plan_items (dieta_id, comida, alimento_id, gramos) VALUES (?,?,?,?)", filas)
        db.commit()
    except (KeyError, ValueError, TypeError) as e:
        db.rollback()
        return jsonify(error=f"Datos no válidos: {e}"), 400
    return jsonify(ok=True, items=len(filas))


# ---------- Arranque ----------
def puerto_libre():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    init_db()
    puerto = int(os.environ.get("PORT") or puerto_libre())
    url = f"http://127.0.0.1:{puerto}"
    if not os.environ.get("NO_BROWSER"):
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    print(f"Nutrium clon en {url}  (Ctrl+C para salir)")
    app.run(host="127.0.0.1", port=puerto, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
