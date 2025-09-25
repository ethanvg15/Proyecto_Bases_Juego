--scrip para manejas la base de datos del juego
create table registrar_usuarios(
usuario_id serial primary key,
nombre_usuario varchar(50) not null unique,
correo varchar(75) not null unique,
contrasena varchar(50) not null unique
);

create table autenticar_usuarios(
autenticador_id serial primary key,
usuario_id int not null references registrar_usuarios(usuario_id),
nombre varchar(50) not null ,
contrasena varchar(75) not null
);

create table partidas(
partida_id serial primary key,
nombre_partida varchar(100) not null,
anfitrion_id int not null references registrar_usuarios(usuario_id) on delete cascade,
estado varchar(20) default 'espera' check(estado in ('espera','en_progreso','finalizada')),
max_jugadores int default 2 check(max_jugadores between 2 and 10),
fecha_creacion timestamp default current_timestamp,
fecha_inicio timestamp null,
duracion int default 15 check(duracion between 1 and 15)
);


create index idx_partidas_estado on partidas(estado);
create index idx_partidas_anfitrion on partidas(anfitrion_id);
create index idx_partidas_fecha_creacion on partidas(fecha_creacion);

ALTER TABLE partidas ADD COLUMN IF NOT EXISTS ip_servidor varchar(25);
ALTER TABLE partidas ADD COLUMN IF NOT EXISTS puerto_servidor int;

create table civilizaciones (
civilizacion_id serial primary key,
nombre varchar(50) unique not null,
etiqueta varchar(50) unique not null,
descripcion text,
ventaja text
);

CREATE TABLE sesiones_jugadores(
sesion_id serial PRIMARY KEY,
usuario_id INTEGER REFERENCES registrar_usuarios(usuario_id),
partida_id INTEGER REFERENCES partidas(partida_id),
direccion_ip VARCHAR(15),
puerto INTEGER,
fecha_conexion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
estado VARCHAR(20) DEFAULT 'conectado' CHECK (estado IN ('conectado', 'desconectado', 'en_partida'))
);

create table jugadores_partida(
jugando_id serial primary key,
partida_id int not null references partidas(partida_id) on delete cascade,
usuario_id int not null references registrar_usuarios(usuario_id) on delete cascade,
civilizacion_id int not null  references civilizaciones(civilizacion_id), 
puntuacion int default 1,
estado varchar(20) default 'activo' check(estado in('activo','inactivo','eliminado')),
unique(partida_id, usuario_id) -- solo puede partcipar una vez el usuario por partida en caso de ser eliminado
);

CREATE TABLE usuario_civilizaciones (
usuario_civilizacion_id SERIAL PRIMARY KEY,
usuario_id INT REFERENCES registrar_usuarios(usuario_id),
civilizacion_id INT REFERENCES civilizaciones(civilizacion_id),
fecha_asignacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
UNIQUE(usuario_id, civilizacion_id)
);

create table mapas_globales(
mapa_id serial primary key,
coord_x int not null default 50,
coord_y int not null default 50,
semilla int not null,
fecha_creacion timestamp default current_timestamp
);

create  table celdas_gloables(
celda_id SERIAL PRIMARY KEY,
mapa_id INTEGER REFERENCES mapas_globales(mapa_id),
coord_x INTEGER NOT NULL,
coord_y INTEGER NOT NULL,
tipo_terreno VARCHAR(20) NOT NULL DEFAULT 'tierra',
tipo_obstaculo VARCHAR(20),
recurso_disponible VARCHAR(20),
cantidad_recurso INTEGER DEFAULT 0,
duracion_recurso INTEGER DEFAULT 0,
visible_para JSONB DEFAULT '[]',
reclamada BOOLEAN DEFAULT FALSE,
usuario_propietario INTEGER REFERENCES registrar_usuarios(usuario_id),
civilizacion_descubridor INTEGER REFERENCES civilizaciones(civilizacion_id),
UNIQUE(mapa_id, coord_x, coord_y)
);
alter table celdas_globales rename column tipo_obstaculo to obstaculo;
alter table celdas_gloables rename to celdas_globales;
-- Índices para tablas existentes
CREATE INDEX idx_celdas_gloables_mapa_coords ON celdas_gloables(mapa_id, coord_x, coord_y);
CREATE INDEX idx_celdas_gloables_propietario ON celdas_gloables(usuario_propietario);
CREATE INDEX idx_celdas_gloables_reclamada ON celdas_gloables(reclamada) WHERE reclamada = TRUE;

