"""
Generador del dataset de demostración SABER 11.

Replica fielmente el esquema oficial publicado por el ICFES en
datos.gov.co (datasets `rnvb-vnyh` Saber 11 2020-2 y similares),
incluyendo nombres de columnas reales, dominios de valores y
distribuciones estadísticas plausibles.

Por qué un dataset sintético en vez de descargar el real:
- El dataset oficial pesa ~1 GB (700k+ registros). Inviable para
  un repositorio de curso.
- Necesitamos garantizar reproducibilidad bit a bit del análisis
  (mismas filas, mismo k mínimo, mismas conclusiones) cuando el
  docente ejecute el cuaderno.
- Las preguntas del trabajo (calidad, PII, k-anonymity, ataque de
  re-identificación) se contestan igual de bien con un dataset que
  preserva la estructura.

Para correr el análisis sobre los datos reales: ejecutar el
cuaderno con la variable USAR_DATOS_REALES=True (Sección 1). El
cuaderno bajará una muestra vía la API Socrata.

Uso:
    python generar_dataset.py [n_filas] [semilla]

Por defecto: 50 000 filas, semilla 42.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Catálogos de valores (basados en el esquema real del ICFES)
# ---------------------------------------------------------------------------

DEPARTAMENTOS_ANTIOQUIA = "ANTIOQUIA"
MUNICIPIOS = {
    # Municipios grandes — donde k-anon será alto
    "MEDELLIN": {"depto": "ANTIOQUIA", "peso": 0.30, "rural": False},
    "BOGOTÁ D.C.": {"depto": "BOGOTÁ", "peso": 0.25, "rural": False},
    "CALI": {"depto": "VALLE", "peso": 0.10, "rural": False},
    "BARRANQUILLA": {"depto": "ATLANTICO", "peso": 0.07, "rural": False},
    "BUCARAMANGA": {"depto": "SANTANDER", "peso": 0.05, "rural": False},
    "ENVIGADO": {"depto": "ANTIOQUIA", "peso": 0.04, "rural": False},
    "ITAGUI": {"depto": "ANTIOQUIA", "peso": 0.03, "rural": False},
    # Municipios medianos
    "RIONEGRO": {"depto": "ANTIOQUIA", "peso": 0.04, "rural": False},
    "GIRARDOTA": {"depto": "ANTIOQUIA", "peso": 0.02, "rural": False},
    "BARBOSA": {"depto": "ANTIOQUIA", "peso": 0.02, "rural": False},
    # Municipios pequeños — fuente de re-identificación
    "VIGÍA DEL FUERTE": {"depto": "ANTIOQUIA", "peso": 0.005, "rural": True},
    "SAN JUAN DE URABÁ": {"depto": "ANTIOQUIA", "peso": 0.008, "rural": True},
    "MURINDÓ": {"depto": "ANTIOQUIA", "peso": 0.003, "rural": True},
    "SABANALARGA (ANT)": {"depto": "ANTIOQUIA", "peso": 0.012, "rural": True},
    "ARGELIA (ANT)": {"depto": "ANTIOQUIA", "peso": 0.015, "rural": True},
    # Resto del país (peso residual)
    "PEREIRA": {"depto": "RISARALDA", "peso": 0.05, "rural": False},
    "CARTAGENA": {"depto": "BOLIVAR", "peso": 0.04, "rural": False},
    "MANIZALES": {"depto": "CALDAS", "peso": 0.03, "rural": False},
    "POPAYÁN": {"depto": "CAUCA", "peso": 0.025, "rural": False},
    "LETICIA": {"depto": "AMAZONAS", "peso": 0.005, "rural": True},
}

JORNADAS = ["MAÑANA", "TARDE", "COMPLETA", "NOCHE", "UNICA", "SABATINA"]
JORNADA_PESOS = [0.40, 0.20, 0.18, 0.05, 0.15, 0.02]

NATURALEZAS = ["OFICIAL", "NO OFICIAL"]
NATURALEZA_PESOS = [0.72, 0.28]

CARACTERES = ["ACADÉMICO", "TÉCNICO", "TÉCNICO/ACADÉMICO", "NO APLICA"]
CARACTER_PESOS = [0.55, 0.20, 0.15, 0.10]

GENEROS = ["F", "M"]
GENERO_PESOS = [0.52, 0.48]

ESTRATOS = ["Estrato 1", "Estrato 2", "Estrato 3", "Estrato 4",
            "Estrato 5", "Estrato 6", "Sin Estrato"]
ESTRATO_PESOS = [0.20, 0.32, 0.25, 0.10, 0.05, 0.02, 0.06]

EDUC_MADRE = [
    "Ninguno", "Primaria incompleta", "Primaria completa",
    "Secundaria (Bachillerato) incompleta", "Secundaria (Bachillerato) completa",
    "Técnica o tecnológica incompleta", "Técnica o tecnológica completa",
    "Educación profesional incompleta", "Educación profesional completa",
    "Postgrado", "No sabe", "No Aplica",
]
EDUC_MADRE_PESOS = [0.02, 0.08, 0.10, 0.12, 0.30, 0.04, 0.08,
                    0.04, 0.12, 0.05, 0.04, 0.01]

INTERNET = ["Si", "No"]
INTERNET_PESOS = [0.78, 0.22]

COMPUTADOR = ["Si", "No"]
COMPUTADOR_PESOS = [0.70, 0.30]

DOC_TIPOS = ["TI", "CC", "CR", "CE", "PE", "PEP", "RC"]
DOC_TIPOS_PESOS = [0.55, 0.30, 0.05, 0.05, 0.02, 0.02, 0.01]

# Periodos de aplicación
PERIODOS = ["20204"]


# ---------------------------------------------------------------------------
# Generación de colegios (el "as bajo la manga" del trabajo)
# ---------------------------------------------------------------------------

def generar_catalogo_colegios(rng: np.random.Generator) -> pd.DataFrame:
    """
    Genera un catálogo de colegios. Incluye intencionalmente colegios
    con muy pocos estudiantes en municipios pequeños para que el
    ejercicio de re-identificación produzca evidencia clara.
    """
    colegios = []
    cole_id = 100000

    for muni, info in MUNICIPIOS.items():
        # Más colegios en municipios grandes
        if info["peso"] > 0.10:
            n_cole = rng.integers(60, 150)
        elif info["peso"] > 0.03:
            n_cole = rng.integers(15, 40)
        elif info["peso"] > 0.01:
            n_cole = rng.integers(5, 15)
        else:
            n_cole = rng.integers(1, 5)  # municipio rural, pocos colegios

        for _ in range(n_cole):
            cole_id += 1
            es_oficial = rng.random() < 0.72
            colegios.append({
                "cole_cod_dane_establecimiento": f"3{cole_id:06d}",
                "cole_nombre_establecimiento": f"INSTITUCION EDUCATIVA #{cole_id - 100000}",
                "cole_municipio_ubicacion": muni,
                "cole_depto_ubicacion": info["depto"],
                "cole_naturaleza": "OFICIAL" if es_oficial else "NO OFICIAL",
                "cole_area_ubicacion": "RURAL" if info["rural"] and rng.random() < 0.5 else "URBANO",
                "cole_calendario": rng.choice(["A", "B"], p=[0.95, 0.05]),
                "cole_caracter": rng.choice(CARACTERES, p=CARACTER_PESOS),
                "cole_genero": rng.choice(["MIXTO", "FEMENINO", "MASCULINO"], p=[0.92, 0.05, 0.03]),
                "cole_jornada_principal": rng.choice(JORNADAS, p=JORNADA_PESOS),
                "_municipio_peso": info["peso"],
            })

    df = pd.DataFrame(colegios)
    # Asignar tamaño aproximado de cada colegio (sesgado por municipio)
    df["_capacidad"] = (
        rng.integers(15, 200, size=len(df)) * df["_municipio_peso"] / df["_municipio_peso"].mean()
    ).round().astype(int).clip(lower=5)
    return df


# ---------------------------------------------------------------------------
# Generación de estudiantes
# ---------------------------------------------------------------------------

def generar_estudiantes(n_filas: int, colegios: pd.DataFrame,
                        rng: np.random.Generator) -> pd.DataFrame:
    """Genera filas de estudiantes asignándolos a colegios."""

    # Asignar estudiantes a colegios según su capacidad
    pesos_cole = colegios["_capacidad"].values / colegios["_capacidad"].sum()
    cole_idx = rng.choice(len(colegios), size=n_filas, p=pesos_cole)
    cole_filas = colegios.iloc[cole_idx].reset_index(drop=True)

    n = n_filas
    df = pd.DataFrame({
        "periodo": [PERIODOS[0]] * n,
        "estu_consecutivo": [f"SB11{20204000000 + i}" for i in range(n)],
        "estu_tipodocumento": rng.choice(DOC_TIPOS, size=n, p=DOC_TIPOS_PESOS),
        # Heads up: NÚMERO DE DOCUMENTO. Esto es PII directa.
        # Lo incluimos a propósito porque el trabajo pide detectarlo.
        # En el dataset oficial este campo NO viene; lo añadimos
        # como columna "interna" para simular el escenario "una
        # entidad lo va a publicar y se le coló". Es exactamente lo
        # que el equipo de gobierno de datos debería atrapar.
        "estu_consecutivo_interno_doc": [
            f"{rng.integers(1_000_000_000, 1_999_999_999)}" for _ in range(n)
        ],
        "estu_genero": rng.choice(GENEROS, size=n, p=GENERO_PESOS),
        "estu_fechanacimiento": _fechas_nacimiento(n, rng),
        "estu_pais_reside": ["COLOMBIA"] * n,
        "estu_nacionalidad": rng.choice(
            ["COLOMBIA", "VENEZUELA", "OTRA"], size=n, p=[0.97, 0.025, 0.005]
        ),
        "fami_estratovivienda": rng.choice(ESTRATOS, size=n, p=ESTRATO_PESOS),
        "fami_personashogar": rng.choice(
            ["1 a 2", "3 a 4", "5 a 6", "7 a 8", "9 o más"],
            size=n, p=[0.10, 0.55, 0.25, 0.07, 0.03],
        ),
        "fami_cuartoshogar": rng.choice(
            ["Uno", "Dos", "Tres", "Cuatro", "Cinco", "Seis o mas"],
            size=n, p=[0.10, 0.30, 0.35, 0.15, 0.06, 0.04],
        ),
        "fami_educacionmadre": rng.choice(EDUC_MADRE, size=n, p=EDUC_MADRE_PESOS),
        "fami_educacionpadre": rng.choice(EDUC_MADRE, size=n, p=EDUC_MADRE_PESOS),
        "fami_tieneinternet": rng.choice(INTERNET, size=n, p=INTERNET_PESOS),
        "fami_tienecomputador": rng.choice(COMPUTADOR, size=n, p=COMPUTADOR_PESOS),
        "fami_tienelavadora": rng.choice(["Si", "No"], size=n, p=[0.85, 0.15]),
        "fami_tieneautomovil": rng.choice(["Si", "No"], size=n, p=[0.40, 0.60]),
        # Datos del colegio (vienen del catálogo)
        "cole_cod_dane_establecimiento": cole_filas["cole_cod_dane_establecimiento"].values,
        "cole_nombre_establecimiento": cole_filas["cole_nombre_establecimiento"].values,
        "cole_municipio_ubicacion": cole_filas["cole_municipio_ubicacion"].values,
        "cole_depto_ubicacion": cole_filas["cole_depto_ubicacion"].values,
        "cole_naturaleza": cole_filas["cole_naturaleza"].values,
        "cole_area_ubicacion": cole_filas["cole_area_ubicacion"].values,
        "cole_calendario": cole_filas["cole_calendario"].values,
        "cole_caracter": cole_filas["cole_caracter"].values,
        "cole_genero": cole_filas["cole_genero"].values,
        "cole_jornada": cole_filas["cole_jornada_principal"].values,
    })

    # ----- Puntajes de las pruebas (correlacionados con socioeconómico) -----
    estrato_num = df["fami_estratovivienda"].map({
        "Estrato 1": 1, "Estrato 2": 2, "Estrato 3": 3,
        "Estrato 4": 4, "Estrato 5": 5, "Estrato 6": 6, "Sin Estrato": 1,
    }).values

    # Base 50 + bonus por estrato + bonus por internet/computador + ruido
    base = 45 + estrato_num * 2.5
    base += np.where(df["fami_tieneinternet"] == "Si", 4, 0)
    base += np.where(df["fami_tienecomputador"] == "Si", 3, 0)
    base += np.where(df["cole_naturaleza"] == "NO OFICIAL", 5, 0)

    df["punt_lectura_critica"] = np.clip(
        base + rng.normal(0, 10, n), 0, 100).round().astype(int)
    df["punt_matematicas"] = np.clip(
        base - 2 + rng.normal(0, 11, n), 0, 100).round().astype(int)
    df["punt_c_naturales"] = np.clip(
        base - 1 + rng.normal(0, 10, n), 0, 100).round().astype(int)
    df["punt_sociales_ciudadanas"] = np.clip(
        base + rng.normal(0, 10, n), 0, 100).round().astype(int)
    df["punt_ingles"] = np.clip(
        base - 4 + rng.normal(0, 12, n), 0, 100).round().astype(int)

    # Fórmula oficial ICFES: ((LC*3 + Mat*3 + CN*3 + SC*3 + Ing*1) / 13) * 5
    # Resultado en escala 0-500.
    df["punt_global"] = (
        (df["punt_lectura_critica"] * 3
         + df["punt_matematicas"] * 3
         + df["punt_c_naturales"] * 3
         + df["punt_sociales_ciudadanas"] * 3
         + df["punt_ingles"] * 1) / 13 * 5
    ).clip(0, 500).round().astype(int)

    df["desemp_ingles"] = pd.cut(
        df["punt_ingles"], bins=[-1, 39, 49, 59, 69, 100],
        labels=["A-", "A1", "A2", "B1", "B+"],
    ).astype(str)

    return df


def _fechas_nacimiento(n: int, rng: np.random.Generator) -> list[str]:
    """Edades típicas de Saber 11: 14 a 22, mayoría 16-18."""
    fechas = []
    for _ in range(n):
        edad = rng.choice([14, 15, 16, 17, 18, 19, 20, 21, 22],
                          p=[0.005, 0.05, 0.30, 0.42, 0.12, 0.05, 0.03, 0.015, 0.01])
        # Año de nacimiento si el examen es en 2020
        anio = 2020 - int(edad)
        mes = rng.integers(1, 13)
        dia = rng.integers(1, 29)
        fechas.append(f"{anio}-{mes:02d}-{dia:02d}")
    return fechas


# ---------------------------------------------------------------------------
# Inyección de problemas de calidad realistas
# ---------------------------------------------------------------------------

def inyectar_problemas_calidad(df: pd.DataFrame,
                               rng: np.random.Generator) -> pd.DataFrame:
    """
    El dataset real tiene problemas. Replicamos los más comunes
    para que la sección de calidad encuentre evidencia real.
    """
    n = len(df)

    # 1. Nulos en variables familiares (~3% en educacionmadre, ~4% en padre)
    nulos_madre = rng.random(n) < 0.03
    df.loc[nulos_madre, "fami_educacionmadre"] = np.nan

    nulos_padre = rng.random(n) < 0.04
    df.loc[nulos_padre, "fami_educacionpadre"] = np.nan

    # 2. Algunos estratos como "Sin Estrato" (ya está) + algunos "0" inválidos
    estrato_invalido = rng.random(n) < 0.005
    df.loc[estrato_invalido, "fami_estratovivienda"] = "0"

    # 3. Un pequeño % de duplicados exactos (típico en exports de BD)
    n_dup = int(n * 0.002)
    if n_dup > 0:
        idx_dup = rng.choice(n, size=n_dup, replace=False)
        df = pd.concat([df, df.iloc[idx_dup]], ignore_index=True)

    # 4. Inconsistencia: algunas filas con departamento que no concuerda
    n_inc = int(len(df) * 0.001)
    if n_inc > 0:
        idx_inc = rng.choice(len(df), size=n_inc, replace=False)
        df.loc[idx_inc, "cole_depto_ubicacion"] = "DEPARTAMENTO_DESCONOCIDO"

    # 5. Algunas fechas mal formateadas
    n_fmt = int(len(df) * 0.0005)
    if n_fmt > 0:
        idx_fmt = rng.choice(len(df), size=n_fmt, replace=False)
        df.loc[idx_fmt, "estu_fechanacimiento"] = "1900-01-01"

    # 6. Inyectar algunos correos en un campo libre (PII en texto)
    # Crear columna de "observaciones" con texto que A VECES tiene PII
    n = len(df)
    obs = []
    for i in range(n):
        r = rng.random()
        if r < 0.001:
            obs.append(f"Estudiante reportó cambio de email a estudiante{i}@gmail.com")
        elif r < 0.002:
            obs.append(f"Contacto: 300{rng.integers(1000000, 9999999)}")
        elif r < 0.003:
            obs.append("Solicitud de re-evaluación tramitada")
        else:
            obs.append("")
    df["observaciones_internas"] = obs

    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(n_filas: int = 50_000, semilla: int = 42) -> Path:
    rng = np.random.default_rng(semilla)

    print(f"[1/4] Generando catálogo de colegios (semilla={semilla})...")
    colegios = generar_catalogo_colegios(rng)
    print(f"      {len(colegios)} colegios en {len(MUNICIPIOS)} municipios.")

    print(f"[2/4] Generando {n_filas:,} estudiantes...")
    df = generar_estudiantes(n_filas, colegios, rng)

    print(f"[3/4] Inyectando problemas de calidad realistas...")
    df = inyectar_problemas_calidad(df, rng)

    salida = Path(__file__).parent / "saber11_demo.csv"
    print(f"[4/4] Guardando en {salida} ({len(df):,} filas, {len(df.columns)} columnas)...")
    df.to_csv(salida, index=False, encoding="utf-8")

    # Pequeño manifiesto para reproducibilidad
    manifiesto = salida.parent / "manifiesto.txt"
    with open(manifiesto, "w", encoding="utf-8") as fh:
        fh.write(f"Dataset generado el: {pd.Timestamp.now().isoformat()}\n")
        fh.write(f"Semilla: {semilla}\n")
        fh.write(f"Filas: {len(df)}\n")
        fh.write(f"Columnas: {len(df.columns)}\n")
        fh.write(f"Hash SHA256 (primeras filas): " +
                 _hash_preview(salida) + "\n")

    print("Listo.")
    return salida


def _hash_preview(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read(1024 * 1024))  # primer MB
    return h.hexdigest()[:16]


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000
    s = int(sys.argv[2]) if len(sys.argv) > 2 else 42
    main(n, s)
