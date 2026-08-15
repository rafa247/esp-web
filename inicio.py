# ============================================================
# ESP - INICIO
# ============================================================

import sys
import json
import hashlib
import os
import urllib.request
import urllib.error
from pathlib import Path
import importlib.util


# ============================================================
# CARPETAS
# ============================================================

CARPETA_ESP = Path(__file__).resolve().parent


def carpeta_paquetes_ejecutable():

    """Elige una carpeta persistente y disponible para los paquetes descargados."""

    if os.name == "nt":

        base_sistema = Path(
            os.environ.get(
                "LOCALAPPDATA",
                Path.home()
            )
        ) / "ESP"

    else:

        base_sistema = Path(
            os.environ.get(
                "XDG_DATA_HOME",
                Path.home() / ".local" / "share"
            )
        ) / "esp"

    candidatos = (
        base_sistema / "paquetes",
        Path.home() / ".esp" / "paquetes",
        Path.cwd() / ".esp" / "paquetes"
    )

    for carpeta in candidatos:

        try:

            carpeta.mkdir(
                parents=True,
                exist_ok=True
            )

            return carpeta

        except OSError:

            continue

    raise RuntimeError(
        "No se pudo crear la carpeta de paquetes de ESP."
    )


if getattr(sys, "frozen", False):

    CARPETA_PAQUETES = carpeta_paquetes_ejecutable()

else:

    CARPETA_PAQUETES = CARPETA_ESP / "paquetes"

CARPETA_PAQUETES.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# SERVIDOR WEB ESP
# ============================================================

SERVIDOR_WEB = os.environ.get(
    "SERVIDOR_WEB",
    "https://esp-web-2.onrender.com"
)


# ============================================================
# HASH
# ============================================================

def hash_password(contraseña):

    return hashlib.sha256(
        str(contraseña).encode("utf-8")
    ).hexdigest()


# ============================================================
# NOMBRE SEGURO
# ============================================================

def nombre_seguro(nombre):

    if nombre is None:
        return None

    nombre = str(nombre).strip()

    if nombre.endswith(".espmod"):
        nombre = nombre[:-7]

    if not nombre:
        return None

    permitidos = (
        "abcdefghijklmnopqrstuvwxyz"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "0123456789"
        "_-"
    )

    for caracter in nombre:

        if caracter not in permitidos:
            return None

    return nombre


# ============================================================
# RUTA DEL PAQUETE
# ============================================================

def ruta_paquete(nombre):

    nombre = nombre_seguro(nombre)

    if nombre is None:
        return None

    return (
        CARPETA_PAQUETES /
        f"{nombre}.espmod"
    )


# ============================================================
# COMPROBAR PAQUETE
# ============================================================

def paquete_instalado(nombre):

    ruta = ruta_paquete(nombre)

    if ruta is None:
        return False

    return ruta.exists()


# ============================================================
# LEER PAQUETE
# ============================================================

def leer_paquete(nombre):

    ruta = ruta_paquete(nombre)

    if ruta is None:
        return None

    if not ruta.exists():
        return None

    try:

        with open(
            ruta,
            "r",
            encoding="utf-8"
        ) as archivo:

            paquete = json.load(archivo)

    except Exception:

        return None

    if not isinstance(paquete, dict):
        return None

    return paquete


# ============================================================
# GUARDAR PAQUETE
# ============================================================

def guardar_paquete(paquete):

    if not isinstance(paquete, dict):
        return False

    nombre = nombre_seguro(
        paquete.get("nombre")
    )

    if nombre is None:
        return False

    ruta = ruta_paquete(nombre)

    try:

        ruta.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            ruta,
            "w",
            encoding="utf-8"
        ) as archivo:

            json.dump(
                paquete,
                archivo,
                ensure_ascii=False,
                indent=4
            )

        return True

    except Exception:

        return False


# ============================================================
# PREPARAR CARPETA DEL PAQUETE
# ============================================================

def preparar_carpeta_paquete(nombre):

    nombre = nombre_seguro(nombre)

    if nombre is None:
        return None

    carpeta = (
        CARPETA_PAQUETES /
        nombre
    )

    carpeta.mkdir(
        parents=True,
        exist_ok=True
    )

    return carpeta


# ============================================================
# INSTALAR ARCHIVOS DEL PAQUETE
# ============================================================