create table tipos_obstaculos(
osbtaculo_id serial primary key,
mombre varchar(20) not null unique,
recurso_asociado varchar(20),
probabilidad_aparicion decimal(3,2) default  0.33
);
alter table tipos_obstaculos rename column mombre to nombre;
-- Agregar índice para búsquedas por obstáculo
CREATE INDEX idx_celdas_obstaculo ON celdas_gloables(obstaculo);


ALTER TABLE tipos_obstaculos ADD COLUMN emoji VARCHAR(10);
UPDATE tipos_obstaculos SET emoji = '🗿' WHERE nombre = 'escombros';
UPDATE tipos_obstaculos SET emoji = '🌳' WHERE nombre = 'arboles';
UPDATE tipos_obstaculos SET emoji = '⛏️' WHERE nombre = 'minas';
UPDATE tipos_obstaculos SET emoji = '🏛️' WHERE nombre = 'ruinas';

create table obstaculos_config(
id serial primary key,
tipo varchar(25) unique not null,
recurso varchar(30) not null,
base_cantidad int not null default 100,
desviacion_pct int not null
);


create table esencia_botellas(
botella_id serial primary key, 
mapa_id int not null references mapas_globales(mapa_id) on delete cascade,
celda_id int not null unique references celdas_globales(celda_id) on delete cascade,
cantidad int not null default 50,
consumida boolean not null default false
);

--municipalidades
CREATE TABLE usuario_mapas (
    usuario_mapas_id SERIAL PRIMARY KEY,
    usuario_id INTEGER REFERENCES registrar_usuarios(usuario_id),
    mapa_id INTEGER REFERENCES mapas_globales(mapa_id),
    fecha_asignacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(usuario_id, mapa_id)
);
ALTER TABLE usuario_mapas 
ADD COLUMN IF NOT EXISTS asentamiento_id INT REFERENCES asentamientos(asentamiento_id),
ADD COLUMN IF NOT EXISTS progreso JSONB DEFAULT '{}'::jsonb,
ADD COLUMN IF NOT EXISTS fecha_ultima_partida TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

CREATE INDEX idx_usuario_mapas_usuario ON usuario_mapas(usuario_id);
CREATE INDEX idx_usuario_mapas_mapa ON usuario_mapas(mapa_id);

create table asentamientos(
asentamiento_id SERIAL primary key,
usuario_id int unique references  registrar_usuarios(usuario_id),
celda_id int unique references  celdas_gloables(celda_id),
civilizacion_id int references civilizaciones(civilizacion_id),
nombre varchar(50) default 'Asentamiento Principal',
nivel_ayuntamiento int default 1,
defensa_base int default 100
);

CREATE INDEX idx_asentamientos_usuario ON asentamientos(usuario_id);
CREATE INDEX idx_asentamientos_celda ON asentamientos(celda_id);

create table inventario(
inventario_id serial primary key,
asentamiento_id int references asentamientos(asentamiento_id),
recurso varchar(50) not null,
cantidad int not null default 0
);
alter table inventario add column usuario_id int references registrar_usuarios(usuario_id);
CREATE INDEX idx_inventario_asentamiento ON inventario(asentamiento_id);
CREATE INDEX idx_inventario_recurso ON inventario(asentamiento_id, recurso);


-- Tabla de zonas del mapa
CREATE TABLE zonas (
    zona_id SERIAL PRIMARY KEY,
    mapa_id INT NOT NULL REFERENCES mapas_globales(mapa_id),
    propietario_id INT REFERENCES registrar_usuarios(usuario_id),
    estado VARCHAR(20) DEFAULT 'libre' CHECK(estado IN ('libre', 'reclamada')),
    fecha_reclamacion TIMESTAMP
);

