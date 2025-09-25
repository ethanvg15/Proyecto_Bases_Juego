import socket, json, threading
from typing import Dict, Optional
from modeloJS import JuegoModel


class JuegoController:
    def __init__(self):
        self.model = JuegoModel()
        self.current_user = None
        self.is_authenticated = False
        self.current_map = None
        self.current_map_id = None
        self.partida_actual = None
        self.socket_cliente = None
        self.main_view = None  # referencia a la vista principal

    # --------------------------
    # Sesión de usuario
    # --------------------------
    def autenticar_usuario(self, nombre_usuario: str, contrasena: str) -> Dict:
        """Autenticar usuario y crear asentamiento inicial si no existe"""
        resultado = self.model.autenticar_jugador(nombre_usuario, contrasena)
        print(f"[CONTROLLER] Resultado autenticación: {resultado}")

        if resultado.get("exito"):
            usuario_id = resultado["usuario_id"]

            # Intentar obtener asentamiento
            asentamiento = self.model.obtener_asentamiento(usuario_id)

            if not asentamiento or "error" in asentamiento:
                print(f"[CONTROLLER] No se encontró asentamiento. Creando uno nuevo para usuario {usuario_id}...")
                asentamiento = self.model.crear_asentamiento_inicial(usuario_id)

            # Guardar usuario actual con asentamiento completo
            self.current_user = {
                "usuario_id": usuario_id,
                "nombre_usuario": nombre_usuario,
                "asentamiento": asentamiento
            }
            self.is_authenticated = True

            print(f"[CONTROLLER] Usuario autenticado: {self.current_user}")
            return {"exito": True, "usuario_id": usuario_id, "asentamiento": asentamiento}

        return resultado


    def registrar_usuario(self, nombre_usuario: str, correo: str, contrasena: str) -> Dict:
        """Registrar usuario"""
        print(f"[CONTROLLER] Registrando usuario: {nombre_usuario}")

        if not all([nombre_usuario, correo, contrasena]):
            return {"error": "Todos los campos son obligatorios"}
        if len(contrasena) < 8:
            return {"error": "La contraseña debe tener al menos 8 caracteres"}

        return self.model.registrar_jugador(nombre_usuario, correo, contrasena)

    def set_current_user(self, user_data: dict) -> None:
        """Establece manualmente el usuario actual"""
        if not user_data or "usuario_id" not in user_data:
            print("[CONTROLLER] ⚠️ Intento de set_current_user con datos inválidos")
            return

        self.current_user = {
            "usuario_id": user_data["usuario_id"],
            "nombre_usuario": user_data.get("nombre_usuario", "desconocido"),
            "asentamiento": user_data.get("asentamiento")
        }
        self.is_authenticated = True
        print(f"[CONTROLLER] Usuario establecido manualmente: {self.current_user}")

    def get_current_user(self) -> dict:
        """Obtener usuario actual con verificación"""
        print(f"DEBUG: get_current_user() retornando: {self.current_user}")
        return self.current_user if self.current_user else {}

    def cerrar_sesion(self) -> None:
        """Cerrar sesión"""
        self.current_user = None
        self.is_authenticated = False
        self.current_map = None
        self.current_map_id = None

    # --------------------------
    # Movimiento y zonas
    # --------------------------
    def mover_jugador(self, dx: int, dy: int):
        """
        Mueve al jugador 1 casilla (dx, dy).
        NO recolecta automáticamente nada.
        """
        user = self.get_current_user()
        if not user or "usuario_id" not in user:
            return {"error": "Usuario no autenticado"}

        uid = user["usuario_id"]
        res = self.model.mover_jugador(uid, dx, dy)
        if "error" in res:
            print(f"[CONTROLLER] Error moviendo jugador: {res['error']}")
        else:
            print(f"[CONTROLLER] Jugador movido: {res}")
        return res



    def recolectar_recurso(self, celda_id: int) -> dict:
        user = self.get_current_user()
        if not user or "usuario_id" not in user:
            return {"error": "Usuario no autenticado"}
        return self.model.recolectar_recurso(user["usuario_id"], celda_id)

    def obtener_inventario(self, asentamiento_id: int):
        """Fachada hacia el modelo; requerido por la Vista."""
        return self.model.obtener_inventario(asentamiento_id)
    def obtener_posicion_jugador(self) -> dict:
        """Devuelve la posición actual del jugador"""
        user = self.get_current_user()
        if not user:
            return {"error": "Usuario no autenticado"}
        return self.model.obtener_posicion_jugador(user["usuario_id"])
    
    def reclamar_zona(self, zona_id: int) -> dict:
        """Pedir al modelo que intente reclamar una zona para el usuario actual"""
        if not self.current_user:
            return {"error": "Usuario no autenticado"}
        
        usuario_id = self.current_user["usuario_id"]
        try:
            resultado = self.model.reclamar_zona(usuario_id, zona_id)
            print(f"[CONTROLLER] Reclamar zona resultado: {resultado}")
            return resultado
        except Exception as e:
            print(f"[CONTROLLER] Error reclamando zona: {e}")
            return {"error": str(e)}

    def reclamar_zona_actual(self) -> dict:
        """Reclamar automáticamente la zona donde está el jugador"""
        if not self.current_user:
            return {"error": "Usuario no autenticado"}

        asentamiento = self.current_user.get("asentamiento")
        if not asentamiento or "celda_id" not in asentamiento:
            return {"error": "No se encontró celda actual del jugador"}

        celda_id = asentamiento["celda_id"]

        zona = self.model.obtener_zona_por_celda(celda_id)
        if "error" in zona:
            return zona

        return self.model.reclamar_zona(self.current_user["usuario_id"], zona["zona_id"])

    def obtener_zona_por_celda(self, x: int, y: int) -> Optional[int]:
        """Devuelve el ID de la zona que contiene la celda"""
        return self.model.obtener_zona_por_celda(x, y)


    def reclamar_zona_por_posicion(self, x: int, y: int) -> dict:
        """Reclama la zona que contiene la celda (x,y)"""
        user = self.get_current_user()
        if not user:
            return {"error": "Usuario no autenticado"}
        return self.model.reclamar_zona(user["usuario_id"], x, y)
    
    def reclamar_en_celda(self, x: int, y: int) -> dict:
        """
        Ejecuta la recolección (obstáculo o esencia visible) en (x,y).
        """
        user = self.get_current_user()
        if not user or "usuario_id" not in user:
            return {"error": "Usuario no autenticado"}

        uid = user["usuario_id"]
        res = self.model.reclamar_en_celda(uid, x, y)

        # Si hubo cambios en inventario y la ventana está abierta, refrescar
        if res.get("success"):
            if hasattr(self, "main_view") and "MapView" in getattr(self.main_view, "frames", {}):
                mv = self.main_view.frames["MapView"]
                if hasattr(mv, "actualizar_inventario"):
                    mv.actualizar_inventario()

        return res

    
    def mover_jugador(self, dx: int, dy: int):
        """
        Mueve al jugador 1 casilla (dx, dy) y, si hay esencia mágica oculta,
        intenta recolectarla automáticamente. NO recolecta obstáculos aquí.
        """
        user = self.get_current_user()
        if not user or "usuario_id" not in user:
            return {"error": "Usuario no autenticado"}

        uid = user["usuario_id"]
        res = self.model.mover_jugador(uid, dx, dy)
        if "error" in res:
            print(f"[CONTROLLER] Error moviendo jugador: {res['error']}")
            return res

        # Intentar esencia mágica oculta (no abre ventanas ni rompe flujo)
        try:
            esencia = self.model.intentar_recolectar_esencia(uid, res["coord_x"], res["coord_y"])
            if esencia.get("success"):
                print(f"[CONTROLLER] {esencia['mensaje']}")
                # Si la ventana de inventario está abierta, refrescarla
                if hasattr(self, "main_view") and "MapView" in getattr(self.main_view, "frames", {}):
                    mv = self.main_view.frames["MapView"]
                    if hasattr(mv, "actualizar_inventario"):
                        mv.actualizar_inventario()
        except Exception as e:
            print(f"[CONTROLLER] Error intentando recolectar esencia: {e}")

        return res


    # --------------------------
    # Partidas multijugador
    # --------------------------
    def conectar_servidor(self, ip: str, puerto: int, nombre_jugador: str) -> Dict:
        """Conectar al servidor de juego"""
        try:
            self.socket_cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket_cliente.connect((ip, puerto))

            mensaje = {
                'tipo': 'conexion',
                'usuario_id': self.current_user.get('usuario_id'),
                'nombre_usuario': nombre_jugador
            }
            self.socket_cliente.send(json.dumps(mensaje).encode('utf-8'))

            threading.Thread(target=self.recibir_mensajes_servidor, daemon=True).start()
            return {"exito": True, "mensaje": "Conectado al servidor"}

        except Exception as e:
            return {"error": f"Error conectando al servidor: {str(e)}"}

    def recibir_mensajes_servidor(self):
        """Recibir mensajes del servidor"""
        while self.socket_cliente:
            try:
                data = self.socket_cliente.recv(4096).decode('utf-8')
                if not data:
                    break
                mensaje = json.loads(data)
                self.procesar_mensaje_servidor(mensaje)
            except Exception as e:
                print(f"Error recibiendo mensajes del servidor: {e}")
                break

    def procesar_mensaje_servidor(self, mensaje):
        """Procesar mensaje recibido del servidor"""
        tipo = mensaje.get('tipo')

        if tipo == 'partida_iniciada':
            self.cargar_mapa_partida()
        elif tipo == 'jugador_unido':
            if self.main_view and hasattr(self.main_view, 'actualizar_jugadores'):
                self.main_view.actualizar_jugadores(mensaje)

    def crear_partida(self, nombre_partida: str, max_jugadores: int = 4) -> Dict:
        """Solicita la creación de una partida al servidor"""
        if not self.socket_cliente:
            return {"error": "No conectado al servidor"}

        try:
            mensaje = {
                'tipo': 'crear_partida',
                'nombre_partida': nombre_partida,
                'max_jugadores': max_jugadores
            }
            self.socket_cliente.send(json.dumps(mensaje).encode('utf-8'))
            return {"exito": True, "mensaje": "Solicitud de creación enviada"}
        except Exception as e:
            return {"error": f"Error creando partida: {str(e)}"}

    def listar_partidas(self) -> dict:
        return self.model.listar_partidas()

    def iniciar_partida(self, partida_id: int, usuario_id: int) -> dict:
        return self.model.iniciar_partida(partida_id, usuario_id)

    def registrar_sesion(self, usuario_id: int, partida_id: int, ip: str, puerto: int, estado: str = "conectado") -> dict:
        return self.model.registrar_sesion_jugador(usuario_id, partida_id, ip, puerto, estado)

    def cargar_mapa_partida(self):
        """Carga un mapa compartido desde la BD"""
        # pendiente: lógica multijugador
        pass

    # --------------------------
    # Mapa y estado
    # --------------------------
    def obtener_mapa_visible(self):
        """Devuelve el mapa visible en formato matriz 2D con obstáculos"""
        if self.current_map and self.current_map_id:
            return self.current_map
        
        mapa_resultado = self.model.generar_mapa_global(50, 50)
        if "mapa_id" in mapa_resultado:
            self.current_map_id = mapa_resultado["mapa_id"]
            self.current_map = mapa_resultado["mapa"]  # ✅ ya es matriz
            return self.current_map
        
        return []
    
    def obtener_zonas(self):
        """Wrapper: pide al modelo todas las zonas del mapa actual"""
        if not self.current_map_id:
            return {}
        return self.model.obtener_zonas(self.current_map_id)

    def obtener_info_zona(self, zona_id: int):
        """Pide al modelo información de exploración y recursos de la zona"""
        user = self.get_current_user()
        if not user:
            return {"error": "Usuario no autenticado"}
        return self.model.obtener_info_zona(user["usuario_id"], zona_id)


    def obtener_asentamiento_actual(self):
        """Devuelve el asentamiento actual del jugador"""
        user = self.get_current_user()
        if not user:
            return None
        return self.model.obtener_asentamiento(user["usuario_id"])

    def obtener_estado_actual(self) -> Dict:
        """Obtiene el estado completo del jugador"""
        if not self.is_authenticated:
            return {"error": "Usuario no autenticado"}
        return self.model.obtener_estado_jugador(self.current_user["usuario_id"])
    
    def verificar_celda_actual(self, x: int, y: int) -> dict:
        """
        Devuelve información sobre la celda (x,y) para decidir si habilitar 'Reclamar'.
        NO recolecta nada. Solo informa si hay obstáculo o esencia visible.
        """
        user = self.get_current_user()
        if not user or "usuario_id" not in user:
            return {"error": "Usuario no autenticado"}

        uid = user["usuario_id"]
        return self.model.verificar_celda_actual(uid, x, y)

    def recolectar_en_celda(self, x: int, y: int) -> dict:
        """
        Llama a recolectar_obstaculo y, además, intenta descubrir esencia.
        Retorna un resumen con mensajes para la Vista.
        """
        if not self.current_user:
            return {"error": "Usuario no autenticado"}
        uid = self.current_user["usuario_id"]

        resultado = self.model.recolectar_obstaculo(uid, x, y)
        mensajes = []
        if resultado.get("success"):
            mensajes.append(f"+{resultado.get('cantidad', 0)} {resultado.get('recurso', '')}")
        else:
            print(f"[CONTROLLER] No se recolectó recurso: {resultado.get('error', 'Sin detalle')}")

        # Intentar esencia
        res_ess = self.model.intentar_descubrir_esencia(uid, x, y)
        if res_ess.get("success"):
            mensajes.append(res_ess["mensaje"])
        elif "mensaje" in res_ess:
            # silencio si no hay esencia o no la detecta
            pass

        return {"ok": True, "mensajes": mensajes}
    
    def recolectar_obstaculo(self, x: int, y: int) -> dict:
        """
        Inicia la recolección en la celda (x, y) → espera 30s antes de entregar.
        """
        user = self.get_current_user()
        if not user or "usuario_id" not in user:
            return {"error": "Usuario no autenticado"}

        uid = user["usuario_id"]
        # 🔹 En vez de entregar, iniciamos la cosecha
        resultado = self.model.iniciar_cosecha(uid, x, y)

        if "error" in resultado:
            print(f"[CONTROLLER] Error iniciando recolección: {resultado['error']}")
        else:
            print(f"[CONTROLLER] Recolección iniciada en ({x},{y}), termina en 30s")

        return resultado


   