def instalar_archivos(paquete):

    if not isinstance(paquete, dict):
        return False

    nombre = nombre_seguro(
        paquete.get("nombre")
    )

    if nombre is None:
        return False

    archivos = paquete.get(
        "archivos",
        []
    )

    if not isinstance(archivos, list):
        return False

    carpeta = preparar_carpeta_paquete(
        nombre
    )

    if carpeta is None:
        return False

    carpeta_real = carpeta.resolve()

    for archivo in archivos:

        if not isinstance(
            archivo,
            dict
        ):
            return False

        nombre_archivo = archivo.get(
            "nombre"
        )

        contenido = archivo.get(
            "contenido"
        )

        if not isinstance(
            nombre_archivo,
            str
        ):
            return False

        if not isinstance(
            contenido,
            str
        ):
            return False

        nombre_archivo = (
            nombre_archivo
            .replace("\\", "/")
        )

        ruta_archivo = (
            carpeta /
            nombre_archivo
        ).resolve()

        try:

            ruta_archivo.relative_to(
                carpeta_real
            )

        except ValueError:

            return False

        try:

            ruta_archivo.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            with open(
                ruta_archivo,
                "w",
                encoding="utf-8"
            ) as archivo_salida:

                archivo_salida.write(
                    contenido
                )

        except Exception:

            return False

    return True


# ============================================================
# DESCARGAR PAQUETE DESDE LA WEB
# ============================================================

def descargar_paquete(
    nombre,
    contraseña=None
):

    nombre = nombre_seguro(nombre)

    if nombre is None:

        print(
            "ERROR: nombre de paquete inválido."
        )

        return None

    print()
    print("=" * 60)
    print("             CONSEGUIR PAQUETE")
    print("=" * 60)
    print()
    print(f"Paquete: {nombre}")
    print("Buscando en la web ESP...")
    print()

    url = (
        SERVIDOR_WEB.rstrip("/")
        + "/api/conseguir"
    )

    solicitud = {
        "modulo": nombre
    }

    if contraseña is not None:

        solicitud[
            "contraseña"
        ] = contraseña

    datos = json.dumps(
        solicitud,
        ensure_ascii=False
    ).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=datos,
        headers={
            "Content-Type":
                "application/json",
            "User-Agent":
                "ESP-Language"
        },
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=15
        ) as respuesta:

            contenido = respuesta.read()

    except urllib.error.HTTPError as error:

        try:

            cuerpo = error.read().decode(
                "utf-8"
            )

            informacion = json.loads(
                cuerpo
            )

            print(
                "ERROR:",
                informacion.get(
                    "error",
                    f"HTTP {error.code}"
                )
            )

        except Exception:

            print(
                f"ERROR HTTP {error.code}"
            )

        return None

    except urllib.error.URLError as error:

        print(
            "ERROR: no se pudo conectar "
            "con la web ESP."
        )

        print(
            "Comprueba que web.py esté ejecutándose."
        )

        print(
            f"Detalle: {error}"
        )

        return None

    except Exception as error:

        print(
            "ERROR:",
            error
        )

        return None

    # ========================================================
    # JSON
    # ========================================================

    try:

        paquete = json.loads(
            contenido.decode("utf-8")
        )

    except Exception:

        print(
            "ERROR: la web devolvió "
            "una respuesta inválida."
        )

        return None

    if not isinstance(
        paquete,
        dict
    ):

        print(
            "ERROR: paquete inválido."
        )

        return None

    if paquete.get("error"):

        print(
            "ERROR:",
            paquete.get("error")
        )

        return None

    # ========================================================
    # VALIDAR PAQUETE
    # ========================================================

    if paquete.get(
        "esp_modulo"
    ) != 1:

        print(
            "ERROR: el archivo recibido "
            "no es un paquete ESP válido."
        )

        return None

    nombre_recibido = nombre_seguro(
        paquete.get("nombre")
    )

    if nombre_recibido != nombre:

        print(
            "ERROR: el nombre del paquete "
            "no coincide."
        )

        return None

    # ========================================================
    # GUARDAR
    # ========================================================

    print(
        "Paquete encontrado."
    )

    print(
        "Instalando..."
    )

    if not guardar_paquete(
        paquete
    ):

        print(
            "ERROR: no se pudo guardar "
            "el paquete."
        )

        return None

    # ========================================================
    # ARCHIVOS
    # ========================================================

    if not instalar_archivos(
        paquete
    ):

        print(
            "ERROR: no se pudieron "
            "instalar los archivos."
        )

        return None

    cantidad = len(
        paquete.get(
            "archivos",
            []
        )
    )

    print()
    print("=" * 60)
    print("          PAQUETE INSTALADO")
    print("=" * 60)
    print()
    print(f"Nombre: {nombre}")
    print(f"Archivos: {cantidad}")
    print(
        "El paquete ya está disponible localmente."
    )
    print()

    return paquete


# ============================================================
# CONSEGUIR AUTOMÁTICAMENTE
# ============================================================

