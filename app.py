from flask import Flask, request, jsonify
from pymongo import MongoClient
import uuid

app = Flask(__name__)

MONGO_IP = "localhost"
cliente  = MongoClient(f"mongodb://{MONGO_IP}:27017/")
db       = cliente["VeloxSeguros"]

coleccion_clientes  = db["clientes"]
coleccion_vehiculos = db["Vehiculo"]
coleccion_polizas   = db["Poliza"]
coleccion_pagos     = db["Pagos"]


# ==========================================
# CLIENTES — POST  /Clientes
# ==========================================
@app.route("/Clientes", methods=["POST"])
def registrar_usuario():
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400

    email = datos.get("Email", "")
    if "@" not in email or "." not in email:
        return jsonify({"mensaje": "Email invalido"}), 400

    if coleccion_clientes.find_one({"Email": email}):
        return jsonify({"mensaje": "Ya existe una cuenta con ese email"}), 409

    id_cliente = "CLI-" + str(uuid.uuid4())[:8].upper()
    usuario = {
        "_idClientes": id_cliente,
        "Nombre":      datos.get("Nombre", ""),
        "Telefono":    datos.get("Telefono", ""),
        "Email":       email,
        "Direccion":   datos.get("Direccion", [])
    }
    coleccion_clientes.insert_one(usuario)
    return jsonify({"mensaje": "Cliente registrado", "_idClientes": id_cliente}), 201


# ==========================================
# LOGIN — POST  /Clientes/Login
# ==========================================
@app.route("/Clientes/Login", methods=["POST"])
def login_usuario():
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400

    usuario = coleccion_clientes.find_one({
        "Email":    datos.get("Email", ""),
        "Telefono": datos.get("Telefono", "")
    })
    if usuario:
        return jsonify({
            "mensaje":     "Login exitoso",
            "_idClientes": usuario["_idClientes"],
            "Nombre":      usuario["Nombre"]
        })
    return jsonify({"mensaje": "Email o telefono incorrectos"}), 401


# ==========================================
# CLIENTES — GET  /Clientes
# ==========================================
@app.route("/Clientes", methods=["GET"])
def obtener_clientes():
    clientes = []
    for u in coleccion_clientes.find():
        clientes.append({
            "_idClientes": u.get("_idClientes", ""),
            "Nombre":      u.get("Nombre", ""),
            "Telefono":    u.get("Telefono", ""),
            "Email":       u.get("Email", ""),
            "Direccion":   u.get("Direccion", [])
        })
    return jsonify(clientes)


# ==========================================
# CLIENTES — GET  /Clientes/<id>
# ==========================================
@app.route("/Clientes/<string:id_cliente>", methods=["GET"])
def buscar_cliente(id_cliente):
    u = coleccion_clientes.find_one({"_idClientes": id_cliente})
    if u:
        return jsonify({
            "_idClientes": u.get("_idClientes", ""),
            "Nombre":      u.get("Nombre", ""),
            "Telefono":    u.get("Telefono", ""),
            "Email":       u.get("Email", ""),
            "Direccion":   u.get("Direccion", [])
        })
    return jsonify({"mensaje": "Cliente no encontrado"}), 404


# ==========================================
# CLIENTES — PUT  /Clientes/<id>
# ==========================================
@app.route("/Clientes/<string:id_cliente>", methods=["PUT"])
def actualizar_cliente(id_cliente):
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400
    resultado = coleccion_clientes.update_one(
        {"_idClientes": id_cliente},
        {"$set": {
            "Nombre":    datos.get("Nombre"),
            "Telefono":  datos.get("Telefono"),
            "Email":     datos.get("Email"),
            "Direccion": datos.get("Direccion")
        }}
    )
    if resultado.matched_count > 0:
        return jsonify({"mensaje": "Cliente actualizado"})
    return jsonify({"mensaje": "Cliente no encontrado"}), 404