-- Relación entre celdas y zonas
CREATE TABLE zona_celdas (
    zona_celda_id SERIAL PRIMARY KEY,
    zona_id INT REFERENCES zonas(zona_id) ON DELETE CASCADE,
    celda_id INT REFERENCES celdas_gloables(celda_id) ON DELETE CASCADE,
    visitada BOOLEAN DEFAULT FALSE,
    recurso_recolectado BOOLEAN DEFAULT FALSE,
    UNIQUE(zona_id, celda_id)
);

-- Índices para consultas rápidas
CREATE INDEX idx_zonas_propietario ON zonas(propietario_id);
CREATE INDEX idx_zonas_estado ON zonas(estado);
CREATE INDEX idx_zona_celdas_zona ON zona_celdas(zona_id);

-- Exploración de celdas
CREATE TABLE exploracion (
    usuario_id INT REFERENCES registrar_usuarios(usuario_id),
    celda_id INT REFERENCES celdas_gloables(celda_id),
    visitada BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (usuario_id, celda_id)
);

-- Recursos recolectados
CREATE TABLE recursos_recolectados (
    usuario_id INT REFERENCES registrar_usuarios(usuario_id),
    celda_id INT REFERENCES celdas_globales (celda_id),
    recurso VARCHAR(50),
    cantidad INT DEFAULT 0,
    PRIMARY KEY (usuario_id, celda_id, recurso)
);

-- Catálogo de tipos de edificio
CREATE TABLE tipos_edificio (
    tipo_id SERIAL PRIMARY KEY,
    nombre VARCHAR(50) UNIQUE NOT NULL
);

-- Configuración por nivel
CREATE TABLE niveles_edificio (
    tipo_id INT REFERENCES tipos_edificio(tipo_id) ON DELETE CASCADE,
    nivel INT NOT NULL,
    costo_madera INT DEFAULT 0,
    costo_piedra INT DEFAULT 0,
    costo_metal INT DEFAULT 0,
    costo_esencia INT DEFAULT 0,
    beneficio JSONB NOT NULL,
    PRIMARY KEY (tipo_id, nivel)
);

-- Instancias construidas
CREATE TABLE edificios (
    edificio_id SERIAL PRIMARY KEY,
    asentamiento_id INT REFERENCES asentamientos(asentamiento_id) ON DELETE CASCADE,
    tipo_id INT REFERENCES tipos_edificio(tipo_id),
    nivel INT NOT NULL DEFAULT 1,
    celda_principal INT REFERENCES celdas_globales(celda_id),
    celda_extra INT REFERENCES celdas_globales(celda_id), -- segunda celda que ocupa
    fecha_construccion TIMESTAMP DEFAULT NOW()
);


ALTER TABLE zona_celdas
    DROP CONSTRAINT zona_celdas_celda_id_fkey,
    ADD CONSTRAINT zona_celdas_celda_id_fkey
        FOREIGN KEY (celda_id) REFERENCES celdas_globales(celda_id) ON DELETE CASCADE;

ALTER TABLE exploracion
    DROP CONSTRAINT exploracion_celda_id_fkey,
    ADD CONSTRAINT exploracion_celda_id_fkey
        FOREIGN KEY (celda_id) REFERENCES celdas_globales(celda_id);

ALTER TABLE recursos_recolectados
    DROP CONSTRAINT recursos_recolectados_celda_id_fkey,
    ADD CONSTRAINT recursos_recolectados_celda_id_fkey
        FOREIGN KEY (celda_id) REFERENCES celdas_globales(celda_id);
ALTER TABLE zonas DROP CONSTRAINT zonas_estado_check;

ALTER TABLE zonas
    ADD CONSTRAINT zonas_estado_check
    CHECK (estado IN ('libre', 'en_exploracion', 'reclamable', 'reclamada'));
ALTER TABLE zona_celdas DROP COLUMN IF EXISTS visitada;
ALTER TABLE zona_celdas DROP COLUMN IF EXISTS recurso_recolectado;


CREATE INDEX idx_cosechas_usuario ON cosechas_activas(usuario_id);
CREATE INDEX idx_cosechas_celda ON cosechas_activas(celda_id);
CREATE INDEX idx_cosechas_estado ON cosechas_activas(estado);
-- Insertar civilizaciones
INSERT INTO civilizaciones (nombre, etiqueta, descripcion, ventaja) VALUES
('Forjadores de Acero', 'Forjadores', 'Maestros de la metalurgia', 'Edificios 10% menos piedra/metal'),
('Ermitaños del Bosque', 'Ermitaños', 'Guardianes de la naturaleza', '10% más recursos de madera'),
('Hermandad de la Sombra', 'Hermandad', 'Maestros del sigilo', '15% probabilidad no detección'),
('Arcanos', 'Arcanos', 'Estudiosos de la magia', '10% extra esencia mágica en ruinas');
-- Insertar los obstáculos básicos
INSERT INTO tipos_obstaculos (nombre, recurso_asociado, probabilidad_aparicion) VALUES
('escombros', 'piedra', 0.33),
('arboles', 'madera', 0.33),
('minas', 'metal', 0.33),
('ruinas', 'esencia_magica', 0.01); 
--Insert de los obtaculos
insert into obstaculos_config (tipo, recurso, base_cantidad, desviacion_pct)
values
  ('escombros', 'piedra', 100, 25)
on conflict (tipo) do update set recurso=EXCLUDED.recurso, base_cantidad=EXCLUDED.base_cantidad, desviacion_pct=EXCLUDED.desviacion_pct;

insert into obstaculos_config (tipo, recurso, base_cantidad, desviacion_pct)
values
  ('ruinas', 'piedra', 100, 25)
on conflict (tipo) do update set recurso=EXCLUDED.recurso, base_cantidad=EXCLUDED.base_cantidad, desviacion_pct=EXCLUDED.desviacion_pct;

insert into obstaculos_config (tipo, recurso, base_cantidad, desviacion_pct)
values
  ('arboles', 'madera', 100, 50)
on conflict (tipo) do update set recurso=EXCLUDED.recurso, base_cantidad=EXCLUDED.base_cantidad, desviacion_pct=EXCLUDED.desviacion_pct;

insert into obstaculos_config (tipo, recurso, base_cantidad, desviacion_pct)
values
  ('minas', 'metal', 100, 75)
on conflict (tipo) do update set recurso=EXCLUDED.recurso, base_cantidad=EXCLUDED.base_cantidad, desviacion_pct=EXCLUDED.desviacion_pct;

-- ==============================
-- 1. Catálogo de tipos de edificio
-- ==============================
INSERT INTO tipos_edificio (nombre) VALUES
('Ayuntamiento'),
('Taller de Trampa'),
('Torre de Vigilancia'),
('Aserradero'),
('Cantera'),
('Mina')
ON CONFLICT (nombre) DO NOTHING;

-- ==============================
-- 2. Configuración por niveles
-- ==============================

-- ⚔ Ayuntamiento
INSERT INTO niveles_edificio (tipo_id, nivel, costo_madera, costo_piedra, costo_metal, costo_esencia, beneficio)
VALUES
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Ayuntamiento'), 1, 0, 0, 0, 0,
 '{"defensa_base":100,"max_edificios":2}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Ayuntamiento'), 2, 0, 100, 0, 100,
 '{"defensa_base":200,"max_edificios":4}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Ayuntamiento'), 3, 200, 250, 50, 200,
 '{"defensa_base":350,"max_edificios":6}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Ayuntamiento'), 4, 500, 500, 150, 300,
 '{"defensa_base":600,"max_edificios":8}'::jsonb);

-- ⚔ Taller de Trampa
INSERT INTO niveles_edificio (tipo_id, nivel, costo_madera, costo_piedra, costo_metal, costo_esencia, beneficio)
VALUES
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Taller de Trampa'), 1, 75, 50, 0, 0,
 '{"limite_trampas":5,"ataque_penalizacion":5}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Taller de Trampa'), 2, 150, 100, 25, 10,
 '{"limite_trampas":6,"ataque_penalizacion":10}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Taller de Trampa'), 3, 300, 200, 50, 20,
 '{"limite_trampas":7,"ataque_penalizacion":15}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Taller de Trampa'), 4, 500, 350, 100, 50,
 '{"limite_trampas":8,"ataque_penalizacion":20}'::jsonb);

-- ⚔ Torre de Vigilancia
INSERT INTO niveles_edificio (tipo_id, nivel, costo_madera, costo_piedra, costo_metal, costo_esencia, beneficio)
VALUES
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Torre de Vigilancia'), 1, 100, 50, 0, 0,
 '{"radio_det":5,"bonus_defensa":10}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Torre de Vigilancia'), 2, 200, 100, 25, 20,
 '{"radio_det":7,"bonus_defensa":10}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Torre de Vigilancia'), 3, 400, 200, 50, 40,
 '{"radio_det":9,"bonus_defensa":10}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Torre de Vigilancia'), 4, 700, 350, 100, 60,
 '{"radio_det":12,"bonus_defensa":10}'::jsonb);

-- ⚔ Aserradero
INSERT INTO niveles_edificio (tipo_id, nivel, costo_madera, costo_piedra, costo_metal, costo_esencia, beneficio)
VALUES
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Aserradero'), 1, 100, 50, 0, 0,
 '{"vel_recoleccion":5,"recurso":"madera"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Aserradero'), 2, 200, 100, 25, 0,
 '{"vel_recoleccion":10,"recurso":"madera"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Aserradero'), 3, 400, 200, 50, 0,
 '{"vel_recoleccion":20,"recurso":"madera"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Aserradero'), 4, 700, 350, 100, 0,
 '{"vel_recoleccion":30,"recurso":"madera"}'::jsonb);

-- ⚔ Cantera
INSERT INTO niveles_edificio (tipo_id, nivel, costo_madera, costo_piedra, costo_metal, costo_esencia, beneficio)
VALUES
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Cantera'), 1, 100, 50, 0, 0,
 '{"vel_recoleccion":5,"recurso":"piedra"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Cantera'), 2, 200, 100, 25, 0,
 '{"vel_recoleccion":10,"recurso":"piedra"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Cantera'), 3, 400, 200, 50, 0,
 '{"vel_recoleccion":20,"recurso":"piedra"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Cantera'), 4, 700, 350, 100, 0,
 '{"vel_recoleccion":30,"recurso":"piedra"}'::jsonb);

-- ⚔ Mina
INSERT INTO niveles_edificio (tipo_id, nivel, costo_madera, costo_piedra, costo_metal, costo_esencia, beneficio)
VALUES
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Mina'), 1, 100, 50, 0, 0,
 '{"vel_recoleccion":5,"recurso":"metal"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Mina'), 2, 200, 100, 25, 0,
 '{"vel_recoleccion":10,"recurso":"metal"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Mina'), 3, 400, 200, 50, 0,
 '{"vel_recoleccion":20,"recurso":"metal"}'::jsonb),
((SELECT tipo_id FROM tipos_edificio WHERE nombre='Mina'), 4, 700, 350, 100, 0,
 '{"vel_recoleccion":30,"recurso":"metal"}'::jsonb);


select * from registrar_usuarios ru   ;
select * from autenticar_usuarios au ;
select * from asentamientos a   ;
select * from civilizaciones c ; 
select * from tipos_obstaculos  c ;
select * from inventario i ;
select * from sesiones_jugadores sj ;
select * from partidas;
select * from mapas_globales mg ;
select * from usuario_mapas um ;
select * from usuario_civilizaciones uc ;
select * from inventario i ;
select * from celdas_globales cg ;
select * from zonas;
select * from zona_celdas;
select * from exploracion e ;
select * from recursos_recolectados rr ;
select * from edificios;