def conseguir(
    nombre,
    contraseña=None
):

    nombre = nombre_seguro(nombre)

    if nombre is None:

        print(
            "ERROR: nombre de paquete inválido."
        )

        return None

    # ========================================================
    # BUSCAR LOCAL
    # ========================================================

    if paquete_instalado(nombre):

        paquete = leer_paquete(nombre)

        if paquete is not None:

            print()
            print(
                f"El paquete '{nombre}' "
                "ya está instalado."
            )
            print()

            return paquete

    # ========================================================
    # NO ESTÁ INSTALADO
    # ========================================================

    print()
    print(
        f"El paquete '{nombre}' "
        "no está instalado."
    )

    print(
        "Instalación automática..."
    )

    return descargar_paquete(
        nombre,
        contraseña
    )


# ============================================================
# CARGAR INTERPRETADOR
# ============================================================

def cargar_interprete():

    ruta = (
        CARPETA_ESP /
        "interpretacion.py"
    )

    if not ruta.exists():

        raise RuntimeError(
            "No se encontró interpretacion.py"
        )

    especificacion = (
        importlib.util.spec_from_file_location(
            "esp_interpretacion",
            str(ruta)
        )
    )

    if especificacion is None:

        raise RuntimeError(
            "No se pudo crear la especificación "
            "de interpretacion.py"
        )

    if especificacion.loader is None:

        raise RuntimeError(
            "No se pudo cargar interpretacion.py"
        )

    modulo = (
        importlib.util.module_from_spec(
            especificacion
        )
    )

    especificacion.loader.exec_module(
        modulo
    )

    clase = getattr(
        modulo,
        "InterpreteESP",
        None
    )

    if clase is None:

        raise RuntimeError(
            "interpretacion.py no contiene "
            "la clase InterpreteESP."
        )

    if not isinstance(
        clase,
        type
    ):

        raise RuntimeError(
            "InterpreteESP no es una clase válida."
        )

    return clase


# ============================================================
# EJECUTAR ARCHIVO ESP
# ============================================================

def ejecutar_archivo(ruta):

    ruta = Path(ruta)

    if not ruta.exists():

        print(
            "ERROR: el archivo no existe:"
        )

        print(ruta)

        return False

    if not ruta.is_file():

        print(
            "ERROR: no es un archivo."
        )

        return False

    if ruta.suffix.lower() != ".esp":

        print(
            "ERROR: el archivo debe "
            "tener extensión .esp"
        )

        return False

    # ========================================================
    # LEER CÓDIGO
    # ========================================================

    try:

        codigo = ruta.read_text(
            encoding="utf-8"
        )

    except Exception as error:

        print(
            "ERROR leyendo el archivo ESP:"
        )

        print(error)

        return False

    # ========================================================
    # CARGAR CLASE
    # ========================================================

    try:

        ClaseInterpreteESP = cargar_interprete()

    except Exception as error:

        print(
            "ERROR cargando el intérprete:"
        )

        print(error)

        return False

    # ========================================================
    # CREAR OBJETO DEL INTÉRPRETE
    #
    # IMPORTANTE:
    #
    # InterpreteESP ES UNA CLASE.
    #
    # Primero se crea:
    #
    #     interprete = InterpreteESP()
    #
    # Y DESPUÉS:
    #
    #     interprete.ejecutar(codigo)
    #
    # ========================================================

    try:

        interprete = ClaseInterpreteESP()

    except Exception as error:

        print(
            "ERROR creando InterpreteESP:"
        )

        print(error)

        return False

    # ========================================================
    # CONFIGURAR CARPETA DE MÓDULOS
    # ========================================================

    try:

        interprete.directorio_modulos = (
            CARPETA_PAQUETES
        )

    except Exception:

        pass

    # ========================================================
    # EJECUTAR
    # ========================================================

    try:

        resultado = interprete.ejecutar(
            codigo
        )

        return True

    except Exception as error:

        print()
        print(
            "ERROR ejecutando ESP:"
        )
        print()
        print(error)
        print()

        return False


# ============================================================
# USAR PAQUETE
# ============================================================

def usar_paquete(
    nombre,
    contraseña=None
):

    paquete = conseguir(
        nombre,
        contraseña
    )

    if paquete is None:
        return False

    nombre = nombre_seguro(nombre)

    carpeta = (
        CARPETA_PAQUETES /
        nombre
    )

    archivos = paquete.get(
        "archivos",
        []
    )

    principal = None

    # ========================================================
    # BUSCAR PRINCIPAL
    # ========================================================

    nombres_principales = (
        "principal.esp",
        "main.esp",
        "inicio.esp"
    )

    for archivo in archivos:

        if not isinstance(
            archivo,
            dict
        ):
            continue

        nombre_archivo = archivo.get(
            "nombre"
        )

        if not isinstance(
            nombre_archivo,
            str
        ):
            continue

        if nombre_archivo.lower() in (
            nombres_principales
        ):

            principal = (
                carpeta /
                nombre_archivo
            )

            break

    # ========================================================
    # SIN PRINCIPAL
    # ========================================================

    if principal is None:

        print()
        print(
            f"El paquete '{nombre}' "
            "está instalado."
        )

        print(
            "No tiene un archivo principal "
            "para ejecutar automáticamente."
        )

        print()

        return True

    # ========================================================
    # EJECUTAR
    # ========================================================

    print()
    print(
        f"Ejecutando paquete '{nombre}'..."
    )
    print()

    return ejecutar_archivo(
        principal
    )


