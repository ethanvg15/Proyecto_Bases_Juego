import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import os
from typing import Dict,Callable
import socket, threading, json

class LoginView(tk.Frame):
    def __init__(self, parent, controller, on_login_success, on_register_success):
        super().__init__(parent)
        self.controller = controller
        self.on_login_success = on_login_success
        self.on_register_success = on_register_success
        
        self.configure(bg="#2c3e50")
        self.load_background()
        self.create_widgets()

    def on_login(self):
        """Se ejecuta al presionar Enter o el botón de login"""
        username = self.username_entry.get()
        password = self.password_entry.get()

        # Llamamos a la lógica de MainView
        resultado = self.on_login_success(username, password)

        # Validamos el resultado
        if resultado and "error" in resultado:
            from tkinter import messagebox
            messagebox.showerror("Error", resultado["error"])


    def on_register(self):
        """Muestra formulario de registro"""
        register_window = tk.Toplevel(self)
        register_window.title("Registrar Nuevo Usuario")
        register_window.geometry("400x400")
        register_window.resizable(False, False)
        register_window.configure(bg="#2c3e50")
        register_window.grab_set()
        
        main_frame = tk.Frame(register_window, bg="white", padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = tk.Label(
            main_frame, 
            text="REGISTRO DE NUEVO JUGADOR", 
            font=("Arial", 14, "bold"),
            fg="#2c3e50",
            bg="white"
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        fields = [
            ("Usuario:", "username", 1),
            ("Correo:", "email", 2), 
            ("Contraseña:", "password", 3),
            ("Confirmar:", "confirm_password", 4)
        ]
        
        entries = {}
        
        for label_text, field_name, row in fields:
            tk.Label(
                main_frame, 
                text=label_text, 
                font=("Arial", 10),
                fg="#2c3e50",
                bg="white"
            ).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 10))
            
            show_char = "*" if "password" in field_name else ""
            entry = ttk.Entry(main_frame, font=("Arial", 10), width=20, show=show_char)
            entry.grid(row=row, column=1, sticky="w", pady=5)
            entries[field_name] = entry
        
        def registrar():
            username = entries["username"].get().strip()
            email = entries["email"].get().strip()
            password = entries["password"].get().strip()
            confirm_password = entries["confirm_password"].get().strip()
            
            if not all([username, email, password, confirm_password]):
                messagebox.showerror("Error", "Todos los campos son obligatorios", parent=register_window)
                return
            
            if password != confirm_password:
                messagebox.showerror("Error", "Las contraseñas no coinciden", parent=register_window)
                return
            
            if len(password) < 8:
                messagebox.showerror("Error", "La contraseña debe tener al menos 8 caracteres", parent=register_window)
                return
            
            loading_label = tk.Label(main_frame, text="Registrando...", fg="#2c3e50", bg="white")
            loading_label.grid(row=5, column=0, columnspan=2, pady=10)
            register_window.update()
            
            resultado = self.on_register_success(username, email, password)
            
            loading_label.destroy()
            
            if resultado.get("success"):
                messagebox.showinfo("Éxito", resultado.get("mensaje", "Operación exitosa"))
            else:
                messagebox.showerror("Error", resultado.get("error", "Error desconocido"))

        ttk.Button(main_frame, text="Registrar", command=registrar, width=12).grid(row=6, column=0, pady=20, padx=(0, 10))
        ttk.Button(main_frame, text="Cancelar", command=register_window.destroy, width=12).grid(row=6, column=1, pady=20)
        
        entries["username"].focus_set()
        for entry in entries.values():
            entry.bind('<Return>', lambda event: registrar())
        
        register_window.update_idletasks()
        x = (register_window.winfo_screenwidth() // 2) - (400 // 2)
        y = (register_window.winfo_screenheight() // 2) - (400 // 2)
        register_window.geometry(f"400x400+{x}+{y}")
    
    def load_background(self):
        try:
            bg_path = r'C:\Users\Ethan\Pictures\Screenshots\Captura de pantalla 2025-09-13 210051.png'
            if os.path.exists(bg_path):
                image = Image.open(bg_path)
                image = image.resize((800, 600), Image.LANCZOS)
                self.bg_image = ImageTk.PhotoImage(image)
                
                self.bg_label = tk.Label(self, image=self.bg_image)
                self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        except Exception as e:
            print(f"Error cargando fondo: {e}")
            self.configure(bg="#2c3e50")
    
    def create_widgets(self):
        main_frame = tk.Frame(self, bg="white", relief=tk.RAISED, bd=2)
        main_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=350, height=400)
        
        title_label = tk.Label(
            main_frame, text="LA ERA DE LOS CONQUISTADORES", 
            font=("Arial", 14, "bold"), fg="#2c3e50", bg="white"
        )
        title_label.pack(pady=(20, 30))
        
        form_frame = tk.Frame(main_frame, bg="white", padx=20, pady=20)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        entries = {}
        labels = ["Usuario:", "Contraseña:"]
        
        for i, label_text in enumerate(labels):
            tk.Label(form_frame, text=label_text, font=("Arial", 10, "bold"), 
                    fg="#2c3e50", bg="white").grid(row=i, column=0, sticky="w", pady=(0, 10))
            
            show = "*" if "Contraseña" in label_text else ""
            entry = ttk.Entry(form_frame, font=("Arial", 10), width=20, show=show)
            entry.grid(row=i, column=1, pady=(0, 15), padx=(10, 0))
            entries[label_text.lower().replace(":", "")] = entry
        
        self.username_entry = entries["usuario"]
        self.password_entry = entries["contraseña"]
        
        button_frame = tk.Frame(form_frame, bg="white")
        button_frame.grid(row=2, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="Iniciar Sesión", command=self.on_login,
                  style="Accent.TButton").pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="Registrar", command=self.on_register,
                  style="Secondary.TButton").pack(side=tk.LEFT)
        
        self.username_entry.bind('<Return>', lambda e: self.on_login())
        self.password_entry.bind('<Return>', lambda e: self.on_login())
        self.username_entry.focus_set()