# ==========================================
# CLIENTES — DELETE  /Clientes/<id>
# ==========================================
@app.route("/Clientes/<string:id_cliente>", methods=["DELETE"])
def eliminar_cliente(id_cliente):
    resultado = coleccion_clientes.delete_one({"_idClientes": id_cliente})
    if resultado.deleted_count > 0:
        return jsonify({"mensaje": "Cliente eliminado"})
    return jsonify({"mensaje": "Cliente no encontrado"}), 404


# ==========================================
# VEHICULO — POST  /Vehiculo
# ==========================================
@app.route("/Vehiculo", methods=["POST"])
def registrar_vehiculo():
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400

    id_vehiculo = datos.get("_idVehiculo", "VEH-" + str(uuid.uuid4())[:8].upper())

    vehiculo = {
        "_idVehiculo": id_vehiculo,
        "_idClientes": datos.get("_idClientes", ""),   # ← RELACIÓN USUARIO-CARRO (obligatoria)
        "modelo":      datos.get("modelo", ""),
        "Año":         datos.get("Año", datos.get("año", "")),
        "Color":       datos.get("Color", ""),
        "Placas":      datos.get("Placas", "")
    }
    coleccion_vehiculos.insert_one(vehiculo)
    return jsonify({"mensaje": "Vehiculo registrado", "_idVehiculo": id_vehiculo}), 201


# ==========================================
# VEHICULO — GET  /Vehiculo
#   SIN CAMBIOS INTENCIONADOS — devuelve todos (usado internamente)
#   Para obtener los del usuario usa /Vehiculo/cliente/<id>
# ==========================================
@app.route("/Vehiculo", methods=["GET"])
def obtener_vehiculos():
    vehiculos = []
    for v in coleccion_vehiculos.find():
        vehiculos.append({
            "_idVehiculo": v.get("_idVehiculo", ""),
            "_idClientes": v.get("_idClientes", ""),
            "modelo":      v.get("modelo", v.get("Modelo", "")),
            "Año":         v.get("Año", v.get("año", "")),
            "Color":       v.get("Color", ""),
            "Placas":      v.get("Placas", "")
        })
    return jsonify(vehiculos)


# ==========================================
# *** NUEVO *** VEHICULO — GET  /Vehiculo/cliente/<id_cliente>
# Devuelve SOLO los vehículos del cliente indicado.
# Android debe llamar ESTE endpoint en lugar de /Vehiculo
# ==========================================
@app.route("/Vehiculo/cliente/<string:id_cliente>", methods=["GET"])
def vehiculos_por_cliente(id_cliente):
    """
    Filtra la colección Vehiculo usando .find({"_idClientes": id_cliente}).
    Solo devuelve los carros que pertenecen al usuario autenticado.
    """
    vehiculos = []
    # ↓ QUERY MONGODB — filtra por el campo _idClientes
    for v in coleccion_vehiculos.find({"_idClientes": id_cliente}):
        vehiculos.append({
            "_idVehiculo": v.get("_idVehiculo", ""),
            "_idClientes": v.get("_idClientes", ""),
            "modelo":      v.get("modelo", v.get("Modelo", "")),
            "Año":         v.get("Año", v.get("año", "")),
            "Color":       v.get("Color", ""),
            "Placas":      v.get("Placas", "")
        })
    return jsonify(vehiculos)


# ==========================================
# VEHICULO — GET  /Vehiculo/<id>
# ==========================================
@app.route("/Vehiculo/<string:id_vehiculo>", methods=["GET"])
def buscar_vehiculo(id_vehiculo):
    # Evita conflicto con /Vehiculo/cliente/<id>
    # Flask evalúa las rutas en orden de registro; al estar registrada primero
    # la ruta /Vehiculo/cliente/<id_cliente>, la palabra "cliente" nunca llega aquí.
    v = coleccion_vehiculos.find_one({"_idVehiculo": id_vehiculo})
    if v:
        return jsonify({
            "_idVehiculo": v.get("_idVehiculo", ""),
            "_idClientes": v.get("_idClientes", ""),
            "modelo":      v.get("modelo", v.get("Modelo", "")),
            "Año":         v.get("Año", v.get("año", "")),
            "Color":       v.get("Color", ""),
            "Placas":      v.get("Placas", "")
        })
    return jsonify({"mensaje": "Vehiculo no encontrado"}), 404