# ============================================================
# AYUDA
# ============================================================

def ayuda():

    print()
    print("=" * 60)
    print("                         ESP")
    print("=" * 60)
    print()

    print(
        "Ejecutar archivo:"
    )

    print(
        "  python inicio.py archivo.esp"
    )

    print()

    print(
        "Conseguir paquete:"
    )

    print(
        "  python inicio.py conseguir nombre"
    )

    print()

    print(
        "Conseguir paquete privado:"
    )

    print(
        "  python inicio.py conseguir nombre contraseña"
    )

    print()

    print(
        "Usar paquete:"
    )

    print(
        "  python inicio.py usar nombre"
    )

    print()

    print(
        "Usar paquete privado:"
    )

    print(
        "  python inicio.py usar nombre contraseña"
    )

    print()

    print("=" * 60)
    print()


# ============================================================
# MAIN
# ============================================================

def linea_abre_bloque(linea):

    partes = linea.strip().split(maxsplit=1)

    if not partes:
        return False

    return partes[0].lower() in (
        "funcion",
        "si",
        "mientras",
        "para",
        "en_caso_de"
    )


def consola_interactiva():

    """Ejecuta instrucciones ESP sin requerir un archivo."""

    try:

        ClaseInterpreteESP = cargar_interprete()
        interprete = ClaseInterpreteESP()
        interprete.directorio_modulos = CARPETA_PAQUETES

    except Exception as error:

        print(f"ERROR cargando el interprete: {error}")
        return

    print("ESP interactivo. Escribe 'ayuda' o 'salir'.")

    bloque = []
    profundidad = 0

    while True:

        prompt = "esp ... " if bloque else "esp >>> "

        try:

            linea = input(prompt)

        except (EOFError, KeyboardInterrupt):

            print()
            break

        comando = linea.strip().lower()

        if not bloque and comando in ("salir", "exit", "quit"):
            break

        if not bloque and comando == "ayuda":
            print("Escribe instrucciones ESP. Usa 'fin' para terminar un bloque.")
            print("Comandos: ayuda, salir")
            continue

        if not linea.strip() and not bloque:
            continue

        bloque.append(linea)

        if linea_abre_bloque(linea):
            profundidad += 1

        if comando == "fin" and profundidad:
            profundidad -= 1

        if profundidad:
            continue

        codigo = "\n".join(bloque)
        bloque = []

        try:

            interprete.ejecutar(codigo, reiniciar=False)

        except Exception as error:

            print(f"ERROR: {error}")


def main():

    argumentos = sys.argv[1:]

    if not argumentos:

        consola_interactiva()

        return

    comando = argumentos[0]

    # ========================================================
    # ARCHIVO .ESP
    # ========================================================

    if comando.lower().endswith(
        ".esp"
    ):

        ejecutar_archivo(
            comando
        )

        return

    # ========================================================
    # CONSEGUIR
    # ========================================================

    if comando.lower() == "conseguir":

        if len(argumentos) < 2:

            print(
                "ERROR: falta el nombre "
                "del paquete."
            )

            return

        nombre = argumentos[1]

        contraseña = None

        if len(argumentos) >= 3:

            contraseña = argumentos[2]

        conseguir(
            nombre,
            contraseña
        )

        return

    # ========================================================
    # USAR
    # ========================================================

    if comando.lower() == "usar":

        if len(argumentos) < 2:

            print(
                "ERROR: falta el nombre "
                "del paquete."
            )

            return

        nombre = argumentos[1]

        contraseña = None

        if len(argumentos) >= 3:

            contraseña = argumentos[2]

        usar_paquete(
            nombre,
            contraseña
        )

        return

    # ========================================================
    # PUBLICAR
    # ========================================================

    if comando.lower() == "publicar.esp":

        print()
        print(
            "El sistema de publicación "
            "se ejecuta mediante publicar.esp."
        )
        print()

        return

    # ========================================================
    # DESCONOCIDO
    # ========================================================

    print(
        f"Comando desconocido: {comando}"
    )

    ayuda()


# ============================================================
# COMANDO CLI (para pip install)
# ============================================================

def main_cli():

    """Punto de entrada cuando se instala con pip"""

    main()


# ============================================================
# INICIO REAL
# ============================================================

if __name__ == "__main__":

    main()
