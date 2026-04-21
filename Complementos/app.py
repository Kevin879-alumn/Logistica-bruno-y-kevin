from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, Usuario, Producto, Cliente, Pedido, DetallePedido, Entrega, Repartidor
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

import os
from cryptography.fernet import Fernet
CLAVE_MAESTRA = b'z29hX_v-m3q6X9WvS-ZpQ_Z0R1uY7b8X9c0V1w2Y3Z4=' 
cipher = Fernet(CLAVE_MAESTRA)

def asignar_pedido_automatico(nuevo_pedido_id):
    repartidores = Repartidor.query.all()
    if not repartidores: return
    rep_elegido = min(repartidores, key=lambda r: Entrega.query.filter_by(repartidor_id=r.repartidor_id).filter(Entrega.estado != 'Entregado').count())

    nueva_entrega = Entrega(
        pedido_id=nuevo_pedido_id,
        repartidor_id=rep_elegido.repartidor_id,
        fecha_salida=datetime.now(),
        estado="En camino"
    )
    pedido = Pedido.query.get(nuevo_pedido_id)
    if pedido:
        pedido.estado = "En camino"
        db.session.add(pedido)

    db.session.add(nueva_entrega)
    db.session.commit()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        usuario = Usuario.query.filter_by(email=email).first()

        if usuario and check_password_hash(usuario.password_cifrada, password):
            session["usuario"] = usuario.email
            session["rol"] = usuario.rol 
            
            if usuario.rol == "admin": 
                return redirect(url_for("dashboard"))
            else:
                return redirect(url_for("catalogo"))
        else:
            flash("Credenciales incorrectas")
            return redirect(url_for("index"))

    return render_template("login.html")

@app.route("/registro_cliente", methods=["GET", "POST"])
def registro_cliente():
    if request.method == "POST":
        nombre = request.form.get("nombre")
        email = request.form.get("email")
        telefono = request.form.get("telefono")
        direccion = request.form.get("direccion")
        password = request.form.get("password")

        existente = Cliente.query.filter_by(email=email).first()
        if existente:
            flash("Ese correo ya está registrado.")
            return redirect(url_for("registro_cliente"))

        nuevo_cliente = Cliente(
            nombre_completo=nombre if nombre else "Cliente sin nombre",
            email=email,
            telefono=telefono if telefono else "0000000000",
            direccion=direccion if direccion else "Sin dirección",
            tipo_documento="N/A",
            numero_documento=b"",
            fecha_registro=datetime.now()
        )
        db.session.add(nuevo_cliente)

        password_cifrada = generate_password_hash(password)
        nuevo_usuario = Usuario(email=email, password_cifrada=password_cifrada, rol="cliente")
        db.session.add(nuevo_usuario)

        db.session.commit()

        flash("Cliente registrado exitosamente, ahora puedes iniciar sesión.")
        return redirect(url_for("index"))

    return render_template("registro_cliente.html")

@app.route("/registro_empleado", methods=["GET", "POST"])
def registro_empleado():
    if "rol" not in session or session["rol"] != "admin":
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        rol = request.form.get("rol")

        password_hash_txt = generate_password_hash(password)
        nuevo_usuario = Usuario(email=email, password_cifrada=password_hash_txt, rol=rol)
        db.session.add(nuevo_usuario)

        if rol == "repartidor":
            licencia_auto = f"LIC-{os.urandom(3).hex().upper()}"
            licencia_binaria = cipher.encrypt(licencia_auto.encode())
            
            password_binaria = password_hash_txt.encode()

            nuevo_repartidor = Repartidor(
                nombre_completo=email.split('@')[0],
                licencia_conducir=licencia_binaria,
                usuario=email,
                contrasena=password_binaria,
                estado="Activo"
            )
            db.session.add(nuevo_repartidor)

        db.session.commit()
        flash("✅ Empleado registrado con licencia automática encriptada.")
        return redirect(url_for("dashboard"))

    return render_template("registro_empleado.html")