# ==========================================
# VEHICULO — PUT  /Vehiculo/<id>
# ==========================================
@app.route("/Vehiculo/<string:id_vehiculo>", methods=["PUT"])
def actualizar_vehiculo(id_vehiculo):
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400
    resultado = coleccion_vehiculos.update_one(
        {"_idVehiculo": id_vehiculo},
        {"$set": {
            "_idClientes": datos.get("_idClientes"),
            "modelo":      datos.get("modelo"),
            "Año":         datos.get("Año"),
            "Color":       datos.get("Color"),
            "Placas":      datos.get("Placas")
        }}
    )
    if resultado.matched_count > 0:
        return jsonify({"mensaje": "Vehiculo actualizado"})
    return jsonify({"mensaje": "Vehiculo no encontrado"}), 404


# ==========================================
# VEHICULO — DELETE  /Vehiculo/<id>
# ==========================================
@app.route("/Vehiculo/<string:id_vehiculo>", methods=["DELETE"])
def eliminar_vehiculo(id_vehiculo):
    resultado = coleccion_vehiculos.delete_one({"_idVehiculo": id_vehiculo})
    if resultado.deleted_count > 0:
        return jsonify({"mensaje": "Vehiculo eliminado"})
    return jsonify({"mensaje": "Vehiculo no encontrado"}), 404


# ==========================================
# POLIZA — POST  /Poliza
# ==========================================
@app.route("/Poliza", methods=["POST"])
def insertar_poliza():
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400

    id_poliza = datos.get("_idPoliza", "POL-" + str(uuid.uuid4())[:8].upper())

    poliza = {
        "_idPoliza":        id_poliza,
        "FechaInicio":      datos.get("FechaInicio", ""),
        "FechaVencimiento": datos.get("FechaVencimiento", ""),
        "Estado":           datos.get("Estado", "Activa"),
        "_idVehículo":      datos.get("_idVehiculo", "")
    }
    coleccion_polizas.insert_one(poliza)
    return jsonify({"mensaje": "Poliza registrada", "_idPoliza": id_poliza}), 201


# ==========================================
# POLIZA — GET  /Poliza
# ==========================================
@app.route("/Poliza", methods=["GET"])
def obtener_polizas():
    polizas = []
    for p in coleccion_polizas.find():
        polizas.append({
            "_idPoliza":        p.get("_idPoliza", ""),
            "FechaInicio":      p.get("FechaInicio", ""),
            "FechaVencimiento": p.get("FechaVencimiento", ""),
            "Estado":           p.get("Estado", ""),
            "_idVehiculo":      p.get("_idVehículo", p.get("_idVehiculo", ""))
        })
    return jsonify(polizas)


# ==========================================
# POLIZA — GET  /Poliza/cliente/<id_cliente>
# *** FUNCIÓN CLAVE CORREGIDA ***
# Devuelve pólizas del cliente con datos del vehículo incluidos.
# Android debe llamar ESTE endpoint enviando el _idClientes del usuario.
# ==========================================
@app.route("/Poliza/cliente/<string:id_cliente>", methods=["GET"])
def polizas_por_cliente(id_cliente):
    """
    Flujo:
      1. Busca todos los vehículos del cliente con .find({"_idClientes": id_cliente})
      2. Con los IDs de esos vehículos, busca pólizas con .find({"_idVehículo": {"$in": ids}})
      3. Devuelve las pólizas enriquecidas con datos del vehículo.
    """
    # 1. Obtener IDs de vehículos del cliente
    vehiculos = list(coleccion_vehiculos.find({"_idClientes": id_cliente}))
    ids_vehiculos = [v["_idVehiculo"] for v in vehiculos]

    if not ids_vehiculos:
        return jsonify([])  # sin vehículos = sin pólizas

    # Mapa para cruzar datos rápidamente
    vehiculos_map = {v["_idVehiculo"]: v for v in vehiculos}

    # 2. Buscar pólizas de esos vehículos con $in
    polizas = []
    for p in coleccion_polizas.find({"_idVehículo": {"$in": ids_vehiculos}}):
        id_veh = p.get("_idVehículo", "")
        v = vehiculos_map.get(id_veh, {})
        polizas.append({
            "_idPoliza":        p.get("_idPoliza", ""),
            "FechaInicio":      p.get("FechaInicio", ""),
            "FechaVencimiento": p.get("FechaVencimiento", ""),
            "Estado":           p.get("Estado", ""),
            "_idVehiculo":      id_veh,
            "modelo":           v.get("modelo", v.get("Modelo", "")),
            "Año":              str(v.get("Año", v.get("año", ""))),
            "Placas":           v.get("Placas", ""),
            "Color":            v.get("Color", "")
        })
    return jsonify(polizas)


