-- =========================================
-- CREACIÓN DE BASE DE DATOS
-- =========================================
USE master;
GO
IF DB_ID('LogisticaDB') IS NOT NULL
BEGIN
    ALTER DATABASE LogisticaDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE LogisticaDB;
END
GO

CREATE DATABASE LogisticaDB;
GO
USE LogisticaDB;
GO

-- =========================================
-- TABLAS PRINCIPALES
-- =========================================


CREATE TABLE Clientes (
    cliente_id INT PRIMARY KEY IDENTITY(1,1),
    nombre_completo VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    telefono VARCHAR(20),
    direccion VARCHAR(150),
    tipo_documento VARCHAR(20),
    numero_documento VARBINARY(MAX),
    fecha_registro DATE DEFAULT GETDATE()
);

CREATE TABLE Repartidores (
    repartidor_id INT PRIMARY KEY IDENTITY(1,1),
    nombre_completo VARCHAR(100),
    licencia_conducir VARBINARY(MAX),
    telefono VARCHAR(20),
    usuario VARCHAR(50),
    contrasena VARBINARY(MAX),
    estado VARCHAR(20)
);

CREATE TABLE Vehiculos (
    vehiculo_id INT PRIMARY KEY IDENTITY(1,1),
    tipo VARCHAR(50),
    placa VARCHAR(20),
    capacidad DECIMAL(10,2),
    estado VARCHAR(20)
);

CREATE TABLE Productos (
    producto_id INT PRIMARY KEY IDENTITY(1,1),
    nombre VARCHAR(100),
    descripcion VARCHAR(200),
    precio DECIMAL(10,2),
    stock INT
);

CREATE TABLE Pedidos (
    pedido_id INT PRIMARY KEY IDENTITY(1,1),
    cliente_id INT FOREIGN KEY REFERENCES Clientes(cliente_id),
    fecha_pedido DATETIME DEFAULT GETDATE(),
    direccion_entrega VARCHAR(150),
    estado VARCHAR(20) DEFAULT 'Pendiente',
    total DECIMAL(10,2),
    folio INT
);

CREATE TABLE Detalle_Pedidos (
    detalle_id INT PRIMARY KEY IDENTITY(1,1),
    pedido_id INT FOREIGN KEY REFERENCES Pedidos(pedido_id),
    producto VARCHAR(100),
    cantidad INT,
    precio_unitario DECIMAL(10,2),
    subtotal DECIMAL(10,2)
);

CREATE TABLE Entregas (
    entrega_id INT PRIMARY KEY IDENTITY(1,1),
    pedido_id INT FOREIGN KEY REFERENCES Pedidos(pedido_id),
    repartidor_id INT FOREIGN KEY REFERENCES Repartidores(repartidor_id),
    vehiculo_id INT FOREIGN KEY REFERENCES Vehiculos(vehiculo_id),
    fecha_salida DATETIME,
    fecha_entrega DATETIME,
    estado VARCHAR(20),
    evidencia_entrega VARBINARY(MAX)
);

CREATE TABLE Pagos (
    pago_id INT PRIMARY KEY IDENTITY(1,1),
    pedido_id INT FOREIGN KEY REFERENCES Pedidos(pedido_id),
    fecha_pago DATE,
    metodo_pago VARCHAR(30),
    referencia_pago VARBINARY(MAX),
    monto DECIMAL(10,2)
);

-- =========================================
-- TABLAS DE AUDITORÍA
-- =========================================

SELECT * FROM Auditoria_Pedidos
CREATE TABLE Auditoria_Pedidos (
    auditoria_id INT PRIMARY KEY IDENTITY(1,1),
    pedido_id INT,
    accion VARCHAR(100),
    fecha DATETIME DEFAULT GETDATE(),
    usuario VARCHAR(100)
);

CREATE TABLE Auditoria_Entregas (
    auditoria_id INT PRIMARY KEY IDENTITY(1,1),
    entrega_id INT,
    accion VARCHAR(100),
    fecha DATETIME DEFAULT GETDATE(),
    usuario VARCHAR(100)
);

CREATE TABLE Auditoria_Pagos (
    auditoria_id INT PRIMARY KEY IDENTITY(1,1),
    pago_id INT,
    accion VARCHAR(100),
    fecha DATETIME DEFAULT GETDATE(),
    usuario VARCHAR(100)
);

-- =========================================
-- SECUENCIA PARA FOLIOS
-- =========================================
CREATE SEQUENCE Seq_FolioPedido
    START WITH 1000
    INCREMENT BY 1;
GO

-- Trigger para asignar folio automáticamente
CREATE TRIGGER trg_FolioPedido
ON Pedidos
AFTER INSERT
AS
BEGIN
    UPDATE Pedidos
    SET folio = NEXT VALUE FOR Seq_FolioPedido
    FROM Pedidos p
    INNER JOIN inserted i ON p.pedido_id = i.pedido_id;