@app.route("/dashboard")
def dashboard():
    if "usuario" not in session or session.get("rol") != "admin":
        return redirect(url_for("index"))
    
    alertas_stock = Producto.query.filter(Producto.stock < 5).all()


    total_ventas = db.session.query(db.func.sum(Pedido.total)).scalar() or 0
    total_pedidos = Pedido.query.count()
    total_productos = Producto.query.count()

    return render_template("dashboard.html", 
                           usuario=session["usuario"], 
                           rol=session["rol"],
                           ventas=total_ventas,
                           pedidos=total_pedidos,
                           items=total_productos,
                           alertas=alertas_stock) 

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente")
    return redirect(url_for("index"))

@app.route("/catalogo")
def catalogo():
    if "usuario" in session and session.get("rol") == "repartidor":
        flash("Los repartidores no tienen acceso al catálogo de compras.")
        return redirect(url_for("dashboard_repartidor"))
    
    productos = Producto.query.all()
    return render_template("productos.html", productos=productos)

@app.route("/agregar_producto", methods=["GET", "POST"])
def agregar_producto():
    if "rol" not in session or session["rol"] != "admin":
        flash("Solo el administrador puede agregar productos.")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        nombre = request.form.get("nombre")
        descripcion = request.form.get("descripcion")
        precio = request.form.get("precio")
        stock = request.form.get("stock")
        imagen_url = request.form.get("imagen_url") 

        nuevo_producto = Producto(
            nombre=nombre,
            descripcion=descripcion,
            precio=precio,
            stock=stock,
            imagen_url=imagen_url
        )
        db.session.add(nuevo_producto)
        db.session.commit()

        flash("Producto agregado exitosamente.")
        return redirect(url_for("catalogo"))

    return render_template("agregar_producto.html")

@app.route("/agregar_carrito/<int:producto_id>", methods=["POST"])
def agregar_carrito(producto_id):
    if "carrito" not in session:
        session["carrito"] = []

    session["carrito"].append(producto_id)
    flash("Producto agregado al carrito")
    return redirect(url_for("catalogo"))


@app.route("/carrito")
def carrito():
    if "carrito" not in session or len(session["carrito"]) == 0:
        flash("Tu carrito está vacío")
        return redirect(url_for("catalogo"))

    productos = Producto.query.filter(Producto.producto_id.in_(session["carrito"])).all()
    total = sum([float(p.precio) for p in productos])
    return render_template("carrito.html", productos=productos, total=total)


@app.route("/eliminar_carrito/<int:producto_id>", methods=["POST"])
def eliminar_carrito(producto_id):
    if "carrito" in session and producto_id in session["carrito"]:
        session["carrito"].remove(producto_id)
        flash("Producto eliminado del carrito")
    return redirect(url_for("carrito"))

@app.route("/checkout", methods=["POST"])
def checkout():
    if "carrito" not in session or not session["carrito"]:
        return redirect(url_for("catalogo"))

    usr_email = session.get("usuario")
    cliente_actual = Cliente.query.filter_by(email=usr_email).first()

    if not cliente_actual:
        flash("Error: No se encontró tu perfil de cliente.")
        return redirect(url_for("catalogo"))

    try:

        total_p = sum([float(Producto.query.get(pid).precio) for pid in session["carrito"]])


        nuevo_p = Pedido(
            cliente_id=cliente_actual.cliente_id,
            fecha_pedido=datetime.now(),
            direccion_entrega=cliente_actual.direccion or "Sin dirección",
            estado="Pendiente",
            total=total_p
        )
        db.session.add(nuevo_p)
        db.session.commit() 

        pedido_db = Pedido.query.filter_by(cliente_id=cliente_actual.cliente_id).order_by(Pedido.pedido_id.desc()).first()


        for pid in session["carrito"]:
            prod = Producto.query.get(pid)
            if prod:
                prod.stock -= 1
                detalle = DetallePedido(
                    pedido_id=pedido_db.pedido_id,
                    producto=prod.nombre,
                    cantidad=1,
                    precio_unitario=prod.precio,
                    subtotal=prod.precio
                )
                db.session.add(detalle)

        db.session.commit()

        asignar_pedido_automatico(pedido_db.pedido_id) 

        session.pop("carrito", None)
        flash("✅ ¡Compra realizada con éxito! Un repartidor ha sido asignado a tu pedido.")
        return redirect(url_for("mis_pedidos"))

    except Exception as e:
        db.session.rollback()
        flash(f"ERROR: {str(e)}")
        return redirect(url_for("carrito"))