# ==========================================
# POLIZA — GET  /Poliza/<id>
# ==========================================
@app.route("/Poliza/<string:id_poliza>", methods=["GET"])
def buscar_poliza(id_poliza):
    p = coleccion_polizas.find_one({"_idPoliza": id_poliza})
    if p:
        return jsonify({
            "_idPoliza":        p.get("_idPoliza", ""),
            "FechaInicio":      p.get("FechaInicio", ""),
            "FechaVencimiento": p.get("FechaVencimiento", ""),
            "Estado":           p.get("Estado", ""),
            "_idVehiculo":      p.get("_idVehículo", p.get("_idVehiculo", ""))
        })
    return jsonify({"mensaje": "Poliza no encontrada"}), 404


# ==========================================
# POLIZA — PUT  /Poliza/<id>
# ==========================================
@app.route("/Poliza/<string:id_poliza>", methods=["PUT"])
def actualizar_poliza(id_poliza):
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400
    resultado = coleccion_polizas.update_one(
        {"_idPoliza": id_poliza},
        {"$set": {
            "FechaInicio":      datos.get("FechaInicio"),
            "FechaVencimiento": datos.get("FechaVencimiento"),
            "Estado":           datos.get("Estado"),
            "_idVehículo":      datos.get("_idVehiculo")
        }}
    )
    if resultado.matched_count > 0:
        return jsonify({"mensaje": "Poliza actualizada"})
    return jsonify({"mensaje": "Poliza no encontrada"}), 404


# ==========================================
# POLIZA — DELETE  /Poliza/<id>
# ==========================================
@app.route("/Poliza/<string:id_poliza>", methods=["DELETE"])
def eliminar_poliza(id_poliza):
    resultado = coleccion_polizas.delete_one({"_idPoliza": id_poliza})
    if resultado.deleted_count > 0:
        return jsonify({"mensaje": "Poliza eliminada"})
    return jsonify({"mensaje": "Poliza no encontrada"}), 404


# ==========================================
# PAGOS — POST  /Pagos
# ==========================================
@app.route("/Pagos", methods=["POST"])
def insertar_pago():
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400

    id_pago = datos.get("_idPagos", "PAG-" + str(uuid.uuid4())[:8].upper())

    pago = {
        "_idPagos":       id_pago,
        "_idPoliza":      datos.get("_idPoliza", ""),
        "_idClientes":    datos.get("_idClientes", ""),
        "concepto":       datos.get("concepto", "Pago mensualidad"),
        "modeloVehiculo": datos.get("modeloVehiculo", ""),
        "Fecha":          datos.get("Fecha", ""),
        "Monto":          datos.get("Monto", 0),
        "Plan":           datos.get("Plan", ""),
        "Metodo_Pago":    datos.get("Metodo_Pago", ""),
    }
    coleccion_pagos.insert_one(pago)
    return jsonify({"mensaje": "Pago registrado", "_idPagos": id_pago}), 201


