select * from mapas_globales;
select * from celdas_gloables;
select * from asentamientos;
select * from edificios;
select * from inventario;
-- Verificar todas las tablas en la base de datos
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public' AND table_type = 'BASE TABLE';

-- Verificar si la tabla existe en cualquier schema
SELECT table_schema, table_name FROM information_schema.tables 
WHERE table_name = 'registrar_usuarios';
--eliminar una tabla sin comtemplar posibles datos 

-- Verificar los usuarios registrados
SELECT * FROM registrar_usuarios;
SELECT * FROM partidas p ;
select * from tipos_obstaculos; 
TRUNCATE TABLE mapas_globales, celdas_gloables RESTART IDENTITY CASCADE;

-- TRUNCATE en orden inverso de dependencias (de hijas a padres)
TRUNCATE TABLE 
    inventario,
    edificios,
    asentamientos,
    celdas_globales,
    mapas_globales,
    autenticar_usuarios,
    registrar_usuarios,
    civilizaciones,
    tipos_obstaculos,
    usuario_mapas,
    sesiones_jugadores,
    zonas,
    zona_celdas,
    exploracion,
    recursos_recolectados,
    obstaculos_config,
    esencia_botellas,
    edificios,
    tipos_edificio,
    niveles_edificio
RESTART IDENTITY CASCADE;

select * from civilizaciones c ;