class MapView(tk.Frame):
    def __init__(self, parent, controller, on_building_click, on_cell_click):
        super().__init__(parent)
        self.controller = controller
        self.on_building_click = on_building_click
        self.on_cell_click = on_cell_click
        self.cell_size = 40
        self.map_data = None

        self.configure(bg="#2c3e50")
        self.create_widgets()
        self.inventario_win = None
        self._inv_body = None

        # Bind de teclas de flechas
        self.bind_all("<Up>", lambda e: self.mover_jugador(0, -1))
        self.bind_all("<Down>", lambda e: self.mover_jugador(0,1))
        self.bind_all("<Left>", lambda e: self.mover_jugador(-1,0))
        self.bind_all("<Right>", lambda e: self.mover_jugador(1, 0))

        #recolectar recursos con espacio
        self.bind_all("<space>", lambda e: self.recolectar_recurso())

    def recolectar_recurso(self):
        usuario = self.controller.get_current_user()
        if not usuario or "asentamiento" not in usuario:
            return

        asentamiento = usuario["asentamiento"]
        x, y = asentamiento.get("coord_x"), asentamiento.get("coord_y")
        if x is None or y is None:
            return

        if not self.map_data or y >= len(self.map_data) or x >= len(self.map_data[0]):
            return

        celda = self.map_data[y][x]
        celda_id = celda.get("celda_id")
        if not celda_id:
            return

        resultado = self.controller.recolectar_recurso(celda_id)

        from tkinter import messagebox
        if "error" in resultado:
            messagebox.showerror("Recolección", resultado["error"])
        else:
            mensaje = resultado["mensaje"]
            messagebox.showinfo("Recolección", mensaje)

            # ✅ Quitar obstáculo del mapa
            self.map_data[y][x]["obstaculo"] = None
            self.map_data[y][x]["tipo"] = "vacio"

            self.load_map(self.map_data, asentamiento)

            # ✅ Mostrar mensaje flotante
            partes = mensaje.split()
            if len(partes) >= 2 and partes[0].isdigit():
                cantidad = partes[0]
                recurso = partes[2] if len(partes) >= 3 else ""
                self.mostrar_mensaje_flotante(x, y, f"+{cantidad} {recurso}")

            # ✅ Refrescar inventario
            if hasattr(self, "actualizar_inventario"):
                self.actualizar_inventario()


    def load_map(self, mapa_data, asentamiento=None):
        """Carga y dibuja el mapa con obstáculos, asentamiento fijo y jugador móvil"""
        self.map_data = mapa_data
        self.canvas.delete("all")

        if not mapa_data:
            return

        alto = len(mapa_data)
        ancho = len(mapa_data[0]) if alto > 0 else 0

        canvas_width = self.canvas.winfo_width() or 800
        canvas_height = self.canvas.winfo_height() or 600

        cell_width = canvas_width // ancho if ancho > 0 else 10
        cell_height = canvas_height // alto if alto > 0 else 10
        self.cell_size = min(cell_width, cell_height)

        emojis_obstaculos = {
            'escombros': '🗿',
            'arboles': '🌳',
            'minas': '⛏️',
            'ruinas': '🏛️'
        }

        # Usuario actual para diferenciar zonas
        current_user = self.controller.get_current_user()
        usuario_id = current_user.get("usuario_id") if current_user else None

        for y, fila in enumerate(mapa_data):
            for x, celda in enumerate(fila):
                tipo = celda.get("tipo", "vacio")
                obstaculo = celda.get("obstaculo")

                # Color base
                color = "#bdc3c7" if tipo == "vacio" else "#7f8c8d"

                # Colorear celdas de zonas reclamadas
                zona_estado = celda.get("zona_estado")
                propietario = celda.get("propietario_id")
                if zona_estado == "reclamada":
                    if propietario == usuario_id:
                        color = "#2ecc71"   # Verde claro en las celdas propias
                    else:
                        color = "#e67e22"   # Naranja en las celdas de otros

                x1, y1 = x * self.cell_size, y * self.cell_size
                x2, y2 = x1 + self.cell_size, y1 + self.cell_size

                # Dibujar celda
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#ecf0f1")

                # Dibujar obstáculo
                if obstaculo and obstaculo in emojis_obstaculos:
                    self.canvas.create_text(
                        (x1 + x2) // 2, (y1 + y2) // 2,
                        text=emojis_obstaculos[obstaculo],
                        font=("Arial", self.cell_size // 3)
                    )

        # ✅ Superponer bordes de zonas 5x5
        for y in range(0, alto, 5):
            for x in range(0, ancho, 5):
                x1, y1 = x * self.cell_size, y * self.cell_size
                x2, y2 = min(ancho, x + 5) * self.cell_size, min(alto, y + 5) * self.cell_size

                # Revisar la zona para colorear su borde
                # Buscamos una celda dentro de la zona que tenga info de propietario
                sample_cell = self.map_data[y][x]
                zona_estado = sample_cell.get("zona_estado")
                propietario = sample_cell.get("propietario_id")

                borde_color = "#000000"  # Negro por defecto
                if zona_estado == "reclamada":
                    if propietario == usuario_id:
                        borde_color = "#27ae60"  # Verde intenso
                    else:
                        borde_color = "#d35400"  # Naranja intenso

                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    outline=borde_color,
                    width=3  # más grueso para que se note
                )

        # 🔹 Asentamiento fijo (🏠) SIEMPRE en su lugar original
        if asentamiento and "coord_x" in asentamiento and "coord_y" in asentamiento:
            ax, ay = asentamiento["coord_x"], asentamiento["coord_y"]
            x1, y1 = ax * self.cell_size, ay * self.cell_size
            x2, y2 = x1 + self.cell_size, y1 + self.cell_size
            # Fondo rojo + icono de casa
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#e74c3c", outline="black")
            self.canvas.create_text(
                x1 + self.cell_size // 2,
                y1 + self.cell_size // 2,
                text="🏠",
                font=("Arial", self.cell_size // 2)
            )

        # 🔹 Jugador móvil (👤) - independiente del asentamiento
        if not hasattr(self, "jugador_pos"):
            # Si nunca se movió, inicia en el asentamiento
            if asentamiento:
                self.jugador_pos = (asentamiento["coord_x"], asentamiento["coord_y"])
            else:
                self.jugador_pos = (0, 0)

        jx, jy = self.jugador_pos
        x1, y1 = jx * self.cell_size, jy * self.cell_size
        self.jugador_icon = self.canvas.create_text(
            x1 + self.cell_size // 2,
            y1 + self.cell_size // 2,
            text="👤",
            font=("Arial", self.cell_size // 2)
        )


        self.canvas.config(scrollregion=(0, 0, ancho * self.cell_size, alto * self.cell_size))

    def update_cell(self, x, y, celda_data):
        """Actualiza visualmente una celda específica del mapa"""
        if not self.map_data:
            return
        
        try:
            # Actualizar datos internos del mapa
            self.map_data[y][x] = celda_data  

            # Tamaño de celda
            cell_size = self.cell_size

            # Coordenadas gráficas
            x1 = x * cell_size
            y1 = y * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            # Limpiar la celda anterior (dibujada antes)
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#bdc3c7", outline="#ecf0f1")

            # Colorear según tipo
            tipo = celda_data.get("tipo", "vacio")
            obstaculo = celda_data.get("obstaculo")

            if tipo == "vacio":
                color = "#bdc3c7"
            else:
                color = "#7f8c8d"

            self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#ecf0f1")

            # Dibujar obstáculo (si existe)
            emojis_obstaculos = {
                'escombros': '🗿',
                'arboles': '🌳',
                'minas': '⛏️',
                'ruinas': '🏛️'
            }

            if obstaculo and obstaculo in emojis_obstaculos:
                self.canvas.create_text(
                    (x1 + x2) // 2, (y1 + y2) // 2,
                    text=emojis_obstaculos[obstaculo],
                    font=("Arial", cell_size // 3)
                )

            # Si hay jugador en esta celda → poner símbolo 👤 encima
            usuario = self.controller.get_current_user()
            asentamiento = usuario.get("asentamiento") if usuario else None
            if asentamiento and asentamiento.get("coord_x") == x and asentamiento.get("coord_y") == y:
                self.canvas.create_rectangle(x1, y1, x2, y2, fill="#e74c3c", outline="black")
                self.canvas.create_text(
                    (x1 + x2) // 2, (y1 + y2) // 2,
                    text="👤",
                    font=("Arial", cell_size // 2)
                )

        except Exception as e:
            print(f"[MapView] ❌ Error actualizando celda ({x},{y}): {str(e)}")

    def dibujar_jugador(self):
        """Dibuja al jugador en su posición actual"""
        if not self.player_pos:
            return

        x, y = self.player_pos
        x1, y1 = x * self.cell_size, y * self.cell_size
        self.canvas.create_text(x1 + self.cell_size // 2,
                                y1 + self.cell_size // 2,
                                text="👤",
                                font=("Arial", self.cell_size // 2))
    
    def mover_jugador(self, dx, dy):
        usuario = self.controller.get_current_user()
        if not usuario or "asentamiento" not in usuario:
            print("[MapView] ❌ No hay jugador/asentamiento")
            return

        asentamiento = usuario["asentamiento"]
        x, y = asentamiento.get("coord_x"), asentamiento.get("coord_y")

        resultado = self.controller.mover_jugador(dx, dy)

        if "error" in resultado:
            from tkinter import messagebox
            messagebox.showerror("Movimiento inválido", resultado["error"])
            return

        # Actualizar coordenadas en memoria
        asentamiento["coord_x"] = resultado["coord_x"]
        asentamiento["coord_y"] = resultado["coord_y"]

        # Redibujar solo la celda antigua y la nueva
        if self.map_data:
            self.update_cell(x, y, self.map_data[y][x])
            self.update_cell(resultado["coord_x"], resultado["coord_y"], self.map_data[resultado["coord_y"]][resultado["coord_x"]])

        print(f"[MapView] ✅ Jugador se movió a {resultado['coord_x']}, {resultado['coord_y']}, celda {resultado['celda_id']} visitada")

    # ---------------------------
    # Movimiento y reclamar zona
    # ---------------------------
    def mover_jugador(self, dx, dy):
        """Mueve 1x1 al jugador y decide si habilitar 'Reclamar'."""
        # Posición actual
        if not hasattr(self, "jugador_pos") or self.jugador_pos is None:
            return

        x, y = self.jugador_pos
        nx, ny = x + dx, y + dy
        # Limitar a bordes del mapa
        if nx < 0 or ny < 0 or not self.map_data:
            return
        alto = len(self.map_data)
        ancho = len(self.map_data[0]) if alto > 0 else 0
        if nx >= ancho or ny >= alto:
            return

        res = self.controller.mover_jugador(dx, dy)
        if "error" in res:
            from tkinter import messagebox
            messagebox.showerror("Movimiento inválido", res["error"])
            return

        # Actualizar la posición del icono
        self.jugador_pos = (res["coord_x"], res["coord_y"])
        if hasattr(self, "jugador_icon") and self.jugador_icon:
            x1 = self.jugador_pos[0] * self.cell_size + self.cell_size // 2
            y1 = self.jugador_pos[1] * self.cell_size + self.cell_size // 2
            self.canvas.coords(self.jugador_icon, x1, y1)

        # Consultar si hay algo reclamable en la nueva celda
        info = self.controller.verificar_celda_actual(self.jugador_pos[0], self.jugador_pos[1])

        # 🔹 Forzar sincronización con mapa en memoria
        if info.get("reclamable") and info.get("tipo") == "obstaculo":
            self.map_data[self.jugador_pos[1]][self.jugador_pos[0]]["obstaculo"] = info.get("obstaculo")
        elif info.get("reclamable") and info.get("tipo") == "esencia":
            self.map_data[self.jugador_pos[1]][self.jugador_pos[0]]["recurso"] = "esencia"
            self.map_data[self.jugador_pos[1]][self.jugador_pos[0]]["cantidad"] = info.get("cantidad")

        self._actualizar_boton_reclamar(info)


    def create_widgets(self):
        """Crea los widgets del mapa"""
        main_frame = tk.Frame(self, bg="#2c3e50")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Panel de información
        info_frame = tk.Frame(main_frame, bg="#34495e", relief=tk.RAISED, bd=2)
        info_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))

        tk.Label(info_frame, text="Mapa del Territorio", font=("Arial", 12, "bold"), 
                 fg="white", bg="#34495e").pack(pady=10, side=tk.LEFT)

        # Frame para botones (Inventario, Civilización, Reclamar Zona)
        botones_frame = tk.Frame(info_frame, bg="#34495e")
        botones_frame.pack(side=tk.RIGHT, padx=10, pady=10)

        # Botón Reclamar Zona
        zona_btn = ttk.Button(
            botones_frame, 
            text="🏴 Reclamar Zona",
            command=self.reclamar_zona,
            width=15
        )
        zona_btn.pack(side=tk.RIGHT, padx=(10, 5))

        # Botón Civilización
        civ_btn = ttk.Button(
            botones_frame, 
            text="🏛️ Civilización", 
            command=self.mostrar_civilizacion,
            width=12
        )
        civ_btn.pack(side=tk.RIGHT, padx=(10, 5))

        # Botón Inventario
        inv_btn = ttk.Button(
            botones_frame, 
            text="📦 Inventario", 
            command=self.mostrar_inventario,
            width=12
        )
        inv_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # Botón Recolectar Obstáculo (oculto por defecto)
        self.recolectar_btn = ttk.Button(
            botones_frame,
            text="⛏️ Recolectar",
            command=lambda:self.recolectar_actual(*self.jugador_pos),
            width=12,
            state="disabled"
        )
        self.recolectar_btn.pack(side=tk.RIGHT, padx=(10, 5))
        self.recolectar_btn.pack_forget()  # Ocultarlo al inicio

        # Dentro del panel superior (donde pones Inventario / Civilización)
        self.btn_reclamar = ttk.Button(
            botones_frame,
            text="Reclamar",
            command=self._accion_reclamar,
            width=12
        )
        self.btn_reclamar.pack(side=tk.RIGHT, padx=(10, 5))
        self.btn_reclamar.state(["disabled"])  # empieza deshabilitado

        # Para guardar el último estado reclamable
        self._reclamable_info = None

        # Canvas del mapa
        self.canvas_frame = tk.Frame(main_frame, bg="#2c3e50")
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self.canvas_frame, bg="#ecf0f1", highlightthickness=0)

        v_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)

        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")

        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)

        self.map_container = tk.Frame(self.canvas, bg="#ecf0f1")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.map_container, anchor="nw")

        self.map_container.bind("<Configure>", self.on_frame_configure)
        self.canvas.bind("<Configure>", self.on_canvas_configure)

    def _accion_reclamar(self):
        """Ejecuta la reclamación en la celda actual si es posible."""
        if not self._reclamable_info or not self._reclamable_info.get("reclamable"):
            return

        x, y = self.jugador_pos
        res = self.controller.reclamar_en_celda(x, y)

        from tkinter import messagebox
        if res.get("success"):
            messagebox.showinfo("Recolección", res.get("mensaje", "Recolección completada"))

            # Actualizar inventario si está abierto
            if hasattr(self, "actualizar_inventario"):
                self.actualizar_inventario()

            # Quitar obstáculo del mapa en memoria (si lo había)
            celda = self.map_data[y][x]
            if isinstance(celda, dict):
                celda["obstaculo"] = None
                if celda.get("recurso") == "esencia":
                    celda["recurso"] = None
                    celda["cantidad"] = 0

            # Redibujar solo esa celda (o todo el mapa si quieres simple)
            self.load_map(self.map_data, {"coord_x": self.jugador_pos[0], "coord_y": self.jugador_pos[1]})

            # Tras recolectar, ya no es reclamable
            self._actualizar_boton_reclamar({"reclamable": False})
        else:
            messagebox.showwarning("No recolectado", res.get("mensaje", "No se pudo reclamar"))


    def _actualizar_boton_reclamar(self, info: dict):
        """Habilita/deshabilita y rotula el botón según la info de la celda."""
        self._reclamable_info = info
        if not info or not info.get("reclamable"):
            self.btn_reclamar.config(text="Reclamar")
            self.btn_reclamar.state(["disabled"])
            return

        tipo = info.get("tipo")
        if tipo == "obstaculo":
            self.btn_reclamar.config(text="Reclamar obstáculo")
        elif tipo == "esencia":
            self.btn_reclamar.config(text="Reclamar esencia")
        else:
            self.btn_reclamar.config(text="Reclamar")

        self.btn_reclamar.state(["!disabled"])

    
    
    def verificar_celda_actual(self):
        """Verifica si el jugador está sobre un obstáculo"""
        if not self.jugador_pos or not self.map_data:
            return None

        x, y = self.jugador_pos
        celda = self.map_data[y][x]
        return celda

    def actualizar_estado_botones(self):
        """Activa/desactiva botón Recolectar según la celda actual"""
        celda = self.verificar_celda_actual()
        if celda and celda.get("obstaculo"):
            self.recolectar_btn.config(state="normal")
        else:
            self.recolectar_btn.config(state="disabled")

    def recolectar_recurso(self):
        """Recolecta recurso en la celda actual"""
        usuario = self.controller.get_current_user()
        if not usuario:
            messagebox.showerror("Error", "No hay usuario autenticado")
            return

        celda = self.verificar_celda_actual()
        if not celda or not celda.get("obstaculo"):
            messagebox.showwarning("Atención", "No hay obstáculo en esta celda")
            return

        resultado = self.controller.recolectar_obstaculo(celda["coord_x"], celda["coord_y"])

        if resultado.get("success"):
            messagebox.showinfo("Éxito", resultado["mensaje"])

            # 🔹 Actualizar la celda en memoria (marcar como vacía)
            celda["obstaculo"] = None
            celda["tipo"] = "vacio"
            celda["recurso"] = None
            celda["cantidad"] = 0

            # 🔹 Redibujar SOLO esa celda sin recargar todo el mapa
            self.redibujar_celda(celda)

            # 🔹 Actualizar inventario
            self.actualizar_inventario()

        else:
            messagebox.showerror("Error", resultado.get("error", "Fallo al recolectar recurso"))

    def redibujar_celda(self, celda: dict):
        """Redibuja visualmente una celda específica del mapa"""
        x, y = celda["coord_x"], celda["coord_y"]

        x1, y1 = x * self.cell_size, y * self.cell_size
        x2, y2 = x1 + self.cell_size, y1 + self.cell_size

        # 🔹 Determinar color base
        color = "#bdc3c7" if celda.get("tipo") == "vacio" else "#7f8c8d"

        # 🔹 Revisar si pertenece a zona reclamada
        zona_estado = celda.get("zona_estado")
        propietario = celda.get("propietario_id")
        usuario = self.controller.get_current_user()
        usuario_id = usuario.get("usuario_id") if usuario else None

        if zona_estado == "reclamada":
            if propietario == usuario_id:
                color = "#2ecc71"  # Verde si es del jugador
            else:
                color = "#e67e22"  # Naranja si es de otro

        # 🔹 Dibujar fondo actualizado
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#ecf0f1")

        # 🔹 Si aún tiene obstáculo, dibujar emoji
        emojis_obstaculos = {
            'escombros': '🗿',
            'arboles': '🌳',
            'minas': '⛏️',
            'ruinas': '🏛️'
        }
        if celda.get("obstaculo") and celda["obstaculo"] in emojis_obstaculos:
            self.canvas.create_text(
                (x1 + x2) // 2, (y1 + y2) // 2,
                text=emojis_obstaculos[celda["obstaculo"]],
                font=("Arial", self.cell_size // 3)
            )

        # 🔹 Si el jugador está en esta celda, volver a dibujar su icono
        if self.jugador_pos == (x, y):
            self.jugador_icon = self.canvas.create_text(
                x1 + self.cell_size // 2,
                y1 + self.cell_size // 2,
                text="👤",
                font=("Arial", self.cell_size // 2)
            )


    def actualizar_botones_contextuales(self):
        """Muestra u oculta el botón de recolección según la celda actual"""
        if not hasattr(self, "jugador_pos") or not self.jugador_pos:
            self.recolectar_btn.pack_forget()
            return
        
        x, y = self.jugador_pos
        if not self.map_data or y >= len(self.map_data) or x >= len(self.map_data[0]):
            self.recolectar_btn.pack_forget()
            return

        celda = self.map_data[y][x]
        obstaculo = celda.get("obstaculo")

        if obstaculo:  
            self.recolectar_btn.pack(side=tk.RIGHT, padx=(10, 5))
        else:
            self.recolectar_btn.pack_forget()
    
    def recolectar_actual(self, x: int, y: int):
        """
        Acción del botón 'Reclamar': inicia la cosecha en la celda actual.
        """
        res = self.controller.recolectar_obstaculo(x, y)

        if "error" in res:
            messagebox.showerror("Error", res["error"])
        elif res.get("success"):
            # ⏳ Mostrar aviso de inicio
            messagebox.showinfo("Recolección", res["mensaje"])
        else:
            messagebox.showwarning("Aviso", "No se pudo iniciar la recolección.")


    def finalizar_cosecha(self, cosecha_id):
        res = self.controller.finalizar_cosecha(cosecha_id)
        if "error" in res:
            messagebox.showwarning("Recolección", res["error"])
        else:
            messagebox.showinfo("Recolección", res["mensaje"])
            self.controller.main_view.load_map_data()


    def reclamar_zona(self):
        """Reclamar la zona donde está el jugador"""
        from tkinter import messagebox

        resultado = self.controller.reclamar_zona_actual()

        if resultado.get("success"):
            messagebox.showinfo("Zona Reclamada", resultado["mensaje"])
        else:
            messagebox.showerror("Error", f"Falló al reclamar zona: {resultado.get('error')}")


    def mostrar_mensaje_flotante(self, x, y, texto, color="green"):
        """Muestra un mensaje flotante sobre una celda y lo elimina después de 2s"""
        if not hasattr(self, "canvas"):
            return

        # Coordenadas en pixeles del centro de la celda
        x1 = x * self.cell_size + self.cell_size // 2
        y1 = y * self.cell_size + self.cell_size // 2

        # Crear texto flotante
        texto_id = self.canvas.create_text(
            x1, y1 - 20,  # un poco arriba de la celda
            text=texto,
            font=("Arial", 12, "bold"),
            fill=color
        )

        # Animar hacia arriba un poco
        def animar(offset=0):
            if offset < 20:
                self.canvas.move(texto_id, 0, -1)  # subir
                self.after(30, lambda: animar(offset + 1))

        animar()

        # Eliminar después de 2 segundos
        self.after(2000, lambda: self.canvas.delete(texto_id))

    def mostrar_info_zona(self, event, zona_id):
        """Muestra popup con info de exploración y recursos de la zona"""
        info = self.controller.obtener_info_zona(zona_id)
        if "error" in info:
            return

        texto = (f"📍 Zona {info['zona_id']}\n"
                f"Exploración: {info['visitadas']}/{info['total_celdas']} celdas\n"
                f"Recursos: {info['recursos_recolectados']}/{info['recursos_totales']}")

        # Crear tooltip temporal
        x, y = event.x_root + 10, event.y_root + 10
        top = tk.Toplevel(self)
        top.wm_overrideredirect(True)
        top.geometry(f"+{x}+{y}")
        label = tk.Label(top, text=texto, background="yellow", relief="solid", borderwidth=1, font=("Arial", 9))
        label.pack()

        # Auto-destruir después de 2 segundos
        self.after(2000, top.destroy)


    def on_cell_click(self, x, y):
        """Maneja clic en celda del mapa"""
        try:
            # Pedir al modelo qué zona corresponde a esta celda
            zona_id = self.controller.obtener_zona_por_celda(x, y)

            if not zona_id:
                messagebox.showerror("Error", "No se encontró zona asociada a esta celda")
                return

            # Preguntar al jugador si quiere reclamar la zona
            respuesta = messagebox.askyesno(
                "Reclamar Zona",
                f"¿Deseas reclamar la zona #{zona_id}?"
            )

            if respuesta:
                resultado = self.controller.reclamar_zona(zona_id)
                if resultado.get("success"):
                    messagebox.showinfo("Éxito", resultado["mensaje"])
                else:
                    messagebox.showerror("Error", resultado.get("error", "No se pudo reclamar la zona"))
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo procesar clic en celda: {str(e)}")
    def actualizar_inventario(self):
        """Refresca los datos del inventario si la ventana está abierta"""
        resultado = self.controller.obtener_inventario()

        if "error" in resultado:
            return
        recursos = resultado.get("inventario", {})

        # Si ya existe ventana abierta, refrescar contenido
        if hasattr(self, "ventana_inventario") and self.ventana_inventario.winfo_exists():
            for widget in self.ventana_inventario_frame.winfo_children():
                widget.destroy()

            if recursos:
                for recurso, cantidad in recursos.items():
                    tk.Label(
                        self.ventana_inventario_frame,
                        text=f"{recurso.capitalize()}: {cantidad}",
                        font=("Arial", 12),
                        fg="white", bg="#34495e"
                    ).pack(anchor="w", pady=4)
            else:
                tk.Label(
                    self.ventana_inventario_frame,
                    text="No hay recursos registrados.",
                    font=("Arial", 12),
                    fg="white", bg="#34495e"
                ).pack()

    # ---------------------------
    # Inventario y civilización (dejas tu lógica actual)
    # ---------------------------
    def mostrar_civilizacion(self):
        """(Tu implementación actual se mantiene)"""
        try:
            print("🔍 DEBUG: Iniciando mostrar_civilizacion")
            usuario = self.controller.get_current_user() if hasattr(self.controller, 'get_current_user') else None
            if not usuario:
                print("❌ DEBUG: No hay usuario autenticado")
                messagebox.showerror("Error", "No hay usuario autenticado")
                return

            print(f"✅ DEBUG: Usuario obtenido - ID: {usuario.get('usuario_id')}, Nombre: {usuario.get('nombre_usuario')}")

            if not hasattr(self.controller, 'model'):
                print("❌ DEBUG: No se encuentra el modelo en el controlador")
                messagebox.showerror("Error", "Error interno del sistema")
                return

            asentamiento = self.controller.model.obtener_asentamiento(usuario["usuario_id"])
            print(f"🔍 DEBUG: Asentamiento obtenido: {asentamiento}")

            if not asentamiento or "civilizacion_id" not in asentamiento:
                print("❌ DEBUG: No se pudo obtener asentamiento o civilizacion_id")
                messagebox.showerror("Error", "No se encontró asentamiento del jugador")
                return

            civilizacion_id = asentamiento["civilizacion_id"]
            print(f"✅ DEBUG: Civilización ID: {civilizacion_id}")

            resultado = self.controller.model.execute_query(
                """SELECT nombre, etiqueta, descripcion, ventaja 
                   FROM civilizaciones WHERE civilizacion_id = %s""",
                (civilizacion_id,)
            )
            print(f"🔍 DEBUG: Resultado de query: {resultado}")

            if not resultado or not resultado[0]:
                print("❌ DEBUG: No se encontró la civilización en la base de datos")
                todas_civ = self.controller.model.execute_query("SELECT * FROM civilizaciones")
                print(f"🔍 DEBUG: Todas las civilizaciones en BD: {todas_civ}")
                messagebox.showerror("Error", "No se encontró información de la civilización en la base de datos")
                return

            civ_nombre, civ_etiqueta, civ_descripcion, civ_ventaja = resultado[0]
            print(f"✅ DEBUG: Civilización encontrada - Nombre: {civ_nombre}")

            civ_win = tk.Toplevel(self)
            civ_win.title(f"Civilización - {civ_nombre}")
            civ_win.geometry("500x400")
            civ_win.configure(bg="#2c3e50")
            civ_win.resizable(False, False)

            titulo_label = tk.Label(
                civ_win, text=f"🏛️ {civ_nombre.upper()}",
                font=("Arial", 18, "bold"), fg="#e74c3c", bg="#2c3e50"
            )
            titulo_label.pack(pady=(20, 15))

            content_frame = tk.Frame(civ_win, bg="#34495e", padx=25, pady=20)
            content_frame.pack(fill=tk.BOTH, expand=True, padx=25, pady=15)

            tk.Label(content_frame, text=f"🔖 {civ_etiqueta}", font=("Arial", 12, "italic"),
                     fg="#3498db", bg="#34495e").pack(anchor="w", pady=(0, 20))

            tk.Label(content_frame, text="📖 DESCRIPCIÓN:", font=("Arial", 11, "bold"),
                     fg="white", bg="#34495e", anchor="w").pack(anchor="w", pady=(0, 8))

            desc_label = tk.Label(content_frame, text=civ_descripcion, font=("Arial", 10),
                                  fg="#ecf0f1", bg="#34495e", wraplength=400,
                                  justify=tk.LEFT, anchor="w")
            desc_label.pack(anchor="w", pady=(0, 20))

            tk.Label(content_frame, text="⚡ VENTAJA ESPECIAL:", font=("Arial", 11, "bold"),
                     fg="#f39c12", bg="#34495e", anchor="w").pack(anchor="w", pady=(0, 8))

            ventaja_label = tk.Label(content_frame, text=civ_ventaja, font=("Arial", 10, "bold"),
                                     fg="#2ecc71", bg="#34495e", wraplength=400,
                                     justify=tk.LEFT, anchor="w")
            ventaja_label.pack(anchor="w", pady=(0, 25))

            ttk.Button(civ_win, text="Cerrar", command=civ_win.destroy, style="Danger.TButton").pack(pady=(10, 20))

            civ_win.update_idletasks()
            x = (civ_win.winfo_screenwidth() // 2) - (500 // 2)
            y = (civ_win.winfo_screenheight() // 2) - (400 // 2)
            civ_win.geometry(f"500x400+{x}+{y}")

        except Exception as e:
            print(f"❌ ERROR COMPLETO: {str(e)}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Error", f"Error mostrando civilización: {str(e)}")

    def mostrar_inventario(self):
        """Abre (o refresca) la ventana de inventario del asentamiento."""


        # 1) Obtener asentamiento del usuario via controlador/modelo
        usuario = self.controller.get_current_user()
        if not usuario or "usuario_id" not in usuario:
            messagebox.showerror("Error", "No hay usuario autenticado")
            return

        asent = self.controller.model.obtener_asentamiento(usuario["usuario_id"])
        if not asent or "asentamiento_id" not in asent:
            messagebox.showerror("Error", "No se encontró el asentamiento del jugador")
            return

        items = self.controller.obtener_inventario(asent["asentamiento_id"])
        if isinstance(items, dict) and "error" in items:
            messagebox.showerror("Error", f"No se pudo cargar inventario: {items['error']}")
            return

        # 2) Si la ventana ya existe, refrescar y traer al frente
        if self.inventario_win and self.inventario_win.winfo_exists():
            self._render_inventario(items)  # solo re-pintar
            self.inventario_win.lift()
            return

        # 3) Crear la ventana por primera vez
        self.inventario_win = tk.Toplevel(self)
        self.inventario_win.title("Inventario del Asentamiento")
        self.inventario_win.geometry("360x280")
        self.inventario_win.configure(bg="#2c3e50")
        self.inventario_win.resizable(False, False)

        tk.Label(
            self.inventario_win, text="📦 Inventario",
            font=("Arial", 14, "bold"), fg="white", bg="#2c3e50"
        ).pack(pady=(12, 6))

        frame = tk.Frame(self.inventario_win, bg="#34495e", padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 12))

        # Encabezados
        head = tk.Frame(frame, bg="#34495e")
        head.pack(fill=tk.X)
        tk.Label(head, text="Recurso", fg="white", bg="#34495e", font=("Arial", 10, "bold"), anchor="w").pack(side=tk.LEFT, expand=True, fill=tk.X)
        tk.Label(head, text="Cantidad", fg="white", bg="#34495e", font=("Arial", 10, "bold")).pack(side=tk.RIGHT)

        # Cuerpo (se redibuja en _render_inventario)
        self._inv_body = tk.Frame(frame, bg="#34495e")
        self._inv_body.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        # Botón cerrar
        ttk.Button(self.inventario_win, text="Cerrar", command=self.inventario_win.destroy).pack(pady=(0, 10))

        self._render_inventario(items)

    def _render_inventario(self, items):
        """Pinta el listado de recursos en el body del inventario."""
        # Limpiar
        for w in self._inv_body.winfo_children():
            w.destroy()

        if not items:
            tk.Label(self._inv_body, text="(Vacío)", fg="#ecf0f1", bg="#34495e", font=("Arial", 11, "italic")).pack()
            return

        for it in items:
            fila = tk.Frame(self._inv_body, bg="#34495e")
            fila.pack(fill=tk.X, pady=2)
            tk.Label(fila, text=str(it["recurso"]).capitalize(), fg="white", bg="#34495e", anchor="w").pack(side=tk.LEFT, expand=True, fill=tk.X)
            tk.Label(fila, text=str(it["cantidad"]), fg="white", bg="#34495e").pack(side=tk.RIGHT)


    def actualizar_inventario(self):
        """Refresca la lista si la ventana está abierta."""
        if not self.inventario_win or not self.inventario_win.winfo_exists():
            return

        usuario = self.controller.get_current_user()
        if not usuario or "usuario_id" not in usuario:
            return

        asent = self.controller.model.obtener_asentamiento(usuario["usuario_id"])
        if not asent or "asentamiento_id" not in asent:
            return

        items = self.controller.obtener_inventario(asent["asentamiento_id"])
        if isinstance(items, dict) and "error" in items:
            return

        self._render_inventario(items)
    # ---------------------------
    # Redimensionado
    # ---------------------------
    def on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        if self.map_data:
            # Recalcular y redibujar con el nuevo tamaño
            # Recuperar asentamiento actual para posicionar jugador correctamente
            asent = None
            try:
                if hasattr(self.controller, "obtener_asentamiento_actual"):
                    asent = self.controller.obtener_asentamiento_actual()
                elif hasattr(self.controller, "model") and hasattr(self.controller, "get_current_user"):
                    u = self.controller.get_current_user() or {}
                    uid = u.get("usuario_id")
                    if uid and hasattr(self.controller.model, "obtener_asentamiento"):
                        asent = self.controller.model.obtener_asentamiento(uid)
            except Exception:
                pass
            self.load_map(self.map_data, asent)


class MainView(tk.Tk):

    def __init__(self, controller):
        print("[DEBUG] Entrando a MainView.__init__")
        super().__init__()
        print("[DEBUG] super().__init__() OK")
        self.controller = controller
        print("[DEBUG] self.controller asignado")
        self.controller.main_view = self
        print("[DEBUG] self.controller.main_view asignado")

        self.title("La Era de los Conquistadores")
        print("[DEBUG] self.title OK")
        self.geometry("800x600")
        print("[DEBUG] self.geometry OK")
        self.configure(bg="#2c3e50")
        print("[DEBUG] self.configure(bg) OK")
        self.configure_styles()
        print("[DEBUG] self.configure_styles OK")

        self.container = tk.Frame(self)
        self.container.pack(fill=tk.BOTH, expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)
        print("[DEBUG] self.container OK")

        self.frames = {}
        print("[DEBUG] self.frames dict OK")

        # 1. Vista Login
        print("[DEBUG] Creando LoginView...")
        login_frame = LoginView(
            parent=self.container, 
            controller=self.controller,
            on_login_success=self.on_login_success,
            on_register_success=self.on_register_success
        )
        self.frames["LoginView"] = login_frame
        login_frame.grid(row=0, column=0, sticky="nsew")
        
        # 2. Vista Conexión
        print("[DEBUG] Creando ConexionView...")
        conexion_frame = ConexionView(
            parent=self.container, 
            controller=self.controller,
            on_conexion_exitosa=self.on_conexion_servidor_exitosa
        )
        self.frames["ConexionView"] = conexion_frame
        conexion_frame.grid(row=0, column=0, sticky="nsew")
        
        # 3. Vista Mapa
        print("[DEBUG] Creando MapView...")
        map_frame = MapView(
            parent=self.container, 
            controller=self.controller,
            on_building_click=self.on_building_click,
            on_cell_click=self.on_cell_click
        )
        self.frames["MapView"] = map_frame
        map_frame.grid(row=0, column=0, sticky="nsew")
        
        # Mostrar primero el login
        self.show_frame("LoginView")
        print("[DEBUG] Vista LoginView mostrada")
        

    # ---------- LOGIN ----------
    def on_login_success(self, username, password):
        print(f"[LOGIN] Intentando login: {username}")
        resultado = self.controller.autenticar_usuario(username, password)
        print(f"[CONTROLLER] Resultado autenticación: {resultado}")

        if resultado.get("exito"):
            usuario_id = resultado["usuario_id"]
            asentamiento = resultado.get("asentamiento")

            # Guardar usuario
            self.controller.set_current_user({
                "usuario_id": usuario_id,
                "nombre_usuario": username,
                "asentamiento": asentamiento
            })
            print(f"[MAINVIEW] Login exitoso. Usuario: {username} (ID {usuario_id})")

            # Conectar al servidor con parámetros correctos
            host, port = "localhost", 5555
            try:
                self.frames["ConexionView"].conectar_al_servidor()
            except Exception as e:
                from tkinter import messagebox
                messagebox.showerror("Error", f"No se pudo conectar al servidor: {str(e)}")
                return {"error": str(e)}

            self.show_frame("ConexionView")
            return {"success": True, "usuario_id": usuario_id}
        else:
            from tkinter import messagebox
            messagebox.showerror("Error", "Credenciales incorrectas o usuario no encontrado")
            return {"error": "Credenciales incorrectas"}


    def on_register_success(self, username, email, password):
        """Maneja registro exitoso"""
        resultado = self.controller.registrar_usuario(username, email, password)
        print(f"[DEBUG] Resultado registro: {resultado}")

        if resultado.get("success"):
            # Login automático
            resultado_login = self.controller.autenticar_usuario(username, password)
            if resultado_login.get("exito"):
                usuario = self.controller.get_current_user()
                print(f"[DEBUG] Usuario después de registro: {usuario}")

                if usuario and 'usuario_id' in usuario:
                    if "warning" in resultado:
                        print("[DEBUG] Intentando crear asentamiento después de warning...")
                        resultado_asentamiento = self.controller.crear_asentamiento_inicial()
                        print(f"[DEBUG] Resultado creación asentamiento: {resultado_asentamiento}")

                        if "error" in resultado_asentamiento:
                            from tkinter import messagebox
                            messagebox.showwarning(
                                "Advertencia",
                                f"Registro exitoso pero error creando asentamiento: {resultado_asentamiento['error']}."
                            )

                # Ir a conexión
                self.show_frame("ConexionView")
                return resultado

        return resultado


    # ---------- CONEXIÓN ----------
    def on_conexion_servidor_exitosa(self):
        print("[DEBUG] Conexión al servidor exitosa, mostrando MapView")
        self.show_frame("MapView")
        self.after(100, self.load_map_data)  # usar after para dar tiempo al canvas


    # ---------- ACCIONES DEL MAPA ----------
    def on_building_click(self, building_type, x, y):
        resultado = self.controller.construir_edificio(building_type, x, y)
        if "error" in resultado:
            messagebox.showerror("Error", resultado["error"])
        else:
            messagebox.showinfo("Éxito", "Edificio construido exitosamente")
            self.load_map_data()
            if hasattr(self.frames["MapView"], "actualizar_inventario"):
                self.frames["MapView"].actualizar_inventario()

    def on_cell_click(self, x, y):
        resultado = self.controller.explorar_celda(x, y)
        if "error" in resultado:
            messagebox.showerror("Error", resultado["error"])
        else:
            if hasattr(self.frames["MapView"], "update_cell"):
                self.frames["MapView"].update_cell(x, y, resultado)
            if hasattr(self.frames["MapView"], "actualizar_inventario"):
                self.frames["MapView"].actualizar_inventario()


    # ---------- UTILIDADES ----------
    def show_frame(self, page_name):
        self.frames[page_name].tkraise()
    
    def configure_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background="#2c3e50")
        style.configure("TLabel", background="#2c3e50", foreground="white")
        style.configure("TButton", padding=6)
        style.configure("Accent.TButton", background="#3498db", foreground="white")
        style.configure("Secondary.TButton", background="#95a5a6", foreground="white")
        style.configure("Success.TButton", background="#27ae60", foreground="white")
        style.configure("Danger.TButton", background="#e74c3c", foreground="white")

    def load_map_data(self):
        if self.controller.is_authenticated:
            mapa_data = self.controller.obtener_mapa_visible()
            usuario = self.controller.get_current_user()
            asentamiento = None
            if usuario:
                asentamiento = self.controller.model.obtener_asentamiento(usuario["usuario_id"])
            self.frames["MapView"].load_map(mapa_data, asentamiento)

    def show_error(self, message):
        messagebox.showerror("Error", message)
    
    def show_info(self, message):
        messagebox.showinfo("Información", message)


class ConexionView(tk.Frame):
    def __init__(self, parent, controller, on_conexion_exitosa):
        super().__init__(parent)
        self.controller = controller
        self.on_conexion_exitosa = on_conexion_exitosa
        self.socket_cliente = None
        self.hilo_recepcion = None

        # Crear interfaz
        self.crear_widgets()

    def verificar_usuario_autenticado(self) -> bool:
        """Verificar que hay un usuario autenticado antes de conectar"""
        usuario = self.controller.get_current_user()
        print(f"[CONEXION] Usuario actual: {usuario}")
        
        if not usuario or 'usuario_id' not in usuario:
            messagebox.showerror("Error", "No hay usuario autenticado. Por favor, inicie sesión primero.")
            return False
        return True
    
    def crear_widgets(self):
        """Crea la interfaz de conexión al servidor"""
        self.configure(bg="#2c3e50")
        
        # Marco principal
        main_frame = tk.Frame(self, bg="white", relief=tk.RAISED, bd=2)
        main_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=400, height=500)
        
        # Título
        title_label = tk.Label(
            main_frame, text="CONEXIÓN AL SERVIDOR", 
            font=("Arial", 16, "bold"), fg="#2c3e50", bg="white"
        )
        title_label.pack(pady=20)
        
        # Campos de conexión
        form_frame = tk.Frame(main_frame, bg="white", padx=20, pady=20)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        campos = [
            ("IP del Servidor:", "entry_ip", "localhost"),
            ("Puerto:", "entry_puerto", "5555"),
            ("Tu Nombre en Partida:", "entry_nombre", ""),
        ]
        
        for i, (label_text, attr_name, default) in enumerate(campos):
            tk.Label(form_frame, text=label_text, font=("Arial", 10), 
                    fg="#2c3e50", bg="white").grid(row=i, column=0, sticky="w", pady=10)
            
            entry = ttk.Entry(form_frame, width=20, font=("Arial", 10))
            entry.grid(row=i, column=1, padx=10, pady=10)
            entry.insert(0, default)
            setattr(self, attr_name, entry)
        
        # Botones
        button_frame = tk.Frame(form_frame, bg="white")
        button_frame.grid(row=3, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="Conectar", 
                  command=self.conectar_al_servidor, style="Accent.TButton").pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="Cancelar", 
                  command=self.cancelar_conexion, style="Secondary.TButton").pack(side=tk.LEFT, padx=10)
        
        # Estado
        self.estado_label = tk.Label(
            form_frame, text="Desconectado", font=("Arial", 10), 
            fg="#e74c3c", bg="white"
        )
        self.estado_label.grid(row=4, column=0, columnspan=2, pady=10)
        
        # Lista de partidas
        tk.Label(form_frame, text="Partidas Disponibles:", font=("Arial", 11, "bold"),
                fg="#2c3e50", bg="white").grid(row=5, column=0, columnspan=2, sticky="w", pady=(20, 5))
        
        self.lista_partidas = ttk.Treeview(form_frame, columns=("id", "nombre", "jugadores"), 
                                         show="headings", height=4)
        self.lista_partidas.heading("id", text="ID")
        self.lista_partidas.heading("nombre", text="Nombre")
        self.lista_partidas.heading("jugadores", text="Jugadores")
        self.lista_partidas.column("id", width=50)
        self.lista_partidas.column("nombre", width=150)
        self.lista_partidas.column("jugadores", width=80)
        self.lista_partidas.grid(row=6, column=0, columnspan=2, pady=5, sticky="ew")
        
        # Botones de partida
        partida_frame = tk.Frame(form_frame, bg="white")
        partida_frame.grid(row=7, column=0, columnspan=2, pady=10)
        
        ttk.Button(partida_frame, text="Crear Partida", 
                  command=self.crear_partida, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(partida_frame, text="Unirse a Partida", 
                  command=self.unirse_partida, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(partida_frame, text="Actualizar Lista", 
                  command=self.actualizar_partidas, width=15).pack(side=tk.LEFT, padx=5)
    
    def conectar_al_servidor(self):
        """Obtiene datos desde la UI y conecta al servidor"""
        try:
            host = self.entry_ip.get().strip()
            port = int(self.entry_puerto.get().strip())
            nombre_usuario = self.entry_nombre.get().strip()

            usuario = self.controller.get_current_user()
            if not usuario:
                messagebox.showerror("Error", "No hay usuario autenticado")
                return False

            usuario_id = usuario["usuario_id"]

            # Crear socket y conectar
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, 5555))

            # Enviar mensaje de conexión
            mensaje = {
                "tipo": "conexion",
                "usuario_id": usuario_id,
                "nombre_usuario": nombre_usuario
            }
            self.sock.send(json.dumps(mensaje).encode("utf-8"))

            respuesta = self.sock.recv(4096).decode("utf-8")
            data = json.loads(respuesta)

            if data.get("tipo") == "conexion_exitosa":
                messagebox.showinfo("Conexión", data.get("mensaje"))
                print(f"[CONEXION] Usuario {nombre_usuario} conectado al servidor en {host}:{port}")
                # Avisar al MainView que ya conectamos
                if self.on_conexion_exitosa:
                    self.on_conexion_exitosa()
                return True
            else:
                messagebox.showerror("Error", data.get("mensaje", "Error desconocido"))
                return False

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo conectar al servidor: {str(e)}")
            return False


    def recibir_mensajes(self):
        """Recibir mensajes del servidor"""
        while True:
            try:
                data = self.socket_cliente.recv(4096).decode('utf-8')
                if not data:
                    break
                mensaje = json.loads(data)
                self.procesar_mensaje(mensaje)
            except Exception as e:
                print(f"Error recibiendo mensajes: {e}")
                break

    
    def procesar_mensaje(self, mensaje):
        """Procesar mensaje recibido del servidor"""
        tipo = mensaje.get('tipo')
        
        if tipo == 'conexion_confirmada':
            print(f"Conexión confirmada: {mensaje.get('mensaje')}")
            
        elif tipo == 'partida_creada':
            messagebox.showinfo("Éxito", mensaje.get('mensaje'))
            
        elif tipo == 'unido_partida':
            messagebox.showinfo("Éxito", mensaje.get('mensaje'))
            # Aquí podrías cambiar a la vista del mapa de la partida
            
        elif tipo == 'partida_iniciada':
            messagebox.showinfo("Partida", "¡La partida ha comenzado!")
            # Iniciar la partida, cargar mapa, etc.
            
        elif tipo == 'error':
            messagebox.showerror("Error", mensaje.get('mensaje'))
    
    def crear_partida(self):
        """Crear una nueva partida"""
        if not self.socket_cliente:
            messagebox.showerror("Error", "Primero debe conectarse al servidor")
            return
        
        nombre_partida = simpledialog.askstring("Crear Partida", "Nombre de la partida:")
        if nombre_partida:
            mensaje = {
                'tipo': 'crear_partida',
                'nombre_partida': nombre_partida
            }
            self.socket_cliente.send(json.dumps(mensaje).encode('utf-8'))
    
    def unirse_partida(self):
        """Unirse a una partida seleccionada"""
        if not self.socket_cliente:
            messagebox.showerror("Error", "Primero debe conectarse al servidor")
            return
        
        seleccion = self.lista_partidas.selection()
        if not seleccion:
            messagebox.showerror("Error", "Seleccione una partida de la lista")
            return
        
        item = self.lista_partidas.item(seleccion[0])
        partida_id = item['values'][0]
        
        mensaje = {
            'tipo': 'unirse_partida',
            'partida_id': partida_id
        }
        self.socket_cliente.send(json.dumps(mensaje).encode('utf-8'))
    
    def actualizar_partidas(self):
        """Actualizar lista de partidas disponibles"""
        # Implementar solicitud de partidas al servidor
        pass
    
    def cancelar_conexion(self):
        """Cancelar conexión y volver"""
        if self.socket_cliente:
            try:
                self.socket_cliente.close()
            except:
                pass
        self.destroy()