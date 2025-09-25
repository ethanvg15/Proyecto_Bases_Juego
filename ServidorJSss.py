import socket
import threading
import json
import time
from typing import Dict
from controladorJS import JuegoController


class ServidorJuegoMejorado:
    def __init__(self, host='0.0.0.0', port=5555, controller: JuegoController | None = None):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clientes_conectados: Dict[socket.socket, dict] = {}
        self.lock = threading.Lock()
        self.corriendo = True

        # ✅ Guardamos el controlador
        self.controller = JuegoController()

    # ------------------------------------------------
    # ARRANQUE DEL SERVIDOR
    # ------------------------------------------------
    def iniciar_servidor(self):
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(10)

            print(f"🎮 Servidor iniciado en {self.host}:{self.port}")
            print("📊 Esperando conexiones de clientes...")
            print("💡 Comandos disponibles: [estado, clientes, salir]")

            threading.Thread(target=self.aceptar_conexiones, daemon=True).start()
            threading.Thread(target=self.interfaz_comandos, daemon=True).start()

            while self.corriendo:
                time.sleep(1)

        except Exception as e:
            print(f"❌ Error crítico iniciando servidor: {e}")
        finally:
            self.cerrar_servidor()

    # ------------------------------------------------
    # COMANDOS ADMIN
    # ------------------------------------------------
    def interfaz_comandos(self):
        while self.corriendo:
            try:
                comando = input("\n⌨️  Comando: ").strip().lower()
                if comando == 'estado':
                    self.mostrar_estado()
                elif comando == 'clientes':
                    self.mostrar_clientes()
                elif comando == 'salir':
                    print("🛑 Cerrando servidor...")
                    self.corriendo = False
                    break
                else:
                    print("❌ Comando no reconocido (usa: estado, clientes, salir)")
            except Exception as e:
                print(f"❌ Error en interfaz de comandos: {e}")

    def mostrar_estado(self):
        with self.lock:
            print(f"📊 ESTADO DEL SERVIDOR")
            print(f"📍 Dirección: {self.host}:{self.port}")
            print(f"👥 Clientes conectados: {len(self.clientes_conectados)}")
            print(f"🔄 Estado: {'✅ Activo' if self.corriendo else '❌ Inactivo'}")

    def mostrar_clientes(self):
        with self.lock:
            if not self.clientes_conectados:
                print("👥 No hay clientes conectados")
                return
            print("👥 CLIENTES CONECTADOS:")
            for i, (sock, info) in enumerate(self.clientes_conectados.items(), 1):
                print(f"  {i}. {info['nombre_usuario']} (ID: {info['usuario_id']})")
                print(f"     📍 {info['address'][0]}:{info['address'][1]}")
                print(f"     🎯 Partida: {info.get('partida_id', 'Ninguna')}")

    # ------------------------------------------------
    # CONEXIONES DE CLIENTES
    # ------------------------------------------------
    def aceptar_conexiones(self):
        while self.corriendo:
            try:
                client_socket, client_address = self.server_socket.accept()
                print(f"✅ Nueva conexión desde {client_address[0]}:{client_address[1]}")
                threading.Thread(
                    target=self.manejar_cliente,
                    args=(client_socket, client_address),
                    daemon=True
                ).start()
            except Exception as e:
                if self.corriendo:
                    print(f"❌ Error aceptando conexión: {e}")

    def manejar_cliente(self, client_socket, client_address):
        buffer = ""
        try:
            while self.corriendo:
                data = client_socket.recv(4096).decode("utf-8")
                mensaje=json.loads(data)
                if not data:
                    break

                buffer += data
                # Procesar todos los mensajes completos (separados por \n)
                while "\n" in buffer:
                    linea, buffer = buffer.split("\n", 1)
                    if not linea.strip():
                        continue
                    try:
                        mensaje = json.loads(linea.strip())
                        self.procesar_mensaje(client_socket, client_address, mensaje)
                    except json.JSONDecodeError:
                        print(f"❌ JSON inválido de {client_address}: {linea}")
        except Exception as e:
            print(f"❌ Error manejando cliente {client_address}: {e}")
        finally:
            self.desconectar_cliente(client_socket, client_address)


    def registrar_cliente(self, client_socket, client_address, mensaje):
        usuario_id = mensaje.get("usuario_id")
        nombre_usuario = mensaje.get("nombre_usuario")
        partida_id = mensaje.get("partida_id", 0)

        with self.lock:
            self.clientes_conectados[client_socket] = {
                "usuario_id": usuario_id,
                "nombre_usuario": nombre_usuario,
                "address": client_address,
                "partida_id": partida_id
            }

        print(f"👤 Usuario conectado: {nombre_usuario} (ID: {usuario_id})")

        # ✅ Registrar sesión vía controlador
        if self.controller and usuario_id:
            self.controller.registrar_sesion(usuario_id, partida_id, client_address[0], client_address[1], "conectado")

        respuesta = {"tipo": "conexion_exitosa", "mensaje": f"Bienvenido {nombre_usuario}"}
        client_socket.send(json.dumps(respuesta).encode("utf-8"))

    def desconectar_cliente(self, client_socket, client_address):
        info = None
        with self.lock:
            info = self.clientes_conectados.pop(client_socket, None)

        if info:
            print(f"👋 Cliente desconectado: {info['nombre_usuario']} ({client_address})")
            if self.controller:
                self.controller.registrar_sesion(
                    info["usuario_id"],
                    info.get("partida_id", 0),
                    client_address[0],
                    client_address[1],
                    "desconectado"
                )
        try:
            client_socket.close()
        except Exception:
            pass

    # ------------------------------------------------
    # PROCESAMIENTO DE MENSAJES
    # ------------------------------------------------
    def procesar_mensaje(self, client_socket, client_address, mensaje):
        tipo = mensaje.get('tipo')
        if tipo == 'conexion':
            self.registrar_cliente(client_socket, client_address, mensaje)
        elif tipo == 'crear_partida':
            self.crear_partida(client_socket, mensaje)
        elif tipo == 'listar_partidas':
            self.listar_partidas(client_socket)
        elif tipo == 'iniciar_partida':
            self.iniciar_partida(client_socket, mensaje)

    def crear_partida(self, client_socket, mensaje):
        usuario_info = self.clientes_conectados[client_socket]
        usuario_id = usuario_info["usuario_id"]
        nombre_partida = mensaje.get("nombre_partida", "Nueva Partida")
        max_jugadores = mensaje.get("max_jugadores", 4)

        resultado = self.controller.crear_partida(usuario_id, nombre_partida, max_jugadores, self.host, self.port)
        client_socket.send(json.dumps(resultado).encode("utf-8"))

        if resultado.get("success"):
            self.clientes_conectados[client_socket]["partida_id"] = resultado["partida_id"]
            print(f"🎯 Partida creada: {resultado['nombre']} (ID: {resultado['partida_id']})")

    def listar_partidas(self, client_socket):
        resultado = self.controller.listar_partidas()
        client_socket.send(json.dumps(resultado).encode("utf-8"))

    def iniciar_partida(self, client_socket, mensaje):
        usuario_info = self.clientes_conectados[client_socket]
        partida_id = usuario_info.get("partida_id")

        resultado = self.controller.iniciar_partida(partida_id, usuario_info["usuario_id"])
        client_socket.send(json.dumps(resultado).encode("utf-8"))

        if resultado.get("success"):
            print(f"🚀 Partida {partida_id} iniciada por {usuario_info['nombre_usuario']}")

    # ------------------------------------------------
    # UTILIDADES
    # ------------------------------------------------
    def enviar_error(self, client_socket, mensaje):
        try:
            client_socket.send(json.dumps({"tipo": "error", "mensaje": mensaje}).encode("utf-8"))
        except Exception:
            pass

    def cerrar_servidor(self):
        print("🔒 Cerrando conexiones...")
        self.corriendo = False
        with self.lock:
            for client_socket in list(self.clientes_conectados.keys()):
                try:
                    client_socket.close()
                except Exception:
                    pass
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
        print("👋 Servidor cerrado exitosamente")


# ------------------------------------------------
# MAIN
# ------------------------------------------------
if __name__ == "__main__":
    controller = JuegoController()
    servidor = ServidorJuegoMejorado(host="localhost", port=5555, controller=controller)
    try:
        servidor.iniciar_servidor()
    except KeyboardInterrupt:
        print("\n🛑 Servidor interrumpido por el usuario")
    finally:
        servidor.cerrar_servidor()
