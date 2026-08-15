# ============================================================
# ESP - INTERPRETACIÓN
# ============================================================

import ast
import hashlib
import json
import operator
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

try:
    from traduccion import TraductorESP
except ImportError:
    TraductorESP = None


# ============================================================
# ARCHIVO MANIFIESTO DE EXPORTACIÓN
#
# Si existe este archivo junto al script, define qué funciones,
# variables, archivos o carpetas se pueden exportar (uno por
# línea). Cualquier cosa que NO esté listada aquí nunca podrá
# ser conseguida por otros, aunque exista en el código.
# ============================================================

NOMBRE_ARCHIVO_HERRAMIENTAS = "--herramientas--.esp"


# ============================================================
# RETORNO
# ============================================================

class _RetornoESP:

    def __init__(
        self,
        valor
    ):

        self.valor = valor


# ============================================================
# INTERPRETE
# ============================================================

class InterpreteESP:

    def __init__(
        self,
        traductor=None
    ):

        if traductor is None:

            if TraductorESP is None:

                raise RuntimeError(
                    "No se pudo cargar TraductorESP."
                )

            traductor = TraductorESP()

        self.traductor = traductor

        self.variables = {}

        self.funciones = {}

        self.salida = []

        self.dentro_funcion = False

        self.directorio_modulos = Path.cwd()

        # ====================================================
        # SERVIDOR DE MÓDULOS ESP
        #
        # ESTA ES TU WEB (web.py), NO EL SERVIDOR SIMPLE
        # (servidor.py). CAMBIA ESTA DIRECCIÓN CUANDO TENGAS
        # TU WEB PUBLICADA EN INTERNET.
        #
        # ====================================================

        self.servidor_modulos = os.environ.get(
            "SERVIDOR_MODULOS",
            "https://esp-web-2.onrender.com"
        )


    # ========================================================
    # EJECUTAR
    # ========================================================

    def ejecutar(
        self,
        codigo,
        reiniciar=True
    ):

        if reiniciar:

            self.variables = {}

            self.funciones = {}

            self.salida = []

            self.dentro_funcion = False

        if isinstance(
            codigo,
            str
        ):

            instrucciones = (
                self.traductor.traducir(
                    codigo
                )
            )

        elif isinstance(
            codigo,
            list
        ):

            instrucciones = codigo

        else:

            raise TypeError(
                "El código debe ser texto ESP "
                "o una lista de instrucciones."
            )

        self._registrar_funciones(
            instrucciones
        )

        self._ejecutar_bloque(
            instrucciones
        )

        return self.salida


    # ========================================================
    # REGISTRAR FUNCIONES
    # ========================================================

    def _registrar_funciones(
        self,
        instrucciones
    ):

        for instruccion in instrucciones:

            if (
                isinstance(
                    instruccion,
                    dict
                )
                and
                instruccion.get(
                    "tipo"
                ) == "funcion"
            ):

                nombre = instruccion.get(
                    "nombre"
                )

                if nombre:

                    self.funciones[
                        nombre
                    ] = instruccion


    # ========================================================
    # EJECUTAR BLOQUE
    # ========================================================

    def _ejecutar_bloque(
        self,
        instrucciones
    ):

        for instruccion in instrucciones:

            resultado = (
                self._ejecutar_instruccion(
                    instruccion
                )
            )

            if isinstance(
                resultado,
                _RetornoESP
            ):

                return resultado

        return None


    # ========================================================
    # EJECUTAR INSTRUCCIÓN
    # ========================================================

    def _ejecutar_instruccion(
        self,
        instruccion
    ):

        if not isinstance(
            instruccion,
            dict
        ):

            self.error(
                "instrucción inválida."
            )

        tipo = instruccion.get(
            "tipo"
        )


        # ====================================================
        # FUNCIÓN
        # ====================================================

        if tipo == "funcion":

            return None


        # ====================================================
        # VARIABLE
        # ====================================================

        if tipo == "variable":

            nombre = instruccion.get(
                "nombre"
            )

            self.variables[
                nombre
            ] = self._evaluar(
                instruccion.get(
                    "valor"
                )
            )

            return None


        # ====================================================
        # ASIGNACIÓN
        # ====================================================

        if tipo == "asignacion":

            nombre = instruccion.get(
                "nombre"
            )

            valor = self._evaluar(
                instruccion.get(
                    "valor"
                )
            )

            self._asignar(
                nombre,
                valor
            )

            return None


        # ====================================================
        # MOSTRAR
        # ====================================================

        if tipo == "mostrar_en_terminal":

            self._mostrar(
                self._evaluar(
                    instruccion.get(
                        "contenido"
                    )
                )
            )

            return None


        # ====================================================
        # DEVOLVER
        # ====================================================

        if tipo == "devolver":

            return _RetornoESP(
                self._evaluar(
                    instruccion.get(
                        "valor"
                    )
                )
            )


        # ====================================================
        # LLAMADA
        # ====================================================

        if tipo == "llamada_funcion":

            self._evaluar(
                instruccion.get(
                    "contenido"
                )
            )

            return None


        # ====================================================
        # SI
        # ====================================================

        if tipo == "si":

            return self._ejecutar_si(
                instruccion
            )


        # ====================================================
        # MIENTRAS
        # ====================================================

        if tipo == "mientras":

            return self._ejecutar_mientras(
                instruccion
            )


        # ====================================================
        # EN CASO DE
        # ====================================================

        if tipo == "en_caso_de":

            return self._ejecutar_en_caso_de(
                instruccion
            )


        # ====================================================
        # INTENTA
        # ====================================================

        if tipo == "intenta":

            return self._ejecutar_intenta(
                instruccion
            )


        # ====================================================
        # LISTA
        # ====================================================

        if tipo == "lista":

            nombre = instruccion.get(
                "nombre"
            )

            valor = self._evaluar(
                instruccion.get(
                    "valor"
                )
            )

            if not isinstance(
                valor,
                list
            ):

                self.error(
                    f"'{nombre}' debe contener "
                    "una lista."
                )

            self.variables[
                nombre
            ] = valor

            return None


        # ====================================================
        # DATOS
        # ====================================================

        if tipo == "datos":

            nombre = instruccion.get(
                "nombre"
            )

            valor = self._evaluar(
                instruccion.get(
                    "valor"
                )
            )

            if not isinstance(
                valor,
                dict
            ):

                self.error(
                    f"'{nombre}' debe contener "
                    "un conjunto de datos."
                )

            self.variables[
                nombre
            ] = valor

            return None


        # ====================================================
        # ELEMENTOS
        # ====================================================

        if tipo == "elementos":

            nombre = instruccion.get(
                "nombre"
            )

            lista = self._obtener_variable(
                nombre
            )

            if not isinstance(
                lista,
                list
            ):

                self.error(
                    f"'{nombre}' no es una lista."
                )

            for elemento in lista:

                self._mostrar(
                    elemento
                )

            return None


        # ====================================================
        # AGREGAR A LISTA
        # ====================================================

        if tipo == "agregar_a_lista":

            nombre = instruccion.get(
                "nombre"
            )

            elemento = self._evaluar(
                instruccion.get(
                    "elemento"
                )
            )

            lista = self._obtener_variable(
                nombre
            )

            if not isinstance(
                lista,
                list
            ):

                self.error(
                    f"'{nombre}' no es una lista."
                )

            lista.append(
                elemento
            )

            return None


        # ====================================================
        # ELIMINAR DE LISTA
        # ====================================================

        if tipo == "eliminar_de_lista":

            nombre = instruccion.get(
                "nombre"
            )

            elemento = self._evaluar(
                instruccion.get(
                    "elemento"
                )
            )

            lista = self._obtener_variable(
                nombre
            )

            if not isinstance(
                lista,
                list
            ):

                self.error(
                    f"'{nombre}' no es una lista."
                )

            if elemento not in lista:

                self.error(
                    f"'{elemento}' no existe "
                    f"en la lista '{nombre}'."
                )

            lista.remove(
                elemento
            )

            return None


        # ====================================================
        # EXISTE EN LISTA
        # ====================================================

        if tipo == "existe_en_lista":

            nombre = instruccion.get(
                "nombre"
            )

            elemento = self._evaluar(
                instruccion.get(
                    "elemento"
                )
            )

            lista = self._obtener_variable(
                nombre
            )

            if not isinstance(
                lista,
                list
            ):

                self.error(
                    f"'{nombre}' no es una lista."
                )

            self._mostrar(
                elemento in lista
            )

            return None


        # ====================================================
        # AGREGAR A DATOS
        # ====================================================

        if tipo == "agregar_a_datos":

            nombre = instruccion.get(
                "nombre"
            )

            elemento = self._evaluar(
                instruccion.get(
                    "elemento"
                )
            )

            datos = self._obtener_variable(
                nombre
            )

            if not isinstance(
                datos,
                dict
            ):

                self.error(
                    f"'{nombre}' no contiene datos."
                )

            if not isinstance(
                elemento,
                dict
            ):

                self.error(
                    "el elemento debe ser "
                    "un conjunto de datos."
                )

            datos.update(
                elemento
            )

            return None


        # ====================================================
        # PREGUNTAR
        # ====================================================

        if tipo == "preguntar":

            pregunta = self._evaluar(
                instruccion.get(
                    "contenido"
                )
            )

            self.variables[
                "_respuesta"
            ] = input(
                str(pregunta) + " "
            )

            return None


        # ====================================================
        # CONSEGUIR
        #
        # REVISA PRIMERO SI YA ESTÁ INSTALADO LOCALMENTE.
        # SI NO, LO DESCARGA AUTOMÁTICAMENTE DESDE LA WEB
        # (INCLUYENDO ARCHIVOS Y CARPETAS).
        # ====================================================

        if tipo == "conseguir":

            self._conseguir_modulo_internet(
                instruccion.get(
                    "modulo"
                ),
                instruccion.get(
                    "contraseña"
                ),
                instruccion.get(
                    "elemento"
                )
            )

            return None


        # ====================================================
        # EXTRAER
        # ====================================================

        if tipo == "extraer":

            return self._ejecutar_extraer(
                instruccion
            )


        # ====================================================
        # EXPORTAR
        # ====================================================

        if tipo == "exportar":

            self._exportar(
                instruccion.get(
                    "contenido"
                )
            )

            return None


        # ====================================================
        # EXPORTAR HERRAMIENTAS
        # ====================================================

        if tipo == "exportar_herramientas":

            self._exportar_herramientas(
                instruccion.get(
                    "contenido"
                )
            )

            return None


        # ====================================================
        # DESINSTALAR
        # ====================================================

        if tipo == "desinstalar":

            return self._desinstalar(
                instruccion.get(
                    "contenido"
                )
            )


        self.error(
            f"Instrucción no soportada: {tipo}"
        )


    # ========================================================
    # SI
    # ========================================================

    def _ejecutar_si(
        self,
        instruccion
    ):

        for rama in instruccion.get(
            "ramas",
            []
        ):

            if self._es_verdadero(
                self._evaluar(
                    rama.get(
                        "condicion"
                    )
                )
            ):

                return self._ejecutar_bloque(
                    rama.get(
                        "instrucciones",
                        []
                    )
                )

        return self._ejecutar_bloque(
            instruccion.get(
                "si_no",
                []
            )
        )


    # ========================================================
    # MIENTRAS
    # ========================================================

    def _ejecutar_mientras(
        self,
        instruccion
    ):

        condicion = instruccion.get(
            "condicion"
        )

        repeticiones = 0

        while self._es_verdadero(
            self._evaluar(
                condicion
            )
        ):

            repeticiones += 1

            if repeticiones > 100000:

                self.error(
                    "el ciclo 'mientras' "
                    "superó el límite de seguridad."
                )

            resultado = self._ejecutar_bloque(
                instruccion.get(
                    "instrucciones",
                    []
                )
            )

            if isinstance(
                resultado,
                _RetornoESP
            ):

                return resultado

        return None


    # ========================================================
    # EN CASO DE
    # ========================================================

    def _ejecutar_en_caso_de(
        self,
        instruccion
    ):

        valor = self._evaluar(
            instruccion.get(
                "valor"
            )
        )

        for caso in instruccion.get(
            "casos",
            []
        ):

            if valor == self._evaluar(
                caso.get(
                    "valor"
                )
            ):

                return self._ejecutar_bloque(
                    caso.get(
                        "instrucciones",
                        []
                    )
                )

        return self._ejecutar_bloque(
            instruccion.get(
                "si_no",
                []
            )
        )


    # ========================================================
    # INTENTA
    # ========================================================

    def _ejecutar_intenta(
        self,
        instruccion
    ):

        try:

            return self._ejecutar_bloque(
                instruccion.get(
                    "instrucciones",
                    []
                )
            )

        except Exception:

            return self._ejecutar_bloque(
                instruccion.get(
                    "si_no_puede",
                    []
                )
            )


    # ========================================================
    # CONSEGUIR (usa la WEB ESP: soporta archivos y carpetas,
    # revisa local primero, instala automáticamente si falta)
    # ========================================================

    def _conseguir_modulo_internet(
        self,
        modulo,
        contraseña=None,
        elemento=None
    ):

        if not modulo:

            self.error(
                "falta el nombre del módulo."
            )

        modulo = str(
            modulo
        ).strip().strip(
            "\"'"
        )

        if not modulo:

            self.error(
                "falta el nombre del módulo."
            )

        if elemento is not None:

            elemento = str(
                elemento
            ).strip().strip(
                "\"'"
            )

            if not elemento:

                elemento = None

        # ----------------------------------------------------
        # 1. ¿YA ESTÁ INSTALADO LOCALMENTE?
        #    (busca el archivo de metadatos nombre.espmod)
        # ----------------------------------------------------

        carpeta_paquete = (
            self.directorio_modulos / modulo
        )

        ruta_meta = self._resolver_modulo(
            modulo
        )

        if ruta_meta.exists():

            try:

                paquete = json.loads(
                    ruta_meta.read_text(
                        encoding="utf-8"
                    )
                )

            except Exception:

                paquete = None

            if paquete is not None:

                if elemento is None:

                    self._cargar_paquete_en_memoria(
                        modulo,
                        paquete,
                        carpeta_paquete
                    )

                    es_literal = paquete.get(
                        "es_literal",
                        False
                    )

                    if es_literal:

                        self._mostrar(
                            f"módulo '{modulo}' cargado "
                            "(literal: acceso directo)"
                        )

                    else:

                        self._mostrar(
                            f"módulo '{modulo}' cargado. Acceso: "
                            f"{modulo}.variable, {modulo}.funcion"
                        )

                else:

                    encontrado = (
                        self._cargar_elemento_en_memoria(
                            paquete,
                            elemento
                        )
                    )

                    if not encontrado:

                        self.error(
                            f"no se encontró '{elemento}' "
                            f"en el módulo '{modulo}' "
                            "(instalado localmente)."
                        )

                    self._mostrar(
                        f"'{elemento}' conseguido del "
                        f"módulo '{modulo}' (ya instalado)."
                    )

                return

        # ----------------------------------------------------
        # 2. NO ESTÁ INSTALADO: SE DESCARGA DE LA WEB
        # ----------------------------------------------------

        datos = {
            "modulo": modulo
        }

        if contraseña is not None:

            contraseña = str(
                contraseña
            ).strip().strip(
                "\"'"
            )

            datos[
                "contraseña"
            ] = contraseña

        contenido = json.dumps(
            datos,
            ensure_ascii=False
        ).encode(
            "utf-8"
        )

        url = (
            self.servidor_modulos.rstrip("/")
            + "/api/conseguir"
        )

        solicitud = Request(
            url,
            data=contenido,
            headers={
                "Content-Type":
                    "application/json",
                "User-Agent":
                    "ESP-Language"
            },
            method="POST"
        )

        try:

            with urlopen(
                solicitud,
                timeout=15
            ) as respuesta:

                datos_respuesta = respuesta.read()

        except HTTPError as error:

            try:

                cuerpo = error.read().decode(
                    "utf-8"
                )

                informacion = json.loads(
                    cuerpo
                )

                mensaje = informacion.get(
                    "error",
                    "Error del servidor."
                )

                self.error(
                    mensaje
                )

            except RuntimeError:

                raise

            except Exception:

                self.error(
                    f"el servidor respondió "
                    f"con HTTP {error.code}."
                )

        except URLError as error:

            self.error(
                "no se pudo conectar con "
                f"la web ESP: {error.reason}"
            )

        except TimeoutError:

            self.error(
                "tiempo agotado al conectar "
                "con la web ESP."
            )

        except Exception as error:

            self.error(
                f"no se pudo conseguir "
                f"el módulo: {error}"
            )

        try:

            paquete = json.loads(
                datos_respuesta.decode(
                    "utf-8"
                )
            )

        except Exception:

            self.error(
                "la web ESP devolvió "
                "una respuesta inválida."
            )

        if not isinstance(
            paquete,
            dict
        ):

            self.error(
                "la web ESP devolvió "
                "un módulo inválido."
            )

        if paquete.get(
            "esp_modulo"
        ) != 1:

            self.error(
                "el archivo recibido no "
                "es un módulo ESP válido."
            )

        nombre = paquete.get(
            "nombre"
        )

        if not nombre:

            self.error(
                "el módulo recibido no "
                "tiene nombre."
            )

        # ----------------------------------------------------
        # 3. GUARDAR METADATOS (.espmod)
        # ----------------------------------------------------

        ruta = self._resolver_modulo(
            nombre
        )

        try:

            ruta.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            ruta.write_text(
                json.dumps(
                    paquete,
                    ensure_ascii=False,
                    indent=4
                ),
                encoding="utf-8"
            )

        except OSError as error:

            self.error(
                f"no se pudo instalar "
                f"el módulo '{nombre}': {error}"
            )

        # ----------------------------------------------------
        # 4. INSTALAR ARCHIVOS Y CARPETAS DEL PAQUETE
        # ----------------------------------------------------

        carpeta_destino = (
            self.directorio_modulos / nombre
        )

        # el paquete siempre se instala COMPLETO en disco,
        # aunque solo se pida un elemento: así queda cacheado
        # para la próxima vez y evita bajarlo de nuevo.

        self._instalar_archivos_paquete(
            paquete,
            carpeta_destino
        )

        # ----------------------------------------------------
        # 5. CARGAR EN MEMORIA (todo o solo el elemento pedido)
        # ----------------------------------------------------

        if elemento is None:

            self._cargar_paquete_en_memoria(
                nombre,
                paquete,
                carpeta_destino
            )

            es_literal = paquete.get(
                "es_literal",
                False
            )

            if es_literal:

                self._mostrar(
                    f"módulo '{nombre}' conseguido "
                    "(literal: acceso directo)"
                )

            else:

                self._mostrar(
                    f"módulo '{nombre}' conseguido. Acceso: "
                    f"{nombre}.variable, {nombre}.funcion"
                )

        else:

            encontrado = (
                self._cargar_elemento_en_memoria(
                    paquete,
                    elemento
                )
            )

            if not encontrado:

                self.error(
                    f"no se encontró '{elemento}' "
                    f"en el módulo '{nombre}'."
                )

            self._mostrar(
                f"'{elemento}' conseguido del "
                f"módulo '{nombre}'."
            )


    # ========================================================
    # INSTALAR ARCHIVOS/CARPETAS DE UN PAQUETE EN DISCO
    #
    # "archivos" es una lista de:
    #     { "nombre": "utilidades/matematicas.esp",
    #       "contenido": "..." }
    #
    # Los nombres con "/" crean subcarpetas automáticamente.
    # ========================================================

    def _instalar_archivos_paquete(
        self,
        paquete,
        carpeta_destino
    ):

        archivos = paquete.get(
            "archivos",
            []
        )

        if not isinstance(
            archivos,
            list
        ) or not archivos:

            return

        carpeta_destino.mkdir(
            parents=True,
            exist_ok=True
        )

        carpeta_real = carpeta_destino.resolve()

        for archivo in archivos:

            if not isinstance(
                archivo,
                dict
            ):

                continue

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

                continue

            if not isinstance(
                contenido,
                str
            ):

                continue

            nombre_archivo = (
                nombre_archivo.replace(
                    "\\",
                    "/"
                )
            )

            ruta_archivo = (
                carpeta_destino
                /
                nombre_archivo
            ).resolve()

            try:

                ruta_archivo.relative_to(
                    carpeta_real
                )

            except ValueError:

                # evita que un nombre malicioso escriba
                # fuera de la carpeta del paquete
                continue

            ruta_archivo.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            ruta_archivo.write_text(
                contenido,
                encoding="utf-8"
            )


    # ========================================================
    # CARGAR VARIABLES/FUNCIONES DE UN PAQUETE EN MEMORIA
    #
    # - variables/funciones sueltas del paquete
    # - además, cualquier archivo .esp dentro de "archivos"
    #   se traduce y sus funciones/variables quedan
    #   disponibles automáticamente
    # ========================================================

    def _cargar_paquete_en_memoria(
        self,
        nombre_modulo,
        paquete,
        carpeta_paquete
    ):

        es_literal = paquete.get(
            "es_literal",
            False
        )

        if es_literal:

            # Cargar literal: variables y funciones van al scope global
            for nombre_variable, valor in paquete.get(
                "variables",
                {}
            ).items():

                self.variables[
                    nombre_variable
                ] = valor

            for nombre_funcion, funcion in paquete.get(
                "funciones",
                {}
            ).items():

                self.funciones[
                    nombre_funcion
                ] = funcion

        else:

            # Cargar como namespace: todo en un objeto
            modulo_obj = {}

            for nombre_variable, valor in paquete.get(
                "variables",
                {}
            ).items():

                modulo_obj[
                    nombre_variable
                ] = valor

            for nombre_funcion, funcion in paquete.get(
                "funciones",
                {}
            ).items():

                modulo_obj[
                    nombre_funcion
                ] = funcion

            self.variables[
                nombre_modulo
            ] = modulo_obj

        for archivo in paquete.get(
            "archivos",
            []
        ):

            if not isinstance(
                archivo,
                dict
            ):

                continue

            nombre_archivo = archivo.get(
                "nombre",
                ""
            )

            contenido = archivo.get(
                "contenido"
            )

            if not isinstance(
                contenido,
                str
            ):

                continue

            if not nombre_archivo.endswith(
                ".esp"
            ):

                continue

            try:

                instrucciones = (
                    self.traductor.traducir(
                        contenido
                    )
                )

            except Exception:

                continue

            self._registrar_funciones(
                instrucciones
            )

            for inst in instrucciones:

                if inst.get(
                    "tipo"
                ) == "variable":

                    if es_literal:

                        self.variables[
                            inst["nombre"]
                        ] = self._evaluar(
                            inst.get(
                                "valor"
                            )
                        )

                    else:

                        modulo_obj[
                            inst["nombre"]
                        ] = self._evaluar(
                            inst.get(
                                "valor"
                            )
                        )


    # ========================================================
    # CARGAR SOLO UN ELEMENTO (función o variable) DE UN
    # PAQUETE EN MEMORIA — usado por "conseguir modulo.elemento"
    #
    # OJO: si ese elemento depende de otras funciones del
    # mismo módulo que no se piden, esas dependencias NO se
    # cargan y fallarán al llamarlas. Para módulos con
    # funciones que se apoyan entre sí, conviene traer el
    # módulo completo con "conseguir modulo".
    # ========================================================

    def _cargar_elemento_en_memoria(
        self,
        paquete,
        elemento
    ):

        # ----------------------------------------------------
        # 1. VARIABLES SUELTAS DEL PAQUETE
        # ----------------------------------------------------

        variables_paquete = paquete.get(
            "variables",
            {}
        )

        if elemento in variables_paquete:

            self.variables[
                elemento
            ] = variables_paquete[
                elemento
            ]

            return True

        # ----------------------------------------------------
        # 2. FUNCIONES SUELTAS DEL PAQUETE
        # ----------------------------------------------------

        funciones_paquete = paquete.get(
            "funciones",
            {}
        )

        if elemento in funciones_paquete:

            self.funciones[
                elemento
            ] = funciones_paquete[
                elemento
            ]

            return True

        # ----------------------------------------------------
        # 3. BUSCAR DENTRO DE LOS ARCHIVOS .esp DEL PAQUETE
        # ----------------------------------------------------

        for archivo in paquete.get(
            "archivos",
            []
        ):

            if not isinstance(
                archivo,
                dict
            ):

                continue

            nombre_archivo = archivo.get(
                "nombre",
                ""
            )

            contenido = archivo.get(
                "contenido"
            )

            if not isinstance(
                contenido,
                str
            ):

                continue

            if not nombre_archivo.endswith(
                ".esp"
            ):

                continue

            try:

                instrucciones = (
                    self.traductor.traducir(
                        contenido
                    )
                )

            except Exception:

                continue

            for inst in instrucciones:

                if (
                    inst.get("tipo") == "funcion"
                    and
                    inst.get("nombre") == elemento
                ):

                    self.funciones[
                        elemento
                    ] = inst

                    return True

                if (
                    inst.get("tipo") == "variable"
                    and
                    inst.get("nombre") == elemento
                ):

                    self.variables[
                        elemento
                    ] = self._evaluar(
                        inst.get("valor")
                    )

                    return True

        return False


    # ========================================================
    # EXTRAER
    # ========================================================

    def _ejecutar_extraer(
        self,
        instruccion
    ):

        archivo = instruccion.get(
            "archivo"
        )

        elemento = instruccion.get(
            "elemento"
        )

        ruta = self._resolver_modulo(
            archivo
        )

        if not ruta.exists():

            self.error(
                f"no existe el archivo '{archivo}'."
            )

        codigo = ruta.read_text(
            encoding="utf-8"
        )

        instrucciones = self.traductor.traducir(
            codigo
        )

        self._registrar_funciones(
            instrucciones
        )

        for inst in instrucciones:

            if inst.get(
                "tipo"
            ) == "variable":

                self.variables[
                    inst["nombre"]
                ] = self._evaluar(
                    inst.get(
                        "valor"
                    )
                )

        if (
            elemento not in self.funciones
            and
            elemento not in self.variables
        ):

            self.error(
                f"no se encontró '{elemento}' "
                f"en '{archivo}'."
            )

        return None


    # ========================================================
    # EXPORTAR
    #
    # (por ahora sigue igual, se actualiza en el paso 2)
    # ========================================================

    def _exportar(
        self,
        contenido
    ):

        partes = self._separar_argumentos_sencillos(
            contenido
        )

        if not partes:

            self.error(
                "uso correcto: "
                "exportar nombre_modulo "
                "[elemento1 elemento2 ...]"
            )

        modulo = partes[0]

        elementos_manifesto = self._leer_herramientas()

        if elementos_manifesto:

            self._empaquetar_y_publicar(
                modulo,
                elementos_manifesto
            )

            return

        elementos = partes[1:]

        if not elementos:

            self.error(
                "no escribiste qué exportar y no "
                f"existe '{NOMBRE_ARCHIVO_HERRAMIENTAS}'. "
                "Escribe 'exportar modulo elemento1 "
                "elemento2 ...' o crea ese archivo listando "
                "(uno por línea) lo que se puede compartir."
            )

        self._empaquetar_y_publicar(
            modulo,
            elementos
        )


    # ========================================================
    # EXPORTAR_HERRAMIENTAS
    #
    # Siempre usa el archivo --herramientas--.esp como única
    # fuente de verdad de lo que se puede exportar. No acepta
    # elementos escritos a mano.
    #
    # Uso: exportar_herramientas nombre_modulo
    # ========================================================

    def _exportar_herramientas(
        self,
        contenido
    ):

        partes = self._separar_argumentos_sencillos(
            contenido
        )

        if not partes:

            self.error(
                "uso correcto: "
                "exportar_herramientas nombre_modulo"
            )

        modulo = partes[0]

        es_literal, elementos = self._leer_herramientas()

        if not elementos:

            self.error(
                f"no existe '{NOMBRE_ARCHIVO_HERRAMIENTAS}' "
                "o está vacío. Crea ese archivo junto a tu "
                "script y lista ahí, uno por línea, lo que "
                "se puede exportar."
            )

        self._empaquetar_y_publicar(
            modulo,
            elementos,
            es_literal
        )


    # ========================================================
    # LEER --herramientas--.esp
    #
    # Lee el manifiesto de exportación: una lista de nombres
    # (funciones, variables, archivos o carpetas), uno por
    # línea. Líneas vacías o que empiecen con "!" se ignoran.
    # ========================================================

    def _leer_herramientas(
        self
    ):

        ruta = (
            Path.cwd()
            /
            NOMBRE_ARCHIVO_HERRAMIENTAS
        )

        if not ruta.exists():

            return (
                False,
                []
            )

        es_literal = False

        nombres = []

        for linea in ruta.read_text(
            encoding="utf-8"
        ).splitlines():

            linea = linea.strip()

            if not linea:

                continue

            if linea.startswith(
                "!"
            ):

                continue

            if linea == "herramientas_literal":

                es_literal = True

                continue

            nombres.append(
                linea
            )

        return (
            es_literal,
            nombres
        )


    # ========================================================
    # EMPAQUETAR Y PUBLICAR
    #
    # Recibe ya resuelta la lista de elementos a exportar
    # (venga de argumentos escritos a mano o del manifiesto
    # --herramientas--.esp) y hace el resto: buscarlos,
    # armar el paquete, preguntar visibilidad, publicar en
    # la web y guardar copia local.
    # ========================================================

    def _empaquetar_y_publicar(
        self,
        modulo,
        elementos,
        es_literal=False
    ):

        variables = {}

        funciones = {}

        archivos = []

        # ----------------------------------------------------
        # SOLO SE EMPAQUETA LO QUE EL AUTOR LISTA AQUÍ.
        # NADA MÁS QUEDA DISPONIBLE PARA "conseguir".
        # ----------------------------------------------------

        for elemento in elementos:

            elemento = elemento.strip().strip(
                "\"'"
            )

            if not elemento:

                continue

            if elemento in self.funciones:

                funciones[
                    elemento
                ] = self.funciones[
                    elemento
                ]

                continue

            if elemento in self.variables:

                variables[
                    elemento
                ] = self.variables[
                    elemento
                ]

                continue

            ruta = Path(
                elemento
            )

            if ruta.exists():

                if ruta.is_dir():

                    for archivo_en_carpeta in ruta.rglob(
                        "*"
                    ):

                        if archivo_en_carpeta.is_file():

                            relativo = (
                                archivo_en_carpeta
                                .relative_to(
                                    ruta.parent
                                )
                                .as_posix()
                            )

                            archivos.append({
                                "nombre": relativo,
                                "contenido":
                                    archivo_en_carpeta.read_text(
                                        encoding="utf-8"
                                    )
                            })

                else:

                    archivos.append({
                        "nombre": ruta.name,
                        "contenido":
                            ruta.read_text(
                                encoding="utf-8"
                            )
                    })

                continue

            self.error(
                f"no existe '{elemento}' como función, "
                "variable, archivo o carpeta para exportar."
            )

        if (
            not variables
            and
            not funciones
            and
            not archivos
        ):

            self.error(
                "no se encontró nada para exportar."
            )

        print(
            "=" * 60
        )

        print(
            "                     EXPORTAR ESP"
        )

        print(
            "=" * 60
        )

        print(
            f"Funciones: {list(funciones.keys())}"
        )

        print(
            f"Variables: {list(variables.keys())}"
        )

        print(
            f"Archivos/carpetas: {len(archivos)}"
        )

        print(
            "1. publico"
        )

        print(
            "2. privado"
        )

        opcion = input(
            "¿Deseas exportar publico "
            "o privado? "
        ).strip().lower()

        visibilidad = None

        contraseña_hash = None

        if opcion in (
            "1",
            "publico",
            "público"
        ):

            visibilidad = "publico"

            contraseña_hash = None

        elif opcion in (
            "2",
            "privado",
            "privada"
        ):

            visibilidad = "privado"

            contraseña = input(
                "Escribe la contraseña: "
            )

            if not contraseña:

                self.error(
                    "la contraseña no puede "
                    "estar vacía."
                )

            contraseña_hash = (
                self._hash_password(
                    contraseña
                )
            )

        else:

            self.error(
                "debes elegir publico "
                "o privado."
            )

        paquete = {

            "esp_modulo": 1,

            "nombre": modulo,

            "visibilidad": visibilidad,

            "contraseña_hash":
                contraseña_hash,

            "es_literal": es_literal,

            "variables":
                variables,

            "funciones":
                funciones,

            "archivos":
                archivos
        }

        # ----------------------------------------------------
        # PUBLICAR EN LA WEB (para que otros puedan "conseguir")
        # ----------------------------------------------------

        url = (
            self.servidor_modulos.rstrip("/")
            + "/api/publicar"
        )

        cuerpo = json.dumps(
            paquete,
            ensure_ascii=False
        ).encode(
            "utf-8"
        )

        solicitud = Request(
            url,
            data=cuerpo,
            headers={
                "Content-Type":
                    "application/json",
                "User-Agent":
                    "ESP-Language"
            },
            method="POST"
        )

        try:

            with urlopen(
                solicitud,
                timeout=15
            ) as respuesta:

                respuesta.read()

        except HTTPError as error:

            try:

                cuerpo_error = json.loads(
                    error.read().decode(
                        "utf-8"
                    )
                )

                self.error(
                    cuerpo_error.get(
                        "error",
                        f"HTTP {error.code}"
                    )
                )

            except RuntimeError:

                raise

            except Exception:

                self.error(
                    f"la web respondió "
                    f"con HTTP {error.code}."
                )

        except URLError as error:

            self.error(
                "no se pudo conectar con "
                f"la web ESP: {error.reason}"
            )

        # ----------------------------------------------------
        # GUARDAR COPIA LOCAL (para que "conseguir" lo detecte
        # sin necesitar internet si ya lo tienes en este equipo)
        # ----------------------------------------------------

        ruta = self._resolver_modulo(
            modulo
        )

        ruta.write_text(
            json.dumps(
                paquete,
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        self._mostrar(
            f"módulo '{modulo}' exportado correctamente "
            f"({len(funciones)} función(es), "
            f"{len(variables)} variable(s), "
            f"{len(archivos)} archivo(s), {visibilidad})."
        )


    # ========================================================
    # DESINSTALAR
    # ========================================================

    def _desinstalar(
        self,
        contenido
    ):

        modulo = (
            contenido.strip()
            if isinstance(
                contenido,
                str
            )
            else ""
        )

        modulo = modulo.strip(
            "\"'"
        )

        if not modulo:

            self.error(
                "falta el nombre del módulo "
                "para desinstalar."
            )

        ruta = self._resolver_modulo(
            modulo
        )

        if not ruta.exists():

            self.error(
                f"no existe el módulo "
                f"'{modulo}'."
            )

        ruta.unlink()

        self._mostrar(
            f"módulo '{modulo}' desinstalado."
        )

        return None


    # ========================================================
    # EXPRESIONES
    # ========================================================

    def _evaluar(
        self,
        expresion
    ):

        if expresion is None:

            return None

        if not isinstance(
            expresion,
            str
        ):

            return expresion

        expresion = expresion.strip()

        if not expresion:

            return None

        if expresion == "verdadero":

            return True

        if expresion == "falso":

            return False

        if self._es_texto(
            expresion
        ):

            try:

                return ast.literal_eval(
                    expresion
                )

            except Exception:

                return expresion[1:-1]

        if (
            (
                expresion.startswith("{")
                and
                expresion.endswith("}")
            )
            or
            (
                expresion.startswith("[")
                and
                expresion.endswith("]")
            )
        ):

            try:

                return ast.literal_eval(
                    expresion
                )

            except Exception:

                pass

        llamada = self._separar_llamada(
            expresion
        )

        if (
            llamada is not None
            and
            llamada[0] in self.funciones
        ):

            return self._llamar_funcion(
                llamada[0],
                llamada[1]
            )

        acceso = self._evaluar_acceso(
            expresion
        )

        if acceso is not None:

            return acceso

        patron_atributo = re.fullmatch(
            r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+",
            expresion
        )

        if patron_atributo is not None:

            partes = expresion.split(".")

            valor = self._obtener_variable(
                partes[0]
            )

            for parte in partes[1:]:

                if isinstance(
                    valor,
                    dict
                ):

                    if parte not in valor:

                        self.error(
                            f"la clave '{parte}' "
                            f"no existe en los datos "
                            f"'{partes[0]}'."
                        )

                    valor = valor[parte]

                    continue

                if hasattr(
                    valor,
                    parte
                ):

                    valor = getattr(
                        valor,
                        parte
                    )

                    continue

                self.error(
                    f"'{partes[0]}' no tiene "
                    f"el atributo '{parte}'."
                )

            return valor

        expresion_python = (
            self._convertir_logicos(
                expresion
            )
        )

        expresion_python = (
            self._reemplazar_accesos(
                expresion_python
            )
        )

        expresion_python = (
            self._reemplazar_variables(
                expresion_python
            )
        )

        try:

            arbol = ast.parse(
                expresion_python,
                mode="eval"
            )

            return self._evaluar_ast(
                arbol.body
            )

        except NameError as error:

            nombre = (
                self._extraer_nombre_error(
                    str(error)
                )
            )

            self.error(
                f"variable '{nombre}' "
                "no definida."
            )

        except ZeroDivisionError:

            self.error(
                "no se puede dividir "
                "entre cero."
            )

        except Exception as error:

            if self._es_nombre(
                expresion
            ):

                return self._obtener_variable(
                    expresion
                )

            self.error(
                f"no se pudo evaluar "
                f"'{expresion}': {error}"
            )


    # ========================================================
    # ACCESO
    # ========================================================

    def _evaluar_acceso(
        self,
        expresion
    ):

        coincidencia = re.fullmatch(
            r"([A-Za-z_]\w*)\s*\[\s*(.+?)\s*\]",
            expresion,
            re.DOTALL
        )

        if not coincidencia:

            return None

        nombre = coincidencia.group(
            1
        )

        clave_texto = coincidencia.group(
            2
        )

        objeto = self._obtener_variable(
            nombre
        )

        clave = self._evaluar(
            clave_texto
        )

        if isinstance(
            objeto,
            list
        ):

            if not isinstance(
                clave,
                int
            ):

                self.error(
                    "el índice de una lista "
                    "debe ser entero."
                )

            if (
                clave < 1
                or
                clave > len(objeto)
            ):

                self.error(
                    f"el índice {clave} "
                    f"no existe en la lista "
                    f"'{nombre}'."
                )

            return objeto[
                clave - 1
            ]

        if isinstance(
            objeto,
            dict
        ):

            if clave not in objeto:

                self.error(
                    f"la clave '{clave}' "
                    f"no existe en los datos "
                    f"'{nombre}'."
                )

            return objeto[
                clave
            ]

        self.error(
            f"'{nombre}' no se puede indexar."
        )


    # ========================================================
    # LÓGICOS
    # ========================================================

    def _convertir_logicos(
        self,
        expresion
    ):

        resultado = expresion

        resultado = re.sub(
            r"\bverdadero\b",
            "True",
            resultado
        )

        resultado = re.sub(
            r"\bfalso\b",
            "False",
            resultado
        )

        resultado = re.sub(
            r"\by\b",
            "and",
            resultado
        )

        resultado = re.sub(
            r"\bo\b",
            "or",
            resultado
        )

        resultado = re.sub(
            r"\bno\b",
            "not",
            resultado
        )

        return resultado


    # ========================================================
    # REEMPLAZAR ACCESOS
    # ========================================================

    def _reemplazar_accesos(
        self,
        expresion
    ):

        resultado = expresion

        patron = re.compile(
            r"([A-Za-z_]\w*)\s*\[\s*"
            r"(\"(?:\\.|[^\"])*\"|'(?:\\.|[^'])*'|-?\d+)"
            r"\s*\]"
        )

        def reemplazar(
            coincidencia
        ):

            nombre = coincidencia.group(
                1
            )

            clave_texto = coincidencia.group(
                2
            )

            if nombre not in self.variables:

                return coincidencia.group(
                    0
                )

            try:

                clave = ast.literal_eval(
                    clave_texto
                )

            except Exception:

                return coincidencia.group(
                    0
                )

            objeto = self.variables[
                nombre
            ]

            if (
                isinstance(objeto, list)
                and
                isinstance(clave, int)
            ):

                if (
                    1 <= clave
                    <= len(objeto)
                ):

                    return repr(
                        objeto[
                            clave - 1
                        ]
                    )

                self.error(
                    f"el índice {clave} "
                    f"no existe en la lista "
                    f"'{nombre}'."
                )

            if isinstance(
                objeto,
                dict
            ):

                if clave in objeto:

                    return repr(
                        objeto[
                            clave
                        ]
                    )

                self.error(
                    f"la clave '{clave}' "
                    f"no existe en los datos "
                    f"'{nombre}'."
                )

            return coincidencia.group(
                0
            )

        return patron.sub(
            reemplazar,
            resultado
        )


    # ========================================================
    # REEMPLAZAR VARIABLES
    # ========================================================

    def _reemplazar_variables(
        self,
        expresion
    ):

        resultado = expresion

        nombres = sorted(
            self.variables.keys(),
            key=len,
            reverse=True
        )

        for nombre in nombres:

            valor = self.variables[
                nombre
            ]

            resultado = re.sub(
                rf"\b{re.escape(nombre)}\b",
                repr(valor),
                resultado
            )

        return resultado


    # ========================================================
    # AST
    # ========================================================

    def _evaluar_ast(
        self,
        nodo
    ):

        if isinstance(
            nodo,
            ast.Constant
        ):

            return nodo.value

        if isinstance(
            nodo,
            ast.Name
        ):

            if nodo.id == "True":

                return True

            if nodo.id == "False":

                return False

            return self._obtener_variable(
                nodo.id
            )

        if isinstance(
            nodo,
            ast.Attribute
        ):

            valor = self._evaluar_ast(
                nodo.value
            )

            nombre = nodo.attr

            if isinstance(
                valor,
                dict
            ):

                if nombre not in valor:

                    self.error(
                        f"la clave '{nombre}' "
                        f"no existe en los datos."
                    )

                return valor[nombre]

            if hasattr(
                valor,
                nombre
            ):

                return getattr(
                    valor,
                    nombre
                )

            self.error(
                f"el valor no tiene el atributo '{nombre}'."
            )

        if isinstance(
            nodo,
            ast.List
        ):

            return [
                self._evaluar_ast(x)
                for x in nodo.elts
            ]

        if isinstance(
            nodo,
            ast.Tuple
        ):

            return tuple(
                self._evaluar_ast(x)
                for x in nodo.elts
            )

        if isinstance(
            nodo,
            ast.Dict
        ):

            resultado = {}

            for clave, valor in zip(
                nodo.keys,
                nodo.values
            ):

                resultado[
                    self._evaluar_ast(
                        clave
                    )
                ] = self._evaluar_ast(
                    valor
                )

            return resultado

        if isinstance(
            nodo,
            ast.Subscript
        ):

            objeto = self._evaluar_ast(
                nodo.value
            )

            indice = self._evaluar_ast(
                nodo.slice
            )

            if isinstance(
                objeto,
                list
            ):

                if not isinstance(
                    indice,
                    int
                ):

                    self.error(
                        "el índice de una lista "
                        "debe ser entero."
                    )

                if (
                    indice < 1
                    or
                    indice > len(objeto)
                ):

                    self.error(
                        f"el índice {indice} "
                        "no existe en la lista."
                    )

                return objeto[
                    indice - 1
                ]

            if isinstance(
                objeto,
                dict
            ):

                if indice not in objeto:

                    self.error(
                        f"la clave '{indice}' "
                        "no existe en los datos."
                    )

                return objeto[
                    indice
                ]

            self.error(
                "el objeto no se puede indexar."
            )

        if isinstance(
            nodo,
            ast.BinOp
        ):

            izquierda = self._evaluar_ast(
                nodo.left
            )

            derecha = self._evaluar_ast(
                nodo.right
            )

            operaciones = {

                ast.Add:
                    operator.add,

                ast.Sub:
                    operator.sub,

                ast.Mult:
                    operator.mul,

                ast.Div:
                    operator.truediv,

                ast.FloorDiv:
                    operator.floordiv,

                ast.Mod:
                    operator.mod,

                ast.Pow:
                    operator.pow
            }

            funcion = operaciones.get(
                type(nodo.op)
            )

            if funcion is None:

                self.error(
                    "operador matemático "
                    "no soportado."
                )

            return funcion(
                izquierda,
                derecha
            )

        if isinstance(
            nodo,
            ast.UnaryOp
        ):

            valor = self._evaluar_ast(
                nodo.operand
            )

            if isinstance(
                nodo.op,
                ast.USub
            ):

                return -valor

            if isinstance(
                nodo.op,
                ast.UAdd
            ):

                return +valor

            if isinstance(
                nodo.op,
                ast.Not
            ):

                return not self._es_verdadero(
                    valor
                )

            self.error(
                "operador unario "
                "no soportado."
            )

        if isinstance(
            nodo,
            ast.Compare
        ):

            izquierda = self._evaluar_ast(
                nodo.left
            )

            for operador_ast, comparador in zip(
                nodo.ops,
                nodo.comparators
            ):

                derecha = self._evaluar_ast(
                    comparador
                )

                if not self._comparar(
                    izquierda,
                    operador_ast,
                    derecha
                ):

                    return False

                izquierda = derecha

            return True

        if isinstance(
            nodo,
            ast.BoolOp
        ):

            if isinstance(
                nodo.op,
                ast.And
            ):

                for valor in nodo.values:

                    if not self._es_verdadero(
                        self._evaluar_ast(
                            valor
                        )
                    ):

                        return False

                return True

            if isinstance(
                nodo.op,
                ast.Or
            ):

                for valor in nodo.values:

                    if self._es_verdadero(
                        self._evaluar_ast(
                            valor
                        )
                    ):

                        return True

                return False

        if isinstance(
            nodo,
            ast.Call
        ):

            if not isinstance(
                nodo.func,
                ast.Name
            ):

                self.error(
                    "llamada de función inválida."
                )

            argumentos = [
                self._evaluar_ast(x)
                for x in nodo.args
            ]

            return self._llamar_funcion_valores(
                nodo.func.id,
                argumentos
            )

        self.error(
            f"expresión no soportada: "
            f"{type(nodo).__name__}"
        )


    # ========================================================
    # COMPARAR
    # ========================================================

    def _comparar(
        self,
        izquierda,
        operador_ast,
        derecha
    ):

        if isinstance(
            operador_ast,
            ast.Eq
        ):

            return izquierda == derecha

        if isinstance(
            operador_ast,
            ast.NotEq
        ):

            return izquierda != derecha

        if isinstance(
            operador_ast,
            ast.Gt
        ):

            return izquierda > derecha

        if isinstance(
            operador_ast,
            ast.Lt
        ):

            return izquierda < derecha

        if isinstance(
            operador_ast,
            ast.GtE
        ):

            return izquierda >= derecha

        if isinstance(
            operador_ast,
            ast.LtE
        ):

            return izquierda <= derecha

        if isinstance(
            operador_ast,
            ast.In
        ):

            return izquierda in derecha

        if isinstance(
            operador_ast,
            ast.NotIn
        ):

            return izquierda not in derecha

        self.error(
            "operador de comparación "
            "no soportado."
        )


    # ========================================================
    # FUNCIONES
    # ========================================================

    def _separar_llamada(
        self,
        expresion
    ):

        coincidencia = re.fullmatch(
            r"\s*([A-Za-z_]\w*)\s*\((.*)\)\s*",
            expresion,
            re.DOTALL
        )

        if not coincidencia:

            return None

        return (
            coincidencia.group(1),
            coincidencia.group(2)
        )


    def _llamar_funcion(
        self,
        nombre,
        argumentos_texto
    ):

        valores = [
            self._evaluar(x)
            for x in self._separar_argumentos(
                argumentos_texto
            )
        ]

        return self._llamar_funcion_valores(
            nombre,
            valores
        )


    def _llamar_funcion_valores(
        self,
        nombre,
        valores
    ):

        if nombre not in self.funciones:

            self.error(
                f"la función '{nombre}' "
                "no existe."
            )

        funcion = self.funciones[
            nombre
        ]

        parametros = funcion.get(
            "parametros",
            []
        )

        if len(valores) != len(
            parametros
        ):

            self.error(
                f"la función '{nombre}' "
                f"espera {len(parametros)} "
                f"argumento(s), pero recibió "
                f"{len(valores)}."
            )

        variables_anteriores = (
            self.variables.copy()
        )

        for parametro, valor in zip(
            parametros,
            valores
        ):

            self.variables[
                parametro
            ] = valor

        estado_anterior = (
            self.dentro_funcion
        )

        self.dentro_funcion = True

        try:

            resultado = (
                self._ejecutar_bloque(
                    funcion.get(
                        "instrucciones",
                        []
                    )
                )
            )

            if isinstance(
                resultado,
                _RetornoESP
            ):

                return resultado.valor

            return None

        finally:

            self.variables = (
                variables_anteriores
            )

            self.dentro_funcion = (
                estado_anterior
            )


    # ========================================================
    # SEPARAR ARGUMENTOS
    # ========================================================

    def _separar_argumentos(
        self,
        texto
    ):

        if not texto.strip():

            return []

        argumentos = []

        actual = ""

        nivel = 0

        dentro_texto = False

        escape = False

        for caracter in texto:

            if escape:

                actual += caracter

                escape = False

                continue

            if caracter == "\\":

                actual += caracter

                escape = True

                continue

            if caracter in (
                '"',
                "'"
            ):

                actual += caracter

                dentro_texto = (
                    not dentro_texto
                )

                continue

            if not dentro_texto:

                if caracter in "([{":

                    nivel += 1

                elif caracter in ")]}":

                    nivel -= 1

                elif (
                    caracter == ","
                    and
                    nivel == 0
                ):

                    argumentos.append(
                        actual.strip()
                    )

                    actual = ""

                    continue

            actual += caracter

        if actual.strip():

            argumentos.append(
                actual.strip()
            )

        return argumentos


    def _separar_argumentos_sencillos(
        self,
        texto
    ):

        partes = self._separar_argumentos(
            texto
        )

        if (
            len(partes) == 1
            and
            "," not in texto
        ):

            return texto.split()

        return partes


    # ========================================================
    # VARIABLES
    # ========================================================

    def _asignar(
        self,
        nombre,
        valor
    ):

        nombre = nombre.strip()

        if self._es_nombre(
            nombre
        ):

            self.variables[
                nombre
            ] = valor

            return

        coincidencia = re.fullmatch(
            r"([A-Za-z_]\w*)\s*\[\s*(.+?)\s*\]",
            nombre,
            re.DOTALL
        )

        if coincidencia:

            base = coincidencia.group(
                1
            )

            clave = self._evaluar(
                coincidencia.group(
                    2
                )
            )

            objeto = self._obtener_variable(
                base
            )

            if isinstance(
                objeto,
                list
            ):

                if (
                    not isinstance(
                        clave,
                        int
                    )
                    or
                    clave < 1
                    or
                    clave > len(objeto)
                ):

                    self.error(
                        f"el índice {clave} "
                        f"no existe en la lista "
                        f"'{base}'."
                    )

                objeto[
                    clave - 1
                ] = valor

                return

            if isinstance(
                objeto,
                dict
            ):

                objeto[
                    clave
                ] = valor

                return

        self.error(
            f"no se puede asignar a "
            f"'{nombre}'."
        )


    def _obtener_variable(
        self,
        nombre
    ):

        if nombre not in self.variables:

            self.error(
                f"variable '{nombre}' "
                "no definida."
            )

        return self.variables[
            nombre
        ]


    # ========================================================
    # UTILIDADES
    # ========================================================

    def _resolver_modulo(
        self,
        modulo
    ):

        modulo = str(
            modulo
        ).strip().strip(
            "\"'"
        )

        ruta = Path(
            modulo
        )

        if ruta.suffix != ".espmod":

            ruta = ruta.with_suffix(
                ".espmod"
            )

        if not ruta.is_absolute():

            ruta = (
                self.directorio_modulos
                /
                ruta
            )

        return ruta


    def _hash_password(
        self,
        contraseña
    ):

        return hashlib.sha256(
            str(
                contraseña
            ).encode(
                "utf-8"
            )
        ).hexdigest()


    def _extraer_nombre_error(
        self,
        mensaje
    ):

        coincidencia = re.search(
            r"name '([^']+)'",
            mensaje
        )

        if coincidencia:

            return coincidencia.group(
                1
            )

        coincidencia = re.search(
            r"'([^']+)'",
            mensaje
        )

        if coincidencia:

            return coincidencia.group(
                1
            )

        return "desconocida"


    def _es_texto(
        self,
        expresion
    ):

        if len(expresion) < 2:

            return False

        return (
            (
                expresion[0] == '"'
                and
                expresion[-1] == '"'
            )
            or
            (
                expresion[0] == "'"
                and
                expresion[-1] == "'"
            )
        )


    def _es_nombre(
        self,
        texto
    ):

        return bool(
            re.fullmatch(
                r"[A-Za-z_]\w*",
                texto
            )
        )


    def _es_verdadero(
        self,
        valor
    ):

        return bool(
            valor
        )


    def _mostrar(
        self,
        valor
    ):

        if valor is True:

            texto = "verdadero"

        elif valor is False:

            texto = "falso"

        elif valor is None:

            texto = "nulo"

        else:

            texto = str(
                valor
            )

        print(
            texto
        )

        self.salida.append(
            texto
        )


    # ========================================================
    # ERROR
    # ========================================================

    def error(
        self,
        mensaje
    ):

        linea = getattr(
            self.traductor,
            "linea_actual",
            0
        )

        raise RuntimeError(
            f"Error en la línea "
            f"{linea}: {mensaje}"
        )