END;
GO

-- =========================================
-- TRIGGERS DE AUDITORÍA Y ESTADO
-- =========================================
CREATE TRIGGER trg_AuditoriaPedidos
ON Pedidos
AFTER UPDATE
AS
BEGIN
    INSERT INTO Auditoria_Pedidos (pedido_id, accion, usuario)
    SELECT i.pedido_id, 'Cambio de estado a ' + i.estado, SYSTEM_USER
    FROM inserted i;
END;
GO

CREATE TRIGGER trg_AuditoriaEntregas
ON Entregas
AFTER UPDATE
AS
BEGIN
    INSERT INTO Auditoria_Entregas (entrega_id, accion, usuario)
    SELECT i.entrega_id, 'Cambio de estado a ' + i.estado, SYSTEM_USER
    FROM inserted i;
END;
GO

CREATE TRIGGER trg_AuditoriaPagos
ON Pagos
AFTER UPDATE
AS
BEGIN
    INSERT INTO Auditoria_Pagos (pago_id, accion, usuario)
    SELECT i.pago_id, 'Actualización de pago', SYSTEM_USER
    FROM inserted i;
END;
GO

CREATE TRIGGER trg_CambioEstadoPedido
ON Entregas
AFTER INSERT
AS
BEGIN
    UPDATE Pedidos
    SET estado = 'En ruta'
    FROM Pedidos p
    INNER JOIN inserted i ON p.pedido_id = i.pedido_id;
END;
GO

-- =========================================
-- PROCEDIMIENTOS ALMACENADOS
-- =========================================
CREATE PROCEDURE sp_RegistrarCliente
    @nombre VARCHAR(100),
    @email VARCHAR(100),
    @telefono VARCHAR(20),
    @direccion VARCHAR(150),
    @tipo_documento VARCHAR(20),
    @numero_documento VARBINARY(MAX)
AS
BEGIN
    INSERT INTO Clientes (nombre_completo, email, telefono, direccion, tipo_documento, numero_documento)
    VALUES (@nombre, @email, @telefono, @direccion, @tipo_documento, @numero_documento);
END;
GO

CREATE PROCEDURE sp_GenerarPedido
    @cliente_id INT,
    @direccion_entrega VARCHAR(150),
    @total DECIMAL(10,2)
AS
BEGIN
    INSERT INTO Pedidos (cliente_id, direccion_entrega, total)
    VALUES (@cliente_id, @direccion_entrega, @total);
END;
GO

CREATE PROCEDURE sp_AsignarRepartidor
    @pedido_id INT
AS
BEGIN
    DECLARE @repartidor_id INT, @vehiculo_id INT;
    SELECT TOP 1 @repartidor_id = repartidor_id FROM Repartidores WHERE estado = 'Activo';
    SELECT TOP 1 @vehiculo_id = vehiculo_id FROM Vehiculos WHERE estado = 'Disponible';

    INSERT INTO Entregas (pedido_id, repartidor_id, vehiculo_id, fecha_salida, estado)
    VALUES (@pedido_id, @repartidor_id, @vehiculo_id, GETDATE(), 'En tránsito');
END;
GO

CREATE PROCEDURE sp_ReporteEntregasPorZona
AS
BEGIN
    SELECT direccion_entrega, COUNT(*) AS total_entregas
    FROM Pedidos
    GROUP BY direccion_entrega;
END;
GO

-- =========================================
-- TRANSACCIÓN COMPLETA
-- =========================================
CREATE PROCEDURE sp_TransaccionPedidoCompleto
    @cliente_id INT,
    @direccion_entrega VARCHAR(150),
    @total DECIMAL(10,2),
    @metodo_pago VARCHAR(30),
    @monto DECIMAL(10,2)
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRY
        BEGIN TRANSACTION;

        DECLARE @pedido_id INT;
        INSERT INTO Pedidos (cliente_id, direccion_entrega, total, estado)
        VALUES (@cliente_id, @direccion_entrega, @total, 'Pendiente');
        SET @pedido_id = SCOPE_IDENTITY();

        DECLARE @repartidor_id INT, @vehiculo_id INT;
        SELECT TOP 1 @repartidor_id = repartidor_id FROM Repartidores WHERE estado = 'Activo';
        SELECT TOP 1 @vehiculo_id = vehiculo_id FROM Vehiculos WHERE estado = 'Disponible';

        IF @repartidor_id IS NULL OR @vehiculo_id IS NULL
        BEGIN
            RAISERROR('No hay repartidor o vehículo disponible', 16, 1);
        END

        INSERT INTO Entregas (pedido_id, repartidor_id, vehiculo_id, fecha_salida, estado)
        VALUES (@pedido_id, @repartidor_id, @vehiculo_id, GETDATE(), 'En tránsito');

        INSERT INTO Pagos (pedido_id, fecha_pago, metodo_pago, monto)
        VALUES (@pedido_id, GETDATE(), @metodo_pago, @monto);

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        PRINT 'Error en la transacción: ' + ERROR_MESSAGE();
    END CATCH
END;
GO


-- VISTAS AVANZADAS


-- Clasificación de clientes frecuentes con CASE
CREATE OR ALTER VIEW vw_ClientesFrecuentes AS
SELECT c.cliente_id, c.nombre_completo,
       CASE 
           WHEN COUNT(p.pedido_id) >= 10 THEN 'Frecuente'
           ELSE 'Ocasional'
       END AS tipo_cliente
FROM Clientes c
LEFT JOIN Pedidos p ON c.cliente_id = p.cliente_id
GROUP BY c.cliente_id, c.nombre_completo;
GO

-- Ranking de repartidores con más entregas
CREATE OR ALTER VIEW vw_RankingRepartidores AS
SELECT r.repartidor_id,
       r.nombre_completo,
       COUNT(e.entrega_id) AS total_entregas,
       RANK() OVER (ORDER BY COUNT(e.entrega_id) DESC) AS ranking
FROM Repartidores r
LEFT JOIN Entregas e ON r.repartidor_id = e.repartidor_id
GROUP BY r.repartidor_id, r.nombre_completo;
GO

-- Entregas por mes con PIVOT
CREATE OR ALTER VIEW vw_EntregasPorMes AS
SELECT *
FROM (
    SELECT MONTH(fecha_entrega) AS Mes, COUNT(entrega_id) AS Total
    FROM Entregas
    WHERE fecha_entrega IS NOT NULL
    GROUP BY MONTH(fecha_entrega)
) AS src
PIVOT (
    SUM(Total) FOR Mes IN ([1],[2],[3],[4],[5],[6],[7],[8],[9],[10],[11],[12])
) AS pvt;
GO

-- Vista con JOINs completos: detalle de pedidos
CREATE OR ALTER VIEW vw_PedidosDetalleCompleto AS
SELECT c.nombre_completo AS Cliente,
       p.pedido_id,
       p.folio,
       p.fecha_pedido,
       p.total,
       e.estado AS EstadoEntrega,
       pg.monto AS MontoPago,
       r.nombre_completo AS Repartidor,
       v.tipo AS Vehiculo
FROM Pedidos p
INNER JOIN Clientes c ON p.cliente_id = c.cliente_id
LEFT JOIN Entregas e ON p.pedido_id = e.pedido_id
LEFT JOIN Repartidores r ON e.repartidor_id = r.repartidor_id
LEFT JOIN Vehiculos v ON e.vehiculo_id = v.vehiculo_id
LEFT JOIN Pagos pg ON p.pedido_id = pg.pedido_id;
GO

ALTER TABLE Productos
ADD imagen_url NVARCHAR(300);

DROP TABLE IF EXISTS Productos;
GO

CREATE TABLE Productos (
    producto_id INT PRIMARY KEY IDENTITY(1,1),
    nombre VARCHAR(100) NOT NULL,
    descripcion VARCHAR(200),
    precio DECIMAL(10,2) NOT NULL,
    stock INT NOT NULL,
    imagen_url NVARCHAR(300) 
);
GO

-- Verificación final
SELECT nombre, imagen_url FROM Productos;
ALTER TABLE Pedidos ADD repartidor_id INT;

INSERT INTO Repartidores (nombre_completo, telefono, usuario, estado)
VALUES ('Repartidor de Prueba', '5512345678', 'test_rep', 'Activo');

-- si el correo existe en las dos tablas y si tienen el mismo ID
SELECT 
    U.usuario_id AS ID_Usuario, 
    R.repartidor_id AS ID_Repartidor, 
    U.email, 
    U.rol
FROM Usuarios U
INNER JOIN Repartidores R ON U.usuario_id = R.repartidor_id
WHERE U.rol = 'repartidor';

-- Revisa si hay pedidos sin cliente real
SELECT pedido_id, cliente_id FROM Pedidos 
WHERE cliente_id NOT IN (SELECT cliente_id FROM Clientes);

UPDATE Pedidos SET cliente_id = 1 
WHERE cliente_id NOT IN (SELECT cliente_id FROM Clientes);


-- Esto te dirá qué disparadores tienes activos
SELECT name, event_manipulation, action_statement
FROM information_schema.triggers
WHERE event_object_table = 'Pedidos' OR event_object_table = 'Entregas';


-- Borramos el trigger que cambia el estado automáticamente
DROP TRIGGER IF EXISTS trg_CambioEstadoPedido;
GO

DROP TRIGGER IF EXISTS trg_CambioEstadoPedido;
GO

-- Esto pone todos tus pedidos actuales en 'En camino' para que puedas probar el botón
UPDATE Pedidos SET estado = 'En camino';
UPDATE Entregas SET estado = 'En camino';

-- Inserta todos los productos con sus imágenes locales
INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Audífonos inalámbricos', 'Audio premium sin cables', 899.99, 15, 'audifonos.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Bocina Bluetooth portátil', 'Sonido potente y portátil', 499.99, 20, 'bocina.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Cámara digital HD', 'Captura fotos y videos en alta definición', 2999.99, 8, 'camara.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Cargador portátil 10000mAh', 'Carga rápida para tus dispositivos', 599.99, 25, 'cargador.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Lámpara LED de escritorio', 'Iluminación eficiente y moderna', 349.99, 30, 'lampara.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Laptop 14\" Intel i5', 'Rendimiento confiable para trabajo y estudio', 9999.99, 5, 'laptop.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Monitor Full HD 24\"', 'Pantalla nítida para trabajo y entretenimiento', 3999.99, 12, 'monitor.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Mouse gamer RGB', 'Precisión y estilo para gamers', 399.99, 20, 'mouse.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Consola PlayStation', 'Diversión asegurada con la última generación', 12999.99, 7, 'play.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Silla ergonómica', 'Comodidad para largas jornadas', 2499.99, 10, 'silla.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Smartwatch deportivo', 'Monitor de actividad y salud', 1299.99, 10, 'smartwatch.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Tablet Android 10\"', 'Portabilidad y rendimiento en tus manos', 4999.99, 15, 'tablet.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Teclado mecánico', 'Precisión y durabilidad para escribir o jugar', 799.99, 18, 'teclado.jpg');

INSERT INTO Productos (nombre, descripcion, precio, stock, imagen_url)
VALUES ('Televisión Smart TV 50\"', 'Entretenimiento en gran pantalla', 10999.99, 6, 'tv.jpg');

-- Actualización masiva de rutas de imagen
UPDATE Productos SET imagen_url = 'audifonos.jpg'   WHERE nombre LIKE '%Audífonos%';
UPDATE Productos SET imagen_url = 'bocina.jpg'      WHERE nombre LIKE '%Bocina%';
UPDATE Productos SET imagen_url = 'camara.jpg'      WHERE nombre LIKE '%Cámara%';
UPDATE Productos SET imagen_url = 'cargador.jpg'    WHERE nombre LIKE '%Cargador%';
UPDATE Productos SET imagen_url = 'lampara.jpg'     WHERE nombre LIKE '%Lámpara%';
UPDATE Productos SET imagen_url = 'laptop.jpg'      WHERE nombre LIKE '%Laptop%';
UPDATE Productos SET imagen_url = 'monitor.jpg'     WHERE nombre LIKE '%Monitor%';
UPDATE Productos SET imagen_url = 'mouse.jpg'       WHERE nombre LIKE '%Mouse%';
UPDATE Productos SET imagen_url = 'play.jpg'        WHERE nombre LIKE '%Consola%' OR nombre LIKE '%PlayStation%';
UPDATE Productos SET imagen_url = 'silla.jpg'       WHERE nombre LIKE '%Silla%';
UPDATE Productos SET imagen_url = 'smartwatch.jpg'  WHERE nombre LIKE '%Smartwatch%';
UPDATE Productos SET imagen_url = 'tablet.jpg'      WHERE nombre LIKE '%Tablet%';
UPDATE Productos SET imagen_url = 'teclado.jpg'     WHERE nombre LIKE '%Teclado%';
UPDATE Productos SET imagen_url = 'tv.jpg'          WHERE nombre LIKE '%Televisión%' OR nombre LIKE '%TV%';

USE LogisticaDB;
SELECT * FROM Usuarios;
SELECT * FROM Clientes;
select * from Pedidos
select * from Repartidores
select *from 
        
select * from Repartidores
DELETE FROM Detalle_Pedidos;
DELETE FROM Pedidos;
DELETE FROM Clientes;
DELETE FROM Usuarios;

DROP TRIGGER IF EXISTS trg_CambioEstadoPedido;
GO

DROP TRIGGER IF EXISTS trg_CambioEstadoPedido;
GO
-----------------------------------repatrir/pedido-------------------------------------------------
SELECT P.pedido_id, P.estado, E.repartidor_id, R.nombre_completo
FROM Pedidos P
JOIN Entregas E ON P.pedido_id = E.pedido_id
JOIN Repartidores R ON E.repartidor_id = R.repartidor_id;

---------------------------contrasenas encirptadas-------------------------------------------
SELECT email, password_cifrada FROM Usuarios;

SELECT nombre_completo, licencia_conducir, contrasena FROM Repartidores;