@app.route("/mis_pedidos")
def mis_pedidos():
    if "usuario" not in session:
        return redirect(url_for("index"))
    
    cliente = Cliente.query.filter_by(email=session["usuario"]).first()
    if not cliente:
        return render_template("mis_pedidos.html", pedidos=[])

    pedidos_db = Pedido.query.filter_by(cliente_id=cliente.cliente_id).order_by(Pedido.fecha_pedido.desc()).all()
    
    pedidos_con_foto = []
    for p in pedidos_db:

        primer_detalle = DetallePedido.query.filter_by(pedido_id=p.pedido_id).first()
        foto = "default.jpg"
        if primer_detalle:

            prod = Producto.query.filter_by(nombre=primer_detalle.producto).first()
            if prod:
                foto = prod.imagen_url
        
        pedidos_con_foto.append({'datos': p, 'foto_preview': foto})

    return render_template("mis_pedidos.html", pedidos=pedidos_con_foto)


@app.route("/cargar_productos_demo_con_imagenes")
def cargar_productos_demo_con_imagenes():

    Producto.query.delete()
    db.session.commit()

    productos_demo = [
        {"nombre": "Audífonos Pro", "precio": 899.99, "img": "audifonos.jpg"},
        {"nombre": "Bocina Bluetooth", "precio": 499.99, "img": "bocina.jpg"},
        {"nombre": "Cámara HD", "precio": 2999.99, "img": "camara.jpg"},
        {"nombre": "Cargador Portátil", "precio": 599.99, "img": "cargador.jpg"},
        {"nombre": "Lámpara LED", "precio": 349.99, "img": "lampara.jpg"},
        {"nombre": "Laptop Intel i5", "precio": 9999.99, "img": "laptop.jpg"},
        {"nombre": "Monitor 24''", "precio": 3999.99, "img": "monitor.jpg"},
        {"nombre": "Mouse Gamer RGB", "precio": 399.99, "img": "mouse.jpg"},
        {"nombre": "Consola Play", "precio": 12999.99, "img": "play.jpg"},
        {"nombre": "Silla Ergonómica", "precio": 2499.99, "img": "silla.jpg"},
        {"nombre": "Smartwatch", "precio": 1299.99, "img": "smartwatch.jpg"},
        {"nombre": "Tablet Android", "precio": 4999.99, "img": "tablet.jpg"},
        {"nombre": "Teclado Mecánico", "precio": 799.99, "img": "teclado.jpg"},
        {"nombre": "Smart TV 50''", "precio": 10999.99, "img": "tv.jpg"}
    ]

    for p in productos_demo:
        nuevo = Producto(
            nombre=p["nombre"],
            descripcion="Producto de alta calidad",
            precio=p["precio"],
            stock=10,
            imagen_url=p["img"] 
        )
        db.session.add(nuevo)

    db.session.commit()
    return "✅ Base de datos sincronizada con tu carpeta de imágenes. ¡Ve al catálogo!"

@app.route("/devoluciones")
def devoluciones():
    return render_template("devoluciones.html")

@app.route("/admin_pedidos")
def admin_pedidos():
    if "usuario" not in session or session["rol"] != "admin":
        return redirect(url_for("index"))

    pedidos_con_entrega = db.session.query(Pedido, Entrega).outerjoin(
        Entrega, Pedido.pedido_id == Entrega.pedido_id
    ).order_by(Pedido.fecha_pedido.desc()).all()
    
    repartidores = Repartidor.query.all()
    
    return render_template("admin_pedidos.html", 
                           pedidos=pedidos_con_entrega, 
                           repartidores=repartidores)





