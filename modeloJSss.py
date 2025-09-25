import psycopg2
import psycopg2.extras
import json,time
import random
import math
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

class JuegoModel:

    def poblar_celdas_gloables(self, ancho, alto):
        """
        Llena la tabla celdas_globales  con todas las celdas posibles de un mapa de tamaño ancho x alto.
        Borra las celdas existentes antes de poblar.
        """
        if not self.connect():
            return {"error": "Error de conexión a la base de datos"}
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("DELETE FROM celdas_globales ;")
                for y in range(alto):
                    for x in range(ancho):
                        cursor.execute(
                            "INSERT INTO celdas_globales  (coord_x, coord_y, usuario_propietario) VALUES (%s, %s, NULL);",
                            (x, y)
                        )
                self.connection.commit()
            print(f"Tabla celdas_globales  poblada con {ancho*alto} celdas.")
            return {"success": True, "mensaje": f"Tabla celdas_globales  poblada con {ancho*alto} celdas."}
        except Exception as e:
            self.connection.rollback()
            return {"error": str(e)}
        finally:
            self.close()

    def poblar_obstaculos_mapa(self, mapa_id, ancho, alto):
        """Poblar el 70% del mapa con obstáculos aleatorios según las probabilidades definidas"""
        if not self.connect():
            return {"error": "Error de conexión a la base de datos"}
        
        try:
            with self.connection.cursor() as cursor:
                # Obtener tipos de obstáculos con sus probabilidades
                cursor.execute("""
                    SELECT nombre, emoji, recurso_asociado, probabilidad_aparicion 
                    FROM tipos_obstaculos
                """)
                obstaculos_info = cursor.fetchall()
                
                # Preparar lista de obstáculos con sus probabilidades
                obstaculos = []
                probabilidades = []
                for nombre, emoji, recurso, prob in obstaculos_info:
                    obstaculos.append((nombre, emoji, recurso))
                    probabilidades.append(float(prob))
                
                # Calcular número de celdas a poblar (70%)
                total_celdas = ancho * alto
                celdas_con_obstaculos = int(total_celdas * 0.7)
                
                # Obtener todas las celdas del mapa
                cursor.execute("""
                    SELECT celda_id, coord_x, coord_y 
                    FROM celdas_globales  
                    WHERE mapa_id = %s
                """, (mapa_id,))
                todas_celdas = cursor.fetchall()
                
                # Seleccionar aleatoriamente el 70% de las celdas
                celdas_seleccionadas = random.sample(todas_celdas, celdas_con_obstaculos)
                
                for celda in celdas_seleccionadas:
                    celda_id, x, y = celda
                    # Seleccionar obstáculo aleatorio según probabilidades
                    obstaculo_idx = random.choices(
                        range(len(obstaculos)), 
                        weights=probabilidades, 
                        k=1
                    )[0]
                    
                    nombre_obstaculo, emoji, recurso = obstaculos[obstaculo_idx]
                    
                    # Actualizar celda con obstáculo
                    cursor.execute(
                        """UPDATE celdas_globales  
                        SET obstaculo = %s, recurso_disponible = %s 
                        WHERE celda_id = %s""",
                        (nombre_obstaculo, recurso, celda_id)
                    )
                
                self.connection.commit()
                return {"success": True, "mensaje": f"Obstáculos poblados en {celdas_con_obstaculos} celdas"}
                
        except Exception as e:
            self.connection.rollback()
            return {"error": str(e)}
        finally:
            self.close()

    def obtener_mapa_con_obstaculos(self, mapa_id):
        """Obtiene el mapa con información de obstáculos para visualización"""
        if not self.connect():
            return []
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT coord_x, coord_y, obstaculo, recurso_disponible 
                    FROM celdas_globales  
                    WHERE mapa_id = %s 
                    ORDER BY coord_y, coord_x
                """, (mapa_id,))
                
                celdas = cursor.fetchall()
                
                # Encontrar dimensiones del mapa
                max_x = max(c[0] for c in celdas) if celdas else 0
                max_y = max(c[1] for c in celdas) if celdas else 0
                
                # Crear matriz vacía
                mapa = []
                for y in range(max_y + 1):
                    fila = []
                    for x in range(max_x + 1):
                        fila.append({"tipo": "vacio"})
                    mapa.append(fila)
                
                # Llenar la matriz con datos reales
                for x, y, obstaculo, recurso in celdas:
                    if y < len(mapa) and x < len(mapa[y]):
                        if obstaculo:
                            mapa[y][x] = {
                                "tipo": "obstaculo",
                                "obstaculo": obstaculo,
                                "recurso": recurso
                            }
                        else:
                            mapa[y][x] = {"tipo": "vacio"}
                
                return mapa
                
        except Exception as e:
            print(f"Error obteniendo mapa con obstáculos: {e}")
            return []
        finally:
            self.close()

    def obtener_estado_jugador(self, usuario_id: int) -> dict:
        """Versión optimizada para carga rápida """
        if not self.connect():
            return {"error": "Error de conexión a la base de datos"}
        
        try:
            with self.connection.cursor() as cursor:
                # Solo información esencial
                cursor.execute("""
                    SELECT u.nombre_usuario, c.nombre as civilizacion,
                        a.nivel_ayuntamiento, a.defensa_base
                    FROM registrar_usuarios u
                    LEFT JOIN civilizaciones c ON u.civilizacion_id = c.civilizacion_id
                    LEFT JOIN asentamientos a ON u.usuario_id = a.usuario_id
                    WHERE u.usuario_id = %s
                """, (usuario_id,))
                
                resultado = cursor.fetchone()
                if not resultado:
                    return {"error": "Usuario no encontrado"}
                
                return {
                    "usuario_id": usuario_id,
                    "nombre": resultado[0],
                    "civilizacion": resultado[1],
                    "nivel_ayuntamiento": resultado[2],
                    "defensa_base": resultado[3],
                    "estado": "basico"
                }
                
        except Exception as e:
            return {"error": str(e)}
        finally:
            self.close()
            
    
    def generar_mapa_global(self, ancho: int, alto: int):
        """Genera un nuevo mapa global en la base de datos y devuelve la matriz 2D"""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # Crear nuevo mapa
                cur.execute(
                    "INSERT INTO mapas_globales (coord_x, coord_y, semilla, fecha_creacion) VALUES (%s, %s, FLOOR(RANDOM()*1000000), NOW()) RETURNING mapa_id",
                    (ancho, alto)
                )
                mapa_id = cur.fetchone()[0]

                import random, math
                celdas = []
                total_celdas = ancho * alto
                obstaculos_target = int(total_celdas * 0.7)

                # Mezclamos todas las coords
                coords = [(x, y) for y in range(alto) for x in range(ancho)]
                random.shuffle(coords)
                obst_coords = set(coords[:obstaculos_target])
                vacias = coords[obstaculos_target:]

                for y in range(alto):
                    for x in range(ancho):
                        if (x, y) in obst_coords:
                            obstaculo = random.choice(["escombros", "arboles", "minas", "ruinas"])
                            # Obtener recurso y desviación desde tabla config
                            cur.execute("""
                                SELECT recurso, base_cantidad, desviacion_pct
                                FROM obstaculos_config
                                WHERE tipo = %s
                            """, (obstaculo,))
                            conf = cur.fetchone()
                            if conf:
                                recurso, base, desv = conf
                                sigma = base * (desv / 100.0)
                                cantidad = max(1, int(round(random.gauss(base, sigma))))
                            else:
                                recurso, cantidad = obstaculo, random.randint(50, 200)

                            tipo = "obstaculo"
                        else:
                            obstaculo = None
                            recurso = None
                            cantidad = 0
                            tipo = "vacio"

                        cur.execute("""
                            INSERT INTO celdas_globales (mapa_id, coord_x, coord_y, tipo_terreno, obstaculo,
                                                        recurso_disponible, cantidad_recurso, duracion_recurso,
                                                        visible_para, reclamada, usuario_propietario)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, '[]', FALSE, NULL)
                            RETURNING celda_id
                        """, (mapa_id, x, y, tipo, obstaculo, recurso, cantidad, random.randint(5, 20)))

                        celda_id = cur.fetchone()[0]
                        celdas.append({
                            "celda_id": celda_id,
                            "coord_x": x,
                            "coord_y": y,
                            "tipo": tipo,
                            "obstaculo": obstaculo,
                            "recurso": recurso,
                            "cantidad": cantidad,
                            "duracion": random.randint(5, 20),
                            "visible_para": [],
                            "reclamada": False,
                            "propietario_id": None
                        })

                # 🔹 Crear zonas de 5x5
                for y in range(0, alto, 5):
                    for x in range(0, ancho, 5):
                        cur.execute("""
                            INSERT INTO zonas (mapa_id, estado)
                            VALUES (%s, 'libre') RETURNING zona_id
                        """, (mapa_id,))
                        zona_id = cur.fetchone()[0]

                        for yy in range(y, min(y+5, alto)):
                            for xx in range(x, min(x+5, ancho)):
                                cur.execute("""
                                    INSERT INTO zona_celdas (zona_id, celda_id)
                                    VALUES (%s,
                                        (SELECT celda_id FROM celdas_globales 
                                        WHERE mapa_id=%s AND coord_x=%s AND coord_y=%s)
                                    )
                                """, (zona_id, mapa_id, xx, yy))

                # 🔹 Esencia mágica
                total_esencia = math.ceil(0.15 * total_celdas)
                botellas_necesarias = max(8, math.ceil(total_esencia / 50))

                cur.execute("""
                    SELECT celda_id FROM celdas_globales
                    WHERE mapa_id=%s
                    AND obstaculo IS NULL
                    AND (recurso_disponible IS NULL OR recurso_disponible='')
                    AND cantidad_recurso=0
                    ORDER BY RANDOM()
                    LIMIT %s
                """, (mapa_id, botellas_necesarias))
                libres = [r[0] for r in cur.fetchall()]

                for celda_id in libres:
                    cur.execute("""
                        INSERT INTO esencia_botellas(mapa_id, celda_id, cantidad, consumida)
                        VALUES (%s, %s, 50, FALSE)
                    """, (mapa_id, celda_id))

                conn.commit()

            # 🔹 Reorganizar en matriz
            matriz = [[None for _ in range(ancho)] for _ in range(alto)]
            for c in celdas:
                matriz[c["coord_y"]][c["coord_x"]] = c

            print(f"[MODEL] Generado mapa {mapa_id} con {ancho*alto} celdas, zonas y esencia mágica")
            return {"mapa_id": mapa_id, "mapa": matriz}

        except Exception as e:
            print(f"[ERROR] generar_mapa_global: {e}")
            return {"error": str(e)}


    def crear_asentamiento_inicial(self, usuario_id: int, ancho: int = 50, alto: int = 50) -> dict:
        """
        Crear asentamiento inicial para un jugador.
        Si no hay celdas disponibles, genera automáticamente un mapa nuevo.
        """
        conn = self.connect()
        if not conn:
            return {"success": False, "error": "Error de conexión a la base de datos"}

        try:
            with conn.cursor() as cur:
                # 1. Buscar una celda libre
                cur.execute("""
                    SELECT celda_id, coord_x, coord_y 
                    FROM celdas_globales
                    WHERE usuario_propietario IS NULL
                    ORDER BY RANDOM()
                    LIMIT 1
                """)
                celda = cur.fetchone()

                # 2. Si no hay celdas → generar mapa nuevo
                if not celda:
                    print("[MODEL] No hay celdas disponibles, generando mapa nuevo...")
                    nuevo_mapa = self.generar_mapa_global(ancho, alto)
                    if "error" in nuevo_mapa:
                        return {
                            "success": False,
                            "error": nuevo_mapa["error"],
                            "mensaje": "Error al generar mapa global"
                        }

                    # Reintentar obtener celda
                    cur.execute("""
                        SELECT celda_id, coord_x, coord_y 
                        FROM celdas_globales
                        WHERE usuario_propietario IS NULL
                        ORDER BY RANDOM()
                        LIMIT 1
                    """)
                    celda = cur.fetchone()
                    if not celda:
                        return {
                            "success": False,
                            "error": "No hay celdas disponibles",
                            "mensaje": "Incluso después de generar un mapa nuevo"
                        }

                celda_id, coord_x, coord_y = celda

                # 3. Elegir civilización aleatoria
                cur.execute("SELECT civilizacion_id FROM civilizaciones ORDER BY RANDOM() LIMIT 1")
                civ = cur.fetchone()
                if not civ:
                    return {"success": False, "error": "No hay civilizaciones definidas"}
                civilizacion_id = civ[0]

                # 4. Crear asentamiento
                cur.execute("""
                    INSERT INTO asentamientos (usuario_id, celda_id, civilizacion_id, nombre, nivel_ayuntamiento, defensa_base)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING asentamiento_id
                """, (usuario_id, celda_id, civilizacion_id, 'Asentamiento Principal', 1, 100))
                asentamiento_id = cur.fetchone()[0]

                # 5. Reclamar la celda para el jugador
                cur.execute("""
                    UPDATE celdas_globales
                    SET usuario_propietario = %s, reclamada = TRUE
                    WHERE celda_id = %s
                """, (usuario_id, celda_id))

                # 6. Inventario inicial
                cur.execute("""
                    INSERT INTO inventario (asentamiento_id, recurso, cantidad) VALUES
                        (%s, 'madera', 500),
                        (%s, 'piedra', 250),
                        (%s, 'metal', 100),
                        (%s, 'esencia_magica', 0),
                        (%s, 'oro', 50)
                """, (asentamiento_id, asentamiento_id, asentamiento_id, asentamiento_id, asentamiento_id))

                conn.commit()

                return {
                    "success": True,
                    "mensaje": "Asentamiento creado exitosamente",
                    "asentamiento_id": asentamiento_id,
                    "celda_id": celda_id,
                    "coord_x": coord_x,
                    "coord_y": coord_y,
                    "civilizacion_id": civilizacion_id
                }

        except Exception as e:
            if conn:
                conn.rollback()
            return {"success": False, "error": str(e)}

        finally:
            if conn:
                conn.close()

    
    
    def __init__(self):
        self.connection = None
        self.db_config = {
            "dbname": "postgres",
            "user": "postgres",
            "password": "Wailer0515-", 
            "host": "localhost",
            "port": "5432"
        }

    def connect(self):
        if not self.connection or self.connection.closed:
            self.connection = psycopg2.connect(**self.db_config)
        return self.connection
    def conectar(self):
        """Crea y devuelve una nueva conexión a la base de datos"""
        return psycopg2.connect(**self.db_config)

    def close(self):
        if self.connection and not self.connection.closed:
            self.connection.close()
    
    def execute_function(self, function_name: str, params: list) -> Any:
        """Ejecuta una función de PostgreSQL y retorna resultados"""
        try:
            with self.connection.cursor() as cursor:
                cursor.callproc(function_name, params)
                result = cursor.fetchall()
                self.connection.commit()
                return result
        except Exception as e:
            self.connection.rollback()
            return {"error": str(e)}
    
    def execute_query(self, query: str, params: tuple = None) -> Any:
        """Ejecuta una consulta SQL directa con manejo robusto de conexiones"""
        try:
            # Verificar si la conexión está cerrada y reconectar si es necesario
            if self.connection is None or self.connection.closed:
                if not self.connect():
                    return {"error": "Error reconectando a la base de datos"}
            
            with self.connection.cursor() as cursor:
                cursor.execute(query, params or ())
                if query.strip().upper().startswith('SELECT'):
                    result = cursor.fetchall()
                else:
                    result = None
                self.connection.commit()
                return result
                
        except psycopg2.InterfaceError as e:
            # Reconectar automáticamente si la conexión se cerró
            print(f"⚠️  Conexión cerrada, reconectando... Error: {e}")
            if self.connect():  # Intentar reconectar
                return self.execute_query(query, params)  # Reintentar la consulta
            else:
                return {"error": f"Error de conexión: {str(e)}"}
                
        except Exception as e:
            # Solo hacer rollback si la conexión todavía está abierta
            if self.connection and not self.connection.closed:
                self.connection.rollback()
            return {"error": str(e)}
    

        
    # -------------------------------
    # 🔹 AUTENTICACIÓN Y REGISTRO
    # -------------------------------
    def autenticar_jugador(self, nombre_usuario: str, contrasena: str) -> Dict:
        try:
            conn = self.conectar()
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT usuario_id, nombre_usuario 
                    FROM registrar_usuarios
                    WHERE nombre_usuario = %s AND contrasena = %s
                """, (nombre_usuario, contrasena))
                user = cur.fetchone()
                if not user:
                    return {"error": "Credenciales inválidas"}
                
                # Buscar si tiene asentamiento
                cur.execute("""
                    SELECT * FROM asentamientos WHERE usuario_id = %s
                """, (user["usuario_id"],))
                asentamiento = cur.fetchone()
                
                return {"exito": True, "usuario_id": user["usuario_id"], "asentamiento": asentamiento or {"error": "No se encontró asentamiento"}}
        except Exception as e:
            return {"error": str(e)}
        finally:
            if 'conn' in locals():
                conn.close()

    def registrar_jugador(self, nombre_usuario: str, correo: str, contrasena: str) -> Dict:
        try:
            conn = self.conectar()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 1 FROM registrar_usuarios
                    WHERE nombre_usuario = %s OR correo = %s
                """, (nombre_usuario, correo))
                if cur.fetchone():
                    return {"error": "Usuario o correo ya existe"}

                cur.execute("""
                    INSERT INTO registrar_usuarios (nombre_usuario, correo, contrasena)
                    VALUES (%s, %s, %s) RETURNING usuario_id
                """, (nombre_usuario, correo, contrasena))
                usuario_id = cur.fetchone()[0]
                conn.commit()
                return {"success": True, "usuario_id": usuario_id}
        except Exception as e:
            if 'conn' in locals():
                conn.rollback()
            return {"error": str(e)}
        finally:
            if 'conn' in locals():
                conn.close()

    def __init__(self):
        # Configuración de conexión centralizada
        self.db_config = {
            "dbname": "postgres",
            "user": "postgres",
            "password": "Wailer0515-",
            "host": "localhost",
            "port": "5432"
        }
        self.connection = None

    def connect(self):
        if not self.connection or self.connection.closed:
            import psycopg2
            self.connection = psycopg2.connect(**self.db_config)
        return self.connection

    # -------------------------------
    # 🔹 AUTENTICACIÓN Y REGISTRO
    # -------------------------------
    def autenticar_jugador(self, nombre_usuario: str, contrasena: str) -> Dict:
        try:
            conn = self.conectar()
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT usuario_id, nombre_usuario 
                    FROM registrar_usuarios
                    WHERE nombre_usuario = %s AND contrasena = %s
                """, (nombre_usuario, contrasena))
                user = cur.fetchone()
                if not user:
                    return {"error": "Credenciales inválidas"}
                
                # Buscar si tiene asentamiento
                cur.execute("""
                    SELECT * FROM asentamientos WHERE usuario_id = %s
                """, (user["usuario_id"],))
                asentamiento = cur.fetchone()
                
                return {"exito": True, "usuario_id": user["usuario_id"], "asentamiento": asentamiento or {"error": "No se encontró asentamiento"}}
        except Exception as e:
            return {"error": str(e)}
        finally:
            if 'conn' in locals():
                conn.close()

    def registrar_jugador(self, nombre_usuario: str, correo: str, contrasena: str) -> Dict:
        try:
            conn = self.conectar()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 1 FROM registrar_usuarios
                    WHERE nombre_usuario = %s OR correo = %s
                """, (nombre_usuario, correo))
                if cur.fetchone():
                    return {"error": "Usuario o correo ya existe"}

                cur.execute("""
                    INSERT INTO registrar_usuarios (nombre_usuario, correo, contrasena)
                    VALUES (%s, %s, %s) RETURNING usuario_id
                """, (nombre_usuario, correo, contrasena))
                usuario_id = cur.fetchone()[0]
                conn.commit()
                return {"success": True, "usuario_id": usuario_id}
        except Exception as e:
            if 'conn' in locals():
                conn.rollback()
            return {"error": str(e)}
        finally:
            if 'conn' in locals():
                conn.close()

    # -------------------------------
    # 🔹 ASENTAMIENTO E INVENTARIO
    # -------------------------------
    def obtener_asentamiento(self, usuario_id: int) -> dict:
        """Obtiene el asentamiento actual de un usuario con coordenadas y civilización."""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT a.asentamiento_id,
                        a.usuario_id,
                        a.celda_id,
                        a.civilizacion_id,
                        a.nombre,
                        a.nivel_ayuntamiento,
                        a.defensa_base,
                        c.coord_x,
                        c.coord_y
                    FROM asentamientos a
                    JOIN celdas_globales c ON a.celda_id = c.celda_id
                    WHERE a.usuario_id = %s
                    LIMIT 1
                """, (usuario_id,))
                row = cur.fetchone()

                if not row:
                    return {"error": "No se encontró asentamiento"}

                return {
                    "success": True,
                    "asentamiento_id": row[0],
                    "usuario_id": row[1],
                    "celda_id": row[2],
                    "civilizacion_id": row[3],
                    "nombre": row[4],
                    "nivel_ayuntamiento": row[5],
                    "defensa_base": row[6],
                    "coord_x": row[7],
                    "coord_y": row[8]
                }

        except Exception as e:
            return {"error": str(e), "mensaje": f"Error obteniendo asentamiento: {str(e)}"}

    

    def _crear_asentamiento_y_inventario(self, cursor, usuario_id: int, celda_id: int, mapa_id: int, civilizacion_id: int, start_time: float) -> Dict:
        """Auxiliar: crear asentamiento, marcar celda, inventario, civilización y mapa"""
        # 1. Crear asentamiento
        cursor.execute(
            """INSERT INTO asentamientos (usuario_id, celda_id, civilizacion_id, nombre, nivel_ayuntamiento, defensa_base)
            VALUES (%s, %s, %s, %s, %s, %s) RETURNING asentamiento_id""",
            (usuario_id, celda_id, civilizacion_id, 'Asentamiento Principal', 1, 100)
        )
        asentamiento_id = cursor.fetchone()[0]

        # 2. Marcar celda como reclamada
        cursor.execute(
            "UPDATE celdas_globales  SET usuario_propietario = %s, reclamada = TRUE, civilizacion_descubridor = %s WHERE celda_id = %s",
            (usuario_id, civilizacion_id, celda_id)
        )

        # 3. Insertar inventario inicial
        cursor.execute(
            """INSERT INTO inventario (asentamiento_id, usuario_id, recurso, cantidad) VALUES
            (%s,%s,'madera',500),
            (%s,%s,'piedra',250),
            (%s,%s,'metal',100),
            (%s,%s,'esencia_magica',0),
            (%s,%s,'oro',0)""",
            (asentamiento_id, usuario_id,
            asentamiento_id, usuario_id,
            asentamiento_id, usuario_id,
            asentamiento_id, usuario_id,
            asentamiento_id, usuario_id)
        )

        # 4. Registrar la civilización asignada al usuario
        cursor.execute(
            """INSERT INTO usuario_civilizaciones (usuario_id, civilizacion_id)
            VALUES (%s, %s) 
            ON CONFLICT (usuario_id, civilizacion_id) DO NOTHING""",
            (usuario_id, civilizacion_id)
        )

        # 5. Registrar relación usuario-mapa
        cursor.execute(
            """INSERT INTO usuario_mapas (usuario_id, mapa_id, asentamiento_id)
            VALUES (%s, %s, %s)
            ON CONFLICT (usuario_id, mapa_id) DO UPDATE SET asentamiento_id = EXCLUDED.asentamiento_id""",
            (usuario_id, mapa_id, asentamiento_id)
        )

        # 6. Obtener info de la civilización
        cursor.execute("SELECT nombre, ventaja FROM civilizaciones WHERE civilizacion_id = %s", (civilizacion_id,))
        civilizacion_info = cursor.fetchone()
        self.connection.commit()

        elapsed = time.time() - start_time
        if elapsed > 3:
            print(f"⚠️ Creación de asentamiento tardó {elapsed:.2f}s")

        return {
            "success": True,
            "asentamiento_id": asentamiento_id,
            "celda_id": celda_id,
            "civilizacion": {
                "id": civilizacion_id,
                "nombre": civilizacion_info[0],
                "ventaja": civilizacion_info[1]
            },
            "recursos_iniciales": {
                "madera": 500, "piedra": 250, "metal": 100, "esencia_magica": 0, "oro": 0
            }
        }

    def obtener_inventario(self, asentamiento_id: int):
        """
        Devuelve el inventario del asentamiento como lista de dicts [{recurso, cantidad}, ...]
        """
        conn = None
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT recurso, cantidad
                    FROM inventario
                    WHERE asentamiento_id = %s
                    ORDER BY recurso
                """, (asentamiento_id,))
                rows = cur.fetchall()

            return [{"recurso": r, "cantidad": c} for (r, c) in rows]

        except Exception as e:
            return {"error": str(e)}

    def verificar_asentamiento_existente(self, usuario_id: int) -> bool:
        """Verificar si el usuario ya tiene asentamiento"""
        if not self.connect():
            return False
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM asentamientos WHERE usuario_id = %s", (usuario_id,))
                return cursor.fetchone()[0] > 0
        except Exception as e:
            print(f"Error verificando asentamiento: {e}")
            return False
        finally:
            self.close()

    def registrar_sesion_jugador(self, usuario_id: int, partida_id: int, ip: str, puerto: int, estado: str = "conectado") -> dict:
        """Registrar o actualizar sesión de un jugador"""
        if not self.connect():
            return {"error": "No se pudo conectar a la BD"}
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO sesiones_jugadores (usuario_id, partida_id, direccion_ip, puerto, estado)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (usuario_id, partida_id) 
                    DO UPDATE SET estado = EXCLUDED.estado, fecha_conexion = NOW()""",
                    (usuario_id, partida_id, ip, puerto, estado)
                )
                self.connection.commit()
                return {"success": True}
        except Exception as e:
            if self.connection and not self.connection.closed:
                self.connection.rollback()
            return {"error": str(e)}
        finally:
            self.close()
    

    def crear_partida(self, usuario_id: int, nombre: str, max_jugadores: int, host: str, port: int) -> dict:
        """Crea una partida nueva y devuelve su información"""
        if not self.connect():
            return {"error": "Error de conexión a la BD"}
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO partidas (nombre_partida, anfitrion_id, max_jugadores, ip_servidor, puerto_servidor)
                    VALUES (%s, %s, %s, %s, %s) RETURNING partida_id""",
                    (nombre, usuario_id, max_jugadores, host, port)
                )
                partida_id = cursor.fetchone()[0]

                # Unir anfitrión automáticamente
                cursor.execute("SELECT civilizacion_id FROM civilizaciones ORDER BY RANDOM() LIMIT 1")
                civilizacion_id = cursor.fetchone()[0]

                cursor.execute(
                    """INSERT INTO jugadores_partida (partida_id, usuario_id, civilizacion_id)
                    VALUES (%s, %s, %s)""",
                    (partida_id, usuario_id, civilizacion_id)
                )
                self.connection.commit()

                return {
                    "success": True,
                    "partida_id": partida_id,
                    "nombre": nombre,
                    "anfitrion_id": usuario_id,
                    "max_jugadores": max_jugadores
                }
        except Exception as e:
            if self.connection and not self.connection.closed:
                self.connection.rollback()
            return {"error": str(e)}
        finally:
            self.close()


    


    def listar_partidas(self) -> dict:
        """Lista las partidas disponibles en estado 'espera'"""
        if not self.connect():
            return {"error": "Error de conexión a la BD"}
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT p.partida_id, p.nombre_partida, p.estado, p.max_jugadores,
                        COUNT(jp.jugando_id) as jugadores_actuales,
                        u.nombre_usuario as anfitrion
                    FROM partidas p
                    LEFT JOIN jugadores_partida jp ON p.partida_id = jp.partida_id
                    JOIN registrar_usuarios u ON p.anfitrion_id = u.usuario_id
                    WHERE p.estado = 'espera'
                    GROUP BY p.partida_id, u.nombre_usuario
                    ORDER BY p.partida_id
                """)
                partidas = cursor.fetchall()
                return {
                    "success": True,
                    "partidas": [
                        {
                            "partida_id": p[0],
                            "nombre": p[1],
                            "estado": p[2],
                            "max_jugadores": p[3],
                            "jugadores_actuales": p[4],
                            "anfitrion": p[5]
                        }
                        for p in partidas
                    ]
                }
        except Exception as e:
            return {"error": str(e)}
        finally:
            self.close()


    def iniciar_partida(self, partida_id: int, usuario_id: int) -> dict:
        """Inicia una partida si el usuario es el anfitrión"""
        if not self.connect():
            return {"error": "Error de conexión a la BD"}
        try:
            with self.connection.cursor() as cursor:
                # Verificar anfitrión
                cursor.execute("SELECT anfitrion_id FROM partidas WHERE partida_id = %s", (partida_id,))
                row = cursor.fetchone()
                if not row:
                    return {"error": "Partida no encontrada"}
                if row[0] != usuario_id:
                    return {"error": "Solo el anfitrión puede iniciar la partida"}

                # Cambiar estado
                cursor.execute(
                    "UPDATE partidas SET estado = 'en_progreso', fecha_inicio = NOW() WHERE partida_id = %s",
                    (partida_id,)
                )

                # Obtener jugadores
                cursor.execute("""
                    SELECT jp.usuario_id, jp.civilizacion_id, c.nombre as civilizacion
                    FROM jugadores_partida jp
                    JOIN civilizaciones c ON jp.civilizacion_id = c.civilizacion_id
                    WHERE jp.partida_id = %s
                """, (partida_id,))
                jugadores = cursor.fetchall()
                self.connection.commit()

                return {
                    "success": True,
                    "partida_id": partida_id,
                    "jugadores": [
                        {"usuario_id": j[0], "civilizacion_id": j[1], "civilizacion": j[2]}
                        for j in jugadores
                    ]
                }
        except Exception as e:
            if self.connection and not self.connection.closed:
                self.connection.rollback()
            return {"error": str(e)}
        finally:
            self.close()

    
    # --------------------------
    # Movimiento del jugador
    # --------------------------
    
    def mover_jugador(self, usuario_id: int, dx: int, dy: int) -> dict:
        """
        Mueve al jugador en el mapa y registra la exploración de la nueva celda.
        """
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # 1. Obtener posición actual del jugador
                cur.execute("""
                    SELECT cg.coord_x, cg.coord_y, cg.celda_id
                    FROM asentamientos a
                    JOIN celdas_globales cg ON a.celda_id = cg.celda_id
                    WHERE a.usuario_id = %s
                """, (usuario_id,))
                pos = cur.fetchone()
                if not pos:
                    return {"error": "El jugador no tiene asentamiento o posición inicial"}

                x, y, celda_id_actual = pos
                nuevo_x, nuevo_y = x + dx, y + dy

                # 2. Buscar nueva celda
                cur.execute("""
                    SELECT celda_id FROM celdas_globales
                    WHERE coord_x = %s AND coord_y = %s
                """, (nuevo_x, nuevo_y))
                nueva_celda = cur.fetchone()
                if not nueva_celda:
                    return {"error": "Movimiento inválido, fuera del mapa"}

                nueva_celda_id = nueva_celda[0]

                # 3. Actualizar asentamiento a la nueva celda
                cur.execute("""
                    UPDATE asentamientos
                    SET celda_id = %s
                    WHERE usuario_id = %s
                    RETURNING asentamiento_id
                """, (nueva_celda_id, usuario_id))
                res = cur.fetchone()
                if not res:
                    return {"error": "No se pudo actualizar la posición del jugador"}

                asentamiento_id = res[0]

                # 4. Registrar exploración en tabla `exploracion`
                cur.execute("""
                    INSERT INTO exploracion (usuario_id, celda_id, visitada)
                    VALUES (%s, %s, TRUE)
                    ON CONFLICT (usuario_id, celda_id) 
                    DO UPDATE SET visitada = TRUE
                """, (usuario_id, nueva_celda_id))

                conn.commit()

                return {
                    "success": True,
                    "usuario_id": usuario_id,
                    "asentamiento_id": asentamiento_id,
                    "celda_id": nueva_celda_id,
                    "coord_x": nuevo_x,
                    "coord_y": nuevo_y
                }

        except Exception as e:
            conn.rollback()
            print(f"[ERROR] mover_jugador: {str(e)}")
            return {"error": str(e)}


    def obtener_posicion_jugador(self, usuario_id: int) -> Dict:
        """Devuelve la posición actual del jugador"""
        try:
            conn = self.connect()
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT coord_x, coord_y 
                    FROM usuarios_mapa 
                    WHERE usuario_id = %s
                """, (usuario_id,))
                pos = cursor.fetchone()
                if not pos:
                    return {"error": "No se encontró posición del jugador"}
                return {"x": pos[0], "y": pos[1]}
        except Exception as e:
            return {"error": f"Error obteniendo posición: {e}"}
        finally:
            self.close()

    def obtener_mapa_con_zonas(self, mapa_id: int) -> list:
        """Devuelve el mapa con información de zonas reclamadas"""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        c.celda_id, c.coord_x, c.coord_y, c.obstaculo,
                        c.recurso_disponible, c.cantidad_recurso, 
                        z.zona_id, z.estado, z.propietario_id
                    FROM celdas_globales c
                    LEFT JOIN zona_celdas zc ON c.celda_id = zc.celda_id
                    LEFT JOIN zonas z ON zc.zona_id = z.zona_id
                    WHERE c.mapa_id = %s
                """, (mapa_id,))
                filas = cur.fetchall()

                mapa = []
                for fila in filas:
                    celda = {
                        "celda_id": fila[0],
                        "coord_x": fila[1],
                        "coord_y": fila[2],
                        "obstaculo": fila[3],
                        "recurso": fila[4],
                        "cantidad": fila[5],
                        "zona_id": fila[6],
                        "zona_estado": fila[7],
                        "propietario_id": fila[8]
                    }
                    mapa.append(celda)
                return mapa
        except Exception as e:
            return {"error": str(e)}
    def obtener_mapa_con_obstaculos(self, mapa_id: int):
        """Obtiene todas las celdas del mapa con sus obstáculos y devuelve una matriz 2D"""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT celda_id, coord_x, coord_y, tipo_terreno, obstaculo,
                        recurso_disponible, cantidad_recurso, duracion_recurso,
                        visible_para, reclamada, usuario_propietario
                    FROM celdas_globales
                    WHERE mapa_id = %s
                """, (mapa_id,))
                filas = cur.fetchall()

            # Convertir filas a lista de dicts
            celdas = []
            for f in filas:
                celdas.append({
                    "celda_id": f[0],
                    "coord_x": f[1],
                    "coord_y": f[2],
                    "tipo": f[3],
                    "obstaculo": f[4],
                    "recurso": f[5],
                    "cantidad": f[6],
                    "duracion": f[7],
                    "visible_para": f[8],
                    "reclamada": f[9],
                    "propietario_id": f[10]
                })

            # 🔹 Reorganizar en matriz [y][x]
            ancho = max(c["coord_x"] for c in celdas) + 1
            alto = max(c["coord_y"] for c in celdas) + 1
            matriz = [[None for _ in range(ancho)] for _ in range(alto)]
            for c in celdas:
                matriz[c["coord_y"]][c["coord_x"]] = c

            return matriz

        except Exception as e:
            print(f"[MODEL] Error obteniendo mapa: {e}")
            return []

    def obtener_zonas(self, mapa_id: int):
        """Devuelve todas las zonas de un mapa con sus celdas, estado y propietario"""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # 🔹 Obtener todas las zonas
                cur.execute("""
                    SELECT z.zona_id, z.estado, z.propietario_id
                    FROM zonas z
                    WHERE z.mapa_id = %s
                """, (mapa_id,))
                zonas = cur.fetchall()

                resultado = {}
                for zona_id, estado, propietario_id in zonas:
                    # 🔹 Obtener celdas asociadas a la zona
                    cur.execute("""
                        SELECT c.coord_x, c.coord_y
                        FROM zona_celdas zc
                        JOIN celdas_globales c ON zc.celda_id = c.celda_id
                        WHERE zc.zona_id = %s
                    """, (zona_id,))
                    celdas = cur.fetchall()

                    resultado[zona_id] = {
                        "estado": estado,
                        "propietario": propietario_id,
                        "celdas": [(x, y) for x, y in celdas]
                    }

                return resultado

        except Exception as e:
            print(f"[MODEL] Error obtener_zonas: {e}")
        return {}

    
    def obtener_info_zona(self, usuario_id: int, zona_id: int):
        """Devuelve info de exploración y recursos de una zona para un jugador"""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # Total de celdas de la zona
                cur.execute("SELECT COUNT(*) FROM zona_celdas WHERE zona_id = %s", (zona_id,))
                total_celdas = cur.fetchone()[0]

                # Celdas visitadas por el jugador
                cur.execute("""
                    SELECT COUNT(*) 
                    FROM zona_celdas zc
                    JOIN exploracion e ON zc.celda_id = e.celda_id
                    WHERE zc.zona_id = %s AND e.usuario_id = %s AND e.visitada = TRUE
                """, (zona_id, usuario_id))
                visitadas = cur.fetchone()[0]

                # Recursos recolectados por el jugador
                cur.execute("""
                    SELECT COALESCE(SUM(r.cantidad), 0)
                    FROM zona_celdas zc
                    LEFT JOIN recursos_recolectados r ON zc.celda_id = r.celda_id AND r.usuario_id = %s
                    WHERE zc.zona_id = %s
                """, (usuario_id, zona_id))
                recursos_recolectados = cur.fetchone()[0]

                # Recursos totales de la zona
                cur.execute("""
                    SELECT COALESCE(SUM(c.cantidad_recurso), 0)
                    FROM zona_celdas zc
                    JOIN celdas_globales c ON zc.celda_id = c.celda_id
                    WHERE zc.zona_id = %s
                """, (zona_id,))
                recursos_totales = cur.fetchone()[0]

                return {
                    "zona_id": zona_id,
                    "total_celdas": total_celdas,
                    "visitadas": visitadas,
                    "recursos_recolectados": recursos_recolectados,
                    "recursos_totales": recursos_totales
                }
        except Exception as e:
            print(f"[MODEL] Error obtener_info_zona: {e}")
            return {"error": str(e)}

    # --------------------------
    # Reclamación de zonas
    # --------------------------
    def reclamar_zona(self, usuario_id: int, zona_id: int) -> dict:
        """
        Valida si un jugador puede reclamar una zona y, si cumple,
        asigna la zona en forma exclusiva al jugador.
        Reglas:
        1. Todas las celdas de la zona deben haber sido visitadas por el jugador.
        2. Al menos el 50% de los recursos de la zona deben haber sido recolectados.
        3. Una zona libre puede ser reclamada; si ya tiene propietario, no se puede.
        """
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                # 1. Verificar propietario y estado
                cur.execute("""
                    SELECT propietario_id, estado 
                    FROM zonas 
                    WHERE zona_id = %s
                """, (zona_id,))
                zona = cur.fetchone()
                if not zona:
                    return {"error": "Zona no encontrada"}
                propietario, estado = zona
                if propietario:
                    return {"error": "Zona ya reclamada por otro jugador"}

                # 2. Obtener todas las celdas de la zona
                cur.execute("""
                    SELECT celda_id 
                    FROM zona_celdas 
                    WHERE zona_id = %s
                """, (zona_id,))
                celdas = [row[0] for row in cur.fetchall()]
                if not celdas:
                    return {"error": "Zona sin celdas registradas"}

                total_celdas = len(celdas)

                # 3. Validar que todas fueron visitadas
                cur.execute("""
                    SELECT COUNT(*) 
                    FROM exploracion 
                    WHERE usuario_id = %s 
                    AND celda_id = ANY(%s) 
                    AND visitada = TRUE
                """, (usuario_id, celdas))
                visitadas = cur.fetchone()[0]

                if visitadas < total_celdas:
                    return {"error": f"Aún no has explorado todas las celdas ({visitadas}/{total_celdas})"}

                # 4. Validar 50% recursos recolectados
                cur.execute("""
                    SELECT COUNT(DISTINCT celda_id) 
                    FROM recursos_recolectados 
                    WHERE usuario_id = %s 
                    AND celda_id = ANY(%s)
                """, (usuario_id, celdas))
                recolectadas = cur.fetchone()[0]

                if recolectadas < (total_celdas // 2):
                    return {"error": f"No has recolectado el 50% de los recursos ({recolectadas}/{total_celdas})"}

                # 5. Asignar zona
                cur.execute("""
                    UPDATE zonas 
                    SET propietario_id = %s, estado = 'reclamada', fecha_reclamacion = NOW()
                    WHERE zona_id = %s
                """, (usuario_id, zona_id))

                conn.commit()
                return {"success": True, "mensaje": "Zona reclamada exitosamente", "zona_id": zona_id}

        except Exception as e:
            if conn:
                conn.rollback()
            return {"error": str(e)}


    def obtener_zona_por_celda(self, celda_id: int) -> dict:
        """Devuelve la zona a la que pertenece una celda"""
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT z.zona_id, z.estado, z.propietario_id
                    FROM zona_celdas zc
                    JOIN zonas z ON zc.zona_id = z.zona_id
                    WHERE zc.celda_id = %s
                """, (celda_id,))
                zona = cur.fetchone()
                if zona:
                    return {
                        "zona_id": zona[0],
                        "estado": zona[1],
                        "propietario_id": zona[2]
                    }
                else:
                    return {"error": "La celda no pertenece a ninguna zona"}
        except Exception as e:
            return {"error": str(e)}

    def verificar_celda_actual(self, usuario_id: int, x: int, y: int) -> dict:
        """
        Revisa la celda (x,y) y devuelve si hay algo reclamable:
        - obstáculo presente -> reclamable=True (tipo='obstaculo')
        - esencia presente -> aplica prob. de visibilidad y, si 'visible', reclamable=True (tipo='esencia')
        NO modifica inventario ni celda.
        """
        conn = None
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # Celda
                cur.execute("""
                    SELECT c.celda_id, c.obstaculo, c.recurso_disponible, c.cantidad_recurso
                    FROM celdas_globales c
                    WHERE c.coord_x = %s AND c.coord_y = %s
                    LIMIT 1
                """, (x, y))
                row = cur.fetchone()
                if not row:
                    return {"reclamable": False, "motivo": "Celda inválida"}

                celda_id, obstaculo, recurso, cantidad = row

                # Si hay obstáculo, siempre se puede reclamar manualmente
                if obstaculo:
                    return {
                        "reclamable": True,
                        "tipo": "obstaculo",
                        "celda_id": celda_id,
                        "obstaculo": obstaculo,
                        "recurso": None,
                        "cantidad": None,
                        "motivo": "Obstáculo presente"
                    }

                # Si hay esencia, calcular visibilidad (probabilidad)
                if recurso == "esencia" and cantidad and cantidad > 0:
                    # Civ del jugador
                    cur.execute("""
                        SELECT cv.nombre
                        FROM asentamientos a
                        JOIN civilizaciones cv ON cv.civilizacion_id = a.civilizacion_id
                        WHERE a.usuario_id = %s
                    """, (usuario_id,))
                    rcv = cur.fetchone()
                    nombre_civ = rcv[0] if rcv else None

                    # ¿ruinas contiguas?
                    cur.execute("""
                        SELECT 1
                        FROM celdas_globales
                        WHERE coord_x BETWEEN %s-1 AND %s+1
                        AND coord_y BETWEEN %s-1 AND %s+1
                        AND NOT (coord_x = %s AND coord_y = %s)
                        AND obstaculo = 'ruinas'
                        LIMIT 1
                    """, (x, x, y, y, x, y))
                    ruina_cerca = cur.fetchone() is not None

                    import random
                    if nombre_civ == "Arcanos" and ruina_cerca:
                        prob = 0.25
                    else:
                        prob = 0.10

                    visible = random.random() <= prob
                    if visible:
                        return {
                            "reclamable": True,
                            "tipo": "esencia",
                            "celda_id": celda_id,
                            "obstaculo": None,
                            "recurso": "esencia",
                            "cantidad": cantidad,
                            "motivo": "Esencia visible"
                        }
                    else:
                        return {
                            "reclamable": False,
                            "tipo": "esencia",
                            "celda_id": celda_id,
                            "obstaculo": None,
                            "recurso": "esencia",
                            "cantidad": cantidad,
                            "motivo": "No percibiste la esencia mágica"
                        }

                # Nada reclamable
                return {"reclamable": False, "motivo": "No hay recursos en esta celda"}

        except Exception as e:
            return {"reclamable": False, "error": str(e), "motivo": "Error verificando celda"}
    def reclamar_en_celda(self, usuario_id: int, x: int, y: int) -> dict:
        """
        Wrapper atómico: mira qué hay en la celda y ejecuta la recolección correcta.
        """
        conn = None
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # Lock de la celda para decidir consistentemente
                cur.execute("""
                    SELECT celda_id, obstaculo, recurso_disponible, cantidad_recurso
                    FROM celdas_globales
                    WHERE coord_x = %s AND coord_y = %s
                    FOR UPDATE
                """, (x, y))
                row = cur.fetchone()
                if not row:
                    return {"success": False, "mensaje": "Celda no válida"}

                celda_id, obstaculo, recurso, cantidad = row

            # obstáculo tiene prioridad
            if obstaculo:
                return self.recolectar_obstaculo(usuario_id, celda_id)

            # esencia (pero no es automática; la reco es manual, tal como pides)
            if recurso == "esencia" and cantidad and cantidad > 0:
                # Podríamos volver a exigir visibilidad si quieres; por simplicidad, se asume que el jugador la “vio”
                return self.recolectar_esencia(usuario_id, celda_id)

            return {"success": False, "mensaje": "No hay recursos reclamables en la celda"}

        except Exception as e:
            if conn:
                conn.rollback()
            return {"success": False, "error": str(e), "mensaje": "Error al reclamar"}

    # ---------- Helpers internos ----------
    def _sample_cantidad_desde_config(self, cur, tipo_obstaculo: str) -> int:
        """
        Calcula una cantidad entera siguiendo N(media, desv%)
        y la trunca mínimo a 1.
        """
        cur.execute("""
            SELECT base_cantidad, desviacion_pct
            FROM obstaculos_config
            WHERE tipo = %s
        """, (tipo_obstaculo,))
        row = cur.fetchone()
        if not row:
            # Fallback seguro
            base, desv = 100, 25
        else:
            base, desv = row

        sigma = base * (desv / 100.0)
        # muestrear normal, recortar a mínimo 1
        val = int(round(random.gauss(base, sigma)))
        return max(1, val)

    def _es_arcano(self, cur, usuario_id: int) -> bool:
        cur.execute("""
            SELECT c.nombre
            FROM asentamientos a
            JOIN civilizaciones c ON c.civilizacion_id = a.civilizacion_id
            WHERE a.usuario_id = %s
        """, (usuario_id,))
        row = cur.fetchone()
        return bool(row and row[0].strip().lower() == "arcanos")

    def _celda_vecina_tiene_ruinas(self, cur, celda_id: int) -> bool:
        # Ubicamos coord de la celda y revisamos von Neumann + diagonales
        cur.execute("""
            SELECT mapa_id, coord_x, coord_y
            FROM celdas_globales
            WHERE celda_id = %s
        """, (celda_id,))
        row = cur.fetchone()
        if not row:
            return False
        mapa_id, x, y = row
        cur.execute("""
            SELECT 1
            FROM celdas_globales
            WHERE mapa_id = %s
              AND coord_x BETWEEN %s AND %s
              AND coord_y BETWEEN %s AND %s
              AND NOT (coord_x = %s AND coord_y = %s)
              AND obstaculo = 'ruinas'
            LIMIT 1
        """, (mapa_id, x-1, x+1, y-1, y+1, x, y))
        return cur.fetchone() is not None

    # ---------- Esencia mágica ----------
    def asegurar_esencia_mapa(self, mapa_id: int) -> dict:
        """
        Garantiza que el mapa tenga la cantidad mínima de esencia:
        - total_minimo = ceil(0.15 * total_celdas)
        - Botellas de 50 cada una
        - Al menos 8 botellas
        - Las celdas de esencia NO deben tener obstáculo ni recurso ocupado
        """
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # total celdas del mapa
                cur.execute("SELECT COUNT(*) FROM celdas_globales WHERE mapa_id = %s", (mapa_id,))
                total_celdas = cur.fetchone()[0]

                total_minimo = math.ceil(0.15 * total_celdas)  # cantidad mínima de esencia
                botellas_necesarias = max(8, math.ceil(total_minimo / 50))

                # cuántas botellas aún faltan
                cur.execute("""
                    SELECT COUNT(*) FROM esencia_botellas
                    WHERE mapa_id = %s AND consumida = FALSE
                """, (mapa_id,))
                actuales = cur.fetchone()[0]
                faltan = botellas_necesarias - actuales
                if faltan <= 0:
                    return {"success": True, "mensaje": "Esencia suficiente en mapa"}

                # buscar celdas vacías (sin obstáculo ni recurso)
                cur.execute("""
                    SELECT celda_id
                    FROM celdas_globales
                    WHERE mapa_id = %s
                      AND obstaculo IS NULL
                      AND (recurso_disponible IS NULL OR recurso_disponible = '')
                      AND cantidad_recurso = 0
                    ORDER BY RANDOM()
                    LIMIT %s
                """, (mapa_id, faltan))
                celdas = [r[0] for r in cur.fetchall()]
                if not celdas:
                    return {"error": "No hay celdas libres para colocar esencia"}

                for celda_id in celdas:
                    cur.execute("""
                        INSERT INTO esencia_botellas(mapa_id, celda_id, cantidad, consumida)
                        VALUES (%s, %s, 50, FALSE)
                        ON CONFLICT (celda_id) DO NOTHING
                    """, (mapa_id, celda_id))

                conn.commit()
                return {"success": True, "botellas_colocadas": len(celdas)}
        except Exception as e:
            return {"error": str(e)}

    def intentar_descubrir_esencia(self, usuario_id: int, x: int, y: int) -> dict:
        """
        Se intenta revelar/consumir una botella si existe en la celda:
        - No arcanos: 10% de probabilidad
        - Arcanos: 25% si hay ruinas contiguas; 10% en resto del mapa
        """
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # localizar la celda
                cur.execute("""
                    SELECT celda_id, mapa_id
                    FROM celdas_globales
                    WHERE coord_x = %s AND coord_y = %s
                    ORDER BY celda_id ASC
                    LIMIT 1
                """, (x, y))
                row = cur.fetchone()
                if not row:
                    return {"error": "Celda no encontrada"}
                celda_id, mapa_id = row

                # existe botella sin consumir?
                cur.execute("""
                    SELECT botella_id, cantidad
                    FROM esencia_botellas
                    WHERE celda_id = %s AND consumida = FALSE
                    LIMIT 1
                """, (celda_id,))
                bot = cur.fetchone()
                if not bot:
                    return {"ok": True, "mensaje": "No hay esencia aquí"}

                botella_id, cantidad = bot

                # probabilidad según civ
                es_arcano = self._es_arcano(cur, usuario_id)
                prob = 0.10
                if es_arcano and self._celda_vecina_tiene_ruinas(cur, celda_id):
                    prob = 0.25

                if random.random() > prob:
                    return {"ok": True, "mensaje": "No logras detectar esencia en esta celda"}

                # consumir botella
                # buscar asentamiento del jugador
                cur.execute("""
                    SELECT asentamiento_id FROM asentamientos
                    WHERE usuario_id = %s
                """, (usuario_id,))
                as_row = cur.fetchone()
                if not as_row:
                    return {"error": "El jugador no tiene asentamiento"}
                asentamiento_id = as_row[0]

                # sumar inventario
                cur.execute("""
                    INSERT INTO inventario(asentamiento_id, recurso, cantidad)
                    VALUES (%s, 'esencia_magica', %s)
                    ON CONFLICT (asentamiento_id, recurso)
                    DO UPDATE SET cantidad = inventario.cantidad + EXCLUDED.cantidad
                """, (asentamiento_id, cantidad))

                # marcar consumida
                cur.execute("UPDATE esencia_botellas SET consumida = TRUE WHERE botella_id = %s", (botella_id,))
                conn.commit()
                return {"success": True, "mensaje": f"Encontraste {cantidad} de esencia mágica"}
        except Exception as e:
            return {"error": str(e)}

    def recolectar_obstaculo(self, usuario_id: int, celda_id: int) -> dict:
        """
        Transacción: toma un obstáculo de la celda y añade el recurso al inventario + recursos_recolectados.
        """
        conn = None
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                # Lock celda
                cur.execute("""
                    SELECT c.obstaculo
                    FROM celdas_globales c
                    WHERE c.celda_id = %s
                    FOR UPDATE
                """, (celda_id,))
                row = cur.fetchone()
                if not row or not row[0]:
                    return {"success": False, "mensaje": "No hay obstáculo en esta celda"}

                obstaculo = row[0]

                # Config obstáculo
                cur.execute("""
                    SELECT recurso, base_cantidad, desviacion_pct
                    FROM obstaculos_config
                    WHERE tipo = %s
                """, (obstaculo,))
                cfg = cur.fetchone()
                if not cfg:
                    return {"success": False, "mensaje": "Obstáculo sin configuración"}

                recurso, base, desv = cfg

                import random
                variacion = random.uniform(-desv/100.0, desv/100.0)
                cantidad = max(1, int(round(base * (1 + variacion))))

                # Asentamiento del jugador
                cur.execute("SELECT asentamiento_id FROM asentamientos WHERE usuario_id = %s", (usuario_id,))
                ra = cur.fetchone()
                if not ra:
                    return {"success": False, "mensaje": "Jugador sin asentamiento"}
                asentamiento_id = ra[0]

                # 1) recursos_recolectados (auditoría por celda)
                cur.execute("""
                    INSERT INTO recursos_recolectados (usuario_id, celda_id, recurso, cantidad)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (usuario_id, celda_id, recurso)
                    DO UPDATE SET cantidad = recursos_recolectados.cantidad + EXCLUDED.cantidad
                """, (usuario_id, celda_id, recurso, cantidad))

                # 2) inventario (asentamiento): UPDATE-then-INSERT
                cur.execute("""
                    UPDATE inventario
                    SET cantidad = cantidad + %s
                    WHERE asentamiento_id = %s AND recurso = %s
                """, (cantidad, asentamiento_id, recurso))
                if cur.rowcount == 0:
                    cur.execute("""
                        INSERT INTO inventario (asentamiento_id, recurso, cantidad)
                        VALUES (%s, %s, %s)
                    """, (asentamiento_id, recurso, cantidad))

                # 3) limpiar obstáculo de la celda
                cur.execute("""
                    UPDATE celdas_globales
                    SET obstaculo = NULL,
                        recurso_disponible = NULL,
                        cantidad_recurso = 0
                    WHERE celda_id = %s
                """, (celda_id,))

                conn.commit()
                return {"success": True, "mensaje": f"Recolectaste {cantidad} de {recurso}", "recurso": recurso, "cantidad": cantidad}

        except Exception as e:
            if conn:
                conn.rollback()
            return {"success": False, "error": str(e), "mensaje": "Error al recolectar obstáculo"}



    def recolectar_esencia(self, usuario_id: int, celda_id: int) -> dict:
        """
        Transacción: toma la esencia disponible en la celda.
        Se asume que ya fue “visible” en la verificación previa; aquí volvemos a validar que exista.
            """
        conn = None
        try:
            conn = self.connect()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT recurso_disponible, cantidad_recurso
                    FROM celdas_globales
                    WHERE celda_id = %s
                    FOR UPDATE
                """, (celda_id,))
                row = cur.fetchone()
                if not row:
                    return {"success": False, "mensaje": "Celda no válida"}

                recurso, cantidad = row
                if recurso != "esencia" or not cantidad or cantidad <= 0:
                    return {"success": False, "mensaje": "No hay esencia disponible"}

                # Asentamiento del jugador
                cur.execute("SELECT asentamiento_id FROM asentamientos WHERE usuario_id = %s", (usuario_id,))
                ra = cur.fetchone()
                if not ra:
                    return {"success": False, "mensaje": "Jugador sin asentamiento"}
                asentamiento_id = ra[0]

                # 1) recursos_recolectados
                cur.execute("""
                    INSERT INTO recursos_recolectados (usuario_id, celda_id, recurso, cantidad)
                    VALUES (%s, %s, 'esencia', %s)
                    ON CONFLICT (usuario_id, celda_id, recurso)
                    DO UPDATE SET cantidad = recursos_recolectados.cantidad + EXCLUDED.cantidad
                """, (usuario_id, celda_id, cantidad))

                # 2) inventario
                cur.execute("""
                    UPDATE inventario
                    SET cantidad = cantidad + %s
                    WHERE asentamiento_id = %s AND recurso = 'esencia'
                """, (cantidad, asentamiento_id))
                if cur.rowcount == 0:
                    cur.execute("""
                        INSERT INTO inventario (asentamiento_id, recurso, cantidad)
                        VALUES (%s, 'esencia', %s)
                    """, (asentamiento_id, cantidad))

                # 3) limpiar celda
                cur.execute("""
                    UPDATE celdas_globales
                    SET recurso_disponible = NULL,
                        cantidad_recurso = 0
                    WHERE celda_id = %s
                """, (celda_id,))

                conn.commit()
                return {"success": True, "mensaje": f"Recolectaste {cantidad} de esencia", "recurso": "esencia", "cantidad": cantidad}

        except Exception as e:
            if conn:
                conn.rollback()
            return {"success": False, "error": str(e), "mensaje": "Error al recolectar esencia"}
    
    
    

    