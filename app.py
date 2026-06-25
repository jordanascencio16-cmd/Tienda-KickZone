# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, jsonify
import requests
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = 'tienda_zapatillas_2024'

token = "APP_USR-888282138440880-060400-a5ae56801dc54bd031c5bed17e9bd675-3442108409"

# Archivo CSV donde se guardan los pedidos
ARCHIVO_CSV = 'pedidos.csv'

# Catalogo de zapatillas
zapatillas_jordan = [
    {"id": "j1", "nombre": "Air Jordan 13 He Got Game",    "precio": 189990, "imagen": "jordan13_he_got_game.jpg"},
    {"id": "j2", "nombre": "Air Jordan 1 Mid Canvas Grey", "precio": 154990, "imagen": "jordan1_mid_grey.jpg"},
    {"id": "j3", "nombre": "Air Jordan 1 Low Bred Toe",    "precio": 144990, "imagen": "jordan1_low_bred.jpg"},
    {"id": "j4", "nombre": "Air Jordan 4 Military White",  "precio": 219990, "imagen": "jordan4_military_white.jpg"},
]

zapatillas_nike = [
    {"id": "n1", "nombre": "Nike Dunk High Blue Tint",       "precio": 84990,  "imagen": "nike_dunk_high_blue.jpg"},
    {"id": "n2", "nombre": "Nike Air Force 1 Shadow Pastel", "precio": 89990,  "imagen": "nike_af1_shadow_pastel.jpg"},
    {"id": "n3", "nombre": "Nike SuperRep Go Volt",          "precio": 74990,  "imagen": "nike_superrep_green.jpg"},
    {"id": "n4", "nombre": "Nike Air Force 1 Mid Premium",   "precio": 109990, "imagen": "nike_af1_mid_white.jpg"},
]

zapatillas_puma = [
    {"id": "p1", "nombre": "Puma Court Classic White Black", "precio": 62990, "imagen": "puma_court_classic.avif"},
    {"id": "p2", "nombre": "Puma CA Pro Coral",              "precio": 71990, "imagen": "puma_ca_pro.webp"},
    {"id": "p3", "nombre": "Puma Carina 2.0 Black",         "precio": 64990, "imagen": "puma_carina.jpg"},
    {"id": "p4", "nombre": "Puma Rebound Mid White Pink",   "precio": 79990, "imagen": "puma_rebound_mid.V6.jpg"},
]

# Junto todo en un catalogo para mandarlo al HTML
catalogo = {
    "jordan": zapatillas_jordan,
    "nike":   zapatillas_nike,
    "puma":   zapatillas_puma
}

reservas = []

# Guardar pedido en CSV usando pandas
def guardar_en_csv(nombre, correo, telefono, items, total):
    # Armar texto de productos
    productos = ""
    for i in items:
        productos = productos + i['nombre'] + " x" + str(i['cantidad']) + " | "

    # Crear nuevo registro como dataframe
    nuevo = pd.DataFrame([{
        'Nombre':    nombre,
        'Correo':    correo,
        'Telefono':  telefono,
        'Productos': productos,
        'Total':     total
    }])

    # Si el archivo ya existe, agregar sin encabezado
    # Si no existe, crearlo con encabezado
    if os.path.exists(ARCHIVO_CSV):
        df = pd.read_csv(ARCHIVO_CSV, sep=';', encoding='latin-1')
        df = pd.concat([df, nuevo], ignore_index=True)
    else:
        df = nuevo

    df.to_csv(ARCHIVO_CSV, sep=';', encoding='latin-1', index=False)

@app.route('/')
def inicio():
    return render_template('inicio.html', catalogo=catalogo)

@app.route('/pedidos')
def ver_pedidos():
    # Si no existe el archivo todavia, mostrar tabla vacia
    if not os.path.exists(ARCHIVO_CSV):
        df = pd.DataFrame(columns=['Nombre', 'Correo', 'Telefono', 'Productos', 'Total'])
    else:
        df = pd.read_csv(ARCHIVO_CSV, sep=';', encoding='latin-1')

    # Convertir a HTML para mostrar en el navegador
    tabla = df.to_html(index=False, border=0, classes='tabla-pedidos')

    return render_template('pedidos.html', tabla=tabla, total_pedidos=len(df))

@app.route('/crear_pago', methods=['POST'])
def crear_pago():
    data = request.get_json()
    carrito = data.get('items', [])
    cliente = data.get('cliente', {})

    if len(carrito) == 0:
        return jsonify({"error": "Carrito vacio"}), 400

    # Calcular total
    total = 0
    for i in carrito:
        total = total + (i['precio'] * i['cantidad'])

    # Guardar reserva en memoria
    r = {
        "nombre":   cliente.get("nombre", ""),
        "correo":   cliente.get("correo", ""),
        "telefono": cliente.get("telefono", ""),
        "items":    carrito,
        "total":    total
    }
    reservas.append(r)

    # Guardar en CSV con pandas
    guardar_en_csv(
        cliente.get("nombre", ""),
        cliente.get("correo", ""),
        cliente.get("telefono", ""),
        carrito,
        total
    )

    # Preparar items para MercadoPago
    items_mp = []
    for i in carrito:
        items_mp.append({
            "title":       i['nombre'],
            "quantity":    int(i['cantidad']),
            "unit_price":  int(i['precio']),
            "currency_id": "CLP"
        })

    url_base = request.host_url.rstrip('/')

    pago = {
        "items": items_mp,
        "payer": {
            "name":  cliente.get("nombre", ""),
            "email": cliente.get("correo", "test@test.com"),
        },
        "back_urls": {
            "success": url_base + "/pago_exitoso",
            "failure": url_base + "/pago_fallido",
            "pending": url_base + "/pago_pendiente"
        },
        "statement_descriptor": "Tienda Zapatillas"
    }

    resp = requests.post(
        "https://api.mercadopago.com/checkout/preferences",
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json"
        },
        json=pago,
        timeout=15
    )

    if resp.status_code != 200 and resp.status_code != 201:
        print("ERROR MP:", resp.status_code, resp.text)
        return jsonify({"error": "Error MercadoPago: " + resp.text}), 500

    resultado = resp.json()

    return jsonify({
        "init_point":         resultado.get("init_point"),
        "sandbox_init_point": resultado.get("sandbox_init_point")
    })

@app.route('/pago_exitoso')
def pago_exitoso():
    return render_template('pago_exitoso.html')

@app.route('/pago_fallido')
def pago_fallido():
    return render_template('pago_fallido.html')

@app.route('/pago_pendiente')
def pago_pendiente():
    return render_template('pago_pendiente.html')

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