@app.route("/pedido/<int:pedido_id>")
def detalle_pedido(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    detalles_db = DetallePedido.query.filter_by(pedido_id=pedido_id).all()
    

    detalles_finales = []
    for d in detalles_db:
        prod = Producto.query.filter_by(nombre=d.producto).first()
        imagen = prod.imagen_url if prod else "default.jpg"
        detalles_finales.append({'info': d, 'imagen': imagen})
        
    return render_template("detalle_pedido.html", pedido=pedido, detalles=detalles_finales)

@app.route("/procesar_devolucion/<int:pedido_id>", methods=["POST"])
def procesar_devolucion(pedido_id):
    if "usuario" not in session:
        return redirect(url_for("index"))

    pedido = Pedido.query.get_or_404(pedido_id)
    
  
    pedido.estado = "Devolución iniciada"
    db.session.commit()

    flash(f"✅ Solicitud de devolución para el pedido #{pedido.folio if pedido.folio else pedido.pedido_id} enviada.")
    return redirect(url_for("mis_pedidos"))


@app.route("/dashboard_repartidor")
def dashboard_repartidor():

    repartidor = Repartidor.query.filter_by(usuario=session["usuario"]).first()
    
    if not repartidor:
        return "No tienes perfil de repartidor activo."


    mis_entregas = db.session.query(Pedido, Entrega).join(
        Entrega, Pedido.pedido_id == Entrega.pedido_id
    ).filter(Entrega.repartidor_id == repartidor.repartidor_id).all()
    
    return render_template("dashboard_repartidor.html", entregas=mis_entregas)




@app.route("/marcar_entregado/<int:pedido_id>", methods=["POST"])
def marcar_entregado(pedido_id):
    if "rol" not in session or session["rol"] != "repartidor":
        return redirect(url_for("index"))

    pedido = Pedido.query.get_or_404(pedido_id)
    entrega = Entrega.query.filter_by(pedido_id=pedido_id).first()

    if pedido and entrega:

        pedido.estado = "Entregado"
        entrega.estado = "Entregado"
        entrega.fecha_entrega = datetime.now()
        db.session.commit()
        flash(f"✅ Pedido #{pedido.pedido_id} entregado con éxito.")
    
    return redirect(url_for("dashboard_repartidor"))


@app.route("/asignar_repartidor/<int:pedido_id>", methods=["GET", "POST"])
def asignar_repartidor(pedido_id):
    if request.method == "GET":
        return redirect(url_for("admin_pedidos"))
        
    repartidor_id = request.form.get("repartidor_id")
    pedido = Pedido.query.get(pedido_id)
    
    if pedido and repartidor_id:
        try:
            pedido.estado = "En camino"
            entrega = Entrega.query.filter_by(pedido_id=pedido_id).first()
            
            if entrega:
                entrega.repartidor_id = int(repartidor_id)
                entrega.estado = "En ruta"
                entrega.fecha_salida = datetime.now()
            else:
                nueva_entrega = Entrega(
                    pedido_id=pedido_id,
                    repartidor_id=int(repartidor_id),
                    fecha_salida=datetime.now(),
                    estado="En ruta"
                )
                db.session.add(nueva_entrega)
            
            db.session.commit()
            flash("✅ Actualizado")
        except Exception:
            db.session.rollback()
            flash("❌ Error")
            
    return redirect(url_for("admin_pedidos"))


@app.route("/redistribuir_chamba")
def redistribuir_chamba():
    if session.get("rol") != "admin":
        return redirect(url_for("index"))

    entregas_activas = Entrega.query.filter(Entrega.estado != 'Entregado').all()
    for entrega in entregas_activas:
        id_ped = entrega.pedido_id
        db.session.delete(entrega)
        db.session.commit()
        asignar_pedido_automatico(id_ped)

    flash("📦 Chamba repartida equitativamente entre los que están conectados.")
    return redirect(url_for("admin_pedidos"))

@app.route("/actualizar_stock/<int:producto_id>", methods=["POST"])
def actualizar_stock(producto_id):
    if session.get("rol") == "admin":
        nuevo_valor = request.form.get("nuevo_stock")
        producto = Producto.query.get(producto_id)
        if producto:
            producto.stock = int(nuevo_valor)
            db.session.commit()
            flash("Stock actualizado")
    return redirect(url_for("catalogo"))





if __name__ == "__main__":
    app.run(debug=True)