# ==========================================
# PAGOS — GET  /Pagos
# ==========================================
@app.route("/Pagos", methods=["GET"])
def obtener_pagos():
    pagos = []
    for p in coleccion_pagos.find():
        pagos.append({
            "_idPagos":       p.get("_idPagos", ""),
            "_idPoliza":      p.get("_idPoliza", ""),
            "_idClientes":    p.get("_idClientes", ""),
            "concepto":       p.get("concepto", ""),
            "modeloVehiculo": p.get("modeloVehiculo", ""),
            "Fecha":          p.get("Fecha", ""),
            "Monto":          p.get("Monto", 0),
            "Plan":           p.get("Plan", ""),
            "Metodo_Pago":    p.get("Metodo_Pago", ""),
        })
    return jsonify(pagos)


# ==========================================
# *** NUEVO *** PAGOS — GET  /Pagos/cliente/<id_cliente>
# Devuelve SOLO los pagos del cliente indicado.
# Android debe llamar ESTE endpoint en lugar de /Pagos
# ==========================================
@app.route("/Pagos/cliente/<string:id_cliente>", methods=["GET"])
def pagos_por_cliente(id_cliente):
    """
    Filtra la colección Pagos directamente por _idClientes.
    Solo devuelve los pagos del usuario autenticado.
    """
    pagos = []
    for p in coleccion_pagos.find({"_idClientes": id_cliente}):
        pagos.append({
            "_idPagos":       p.get("_idPagos", ""),
            "_idPoliza":      p.get("_idPoliza", ""),
            "_idClientes":    p.get("_idClientes", ""),
            "concepto":       p.get("concepto", "Pago mensualidad"),
            "modeloVehiculo": p.get("modeloVehiculo", ""),
            "Fecha":          p.get("Fecha", ""),
            "Monto":          p.get("Monto", 0),
            "Plan":           p.get("Plan", ""),
        })
    return jsonify(pagos)


# ==========================================
# PAGOS — GET  /Pagos/<id>
# ==========================================
@app.route("/Pagos/<string:id_pago>", methods=["GET"])
def buscar_pago(id_pago):
    p = coleccion_pagos.find_one({"_idPagos": id_pago})
    if p:
        return jsonify({
            "_idPagos":       p.get("_idPagos", ""),
            "_idPoliza":      p.get("_idPoliza", ""),
            "_idClientes":    p.get("_idClientes", ""),
            "concepto":       p.get("concepto", ""),
            "modeloVehiculo": p.get("modeloVehiculo", ""),
            "Fecha":          p.get("Fecha", ""),
            "Monto":          p.get("Monto", 0),
            "Plan":           p.get("Plan", ""),
            "Metodo_Pago":    p.get("Metodo_Pago", ""),
        })
    return jsonify({"mensaje": "Pago no encontrado"}), 404


# ==========================================
# PAGOS — PUT  /Pagos/<id>
# ==========================================
@app.route("/Pagos/<string:id_pago>", methods=["PUT"])
def actualizar_pago(id_pago):
    datos = request.json
    if not datos:
        return jsonify({"mensaje": "Body JSON requerido"}), 400
    resultado = coleccion_pagos.update_one(
        {"_idPagos": id_pago},
        {"$set": {
            "_idPoliza":      datos.get("_idPoliza"),
            "_idClientes":    datos.get("_idClientes"),
            "concepto":       datos.get("concepto"),
            "modeloVehiculo": datos.get("modeloVehiculo"),
            "Fecha":          datos.get("Fecha"),
            "Monto":          datos.get("Monto"),
            "Plan":           datos.get("Plan"),
            "Metodo_Pago":    datos.get("Metodo_Pago"),
        }}
    )
    if resultado.matched_count > 0:
        return jsonify({"mensaje": "Pago actualizado"})
    return jsonify({"mensaje": "Pago no encontrado"}), 404


# ==========================================
# PAGOS — DELETE  /Pagos/<id>
# ==========================================
@app.route("/Pagos/<string:id_pago>", methods=["DELETE"])
def eliminar_pago(id_pago):
    resultado = coleccion_pagos.delete_one({"_idPagos": id_pago})
    if resultado.deleted_count > 0:
        return jsonify({"mensaje": "Pago eliminado"})
    return jsonify({"mensaje": "Pago no encontrado"}), 404


# ==========================================
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )