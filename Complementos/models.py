from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Usuario(db.Model):
    __tablename__ = "Usuarios"
    usuario_id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_cifrada = db.Column(db.String(200), nullable=False)
    rol = db.Column(db.String(20), nullable=False)

class Cliente(db.Model):
    __tablename__ = "Clientes"
    cliente_id = db.Column(db.Integer, primary_key=True)
    nombre_completo = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(150))
    tipo_documento = db.Column(db.String(20))
    numero_documento = db.Column(db.LargeBinary)
    fecha_registro = db.Column(db.DateTime, default=datetime.now)

class Repartidor(db.Model):
    __tablename__ = 'Repartidores'
    repartidor_id = db.Column(db.Integer, primary_key=True)
    nombre_completo = db.Column(db.String(100))
    licencia_conducir = db.Column(db.LargeBinary) 
    contrasena = db.Column(db.LargeBinary)        
    telefono = db.Column(db.String(20))
    usuario = db.Column(db.String(50))
    estado = db.Column(db.String(20))


class Producto(db.Model):
    __tablename__ = "Productos"
    producto_id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.String(200))
    precio = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    imagen_url = db.Column(db.String(300))

class Pedido(db.Model):
    __tablename__ = "Pedidos"
    __table_args__ = {"implicit_returning": False} 
    pedido_id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("Clientes.cliente_id"))
    fecha_pedido = db.Column(db.DateTime, default=datetime.now)
    direccion_entrega = db.Column(db.String(150))
    estado = db.Column(db.String(20), default="Pendiente")
    total = db.Column(db.Numeric(10, 2))
    folio = db.Column(db.Integer)
    cliente = db.relationship("Cliente", backref="pedidos")

class DetallePedido(db.Model):
    __tablename__ = "Detalle_Pedidos"
    detalle_id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("Pedidos.pedido_id"))
    producto = db.Column(db.String(100))
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2))

class Entrega(db.Model):
    __tablename__ = "Entregas"
    __table_args__ = {"implicit_returning": False} 
    entrega_id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("Pedidos.pedido_id"))
    repartidor_id = db.Column(db.Integer, db.ForeignKey("Repartidores.repartidor_id")) 
    fecha_salida = db.Column(db.DateTime, default=datetime.now)
    fecha_entrega = db.Column(db.DateTime)
    estado = db.Column(db.String(20), default="En camino")
