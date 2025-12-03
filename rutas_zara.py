# rutas_zara.py
# Aquí solo me encargo de la base de datos de rutas (grafo).
# Es equivalente al fichero rutas_smartcoffee.py pero adaptado a Zara.

import sqlite3

DB_RUTAS = "rutas_zara.db"

def crear_db():
    conn = sqlite3.connect(DB_RUTAS)
    cur = conn.cursor()

    # Tabla de nodos del grafo: almacenes, tiendas, zonas de clientes, etc.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Nodo(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT,
            tipo TEXT  -- 'ALMACEN', 'TIENDA', 'ZONA_CLIENTE'
        )
    """)

    # Tabla de aristas: conexiones entre nodos con una distancia (peso)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Arista(
            id_origen INTEGER,
            id_destino INTEGER,
            distancia REAL
        )
    """)

    conn.commit()
    conn.close()

def insertar_datos_demo():
    """
    Meto unos nodos y aristas de ejemplo para poder probar el grafo.
    No es realista a nivel geográfico, pero para la práctica vale.
    """
    conn = sqlite3.connect(DB_RUTAS)
    cur = conn.cursor()

    # primero limpio las tablas para no duplicar datos al ejecutar varias veces
    cur.execute("DELETE FROM Arista")
    cur.execute("DELETE FROM Nodo")
    conn.commit()

    # Inserto nodos (almacén, tiendas y barrios)
    nodos = [
        ("Almacen central Madrid", "ALMACEN"),
        ("Zara Sol", "TIENDA"),
        ("Zara Gran Via", "TIENDA"),
        ("Barrio Salamanca", "ZONA_CLIENTE"),
        ("Barrio Usera", "ZONA_CLIENTE"),
    ]

    ids = {}
    for nombre, tipo in nodos:
        cur.execute("INSERT INTO Nodo (nombre, tipo) VALUES (?, ?)", (nombre, tipo))
        ids[nombre] = cur.lastrowid

    # Aristas con "distancias" inventadas (pueden ser km, minutos, lo que sea)
    aristas = [
        (ids["Almacen central Madrid"], ids["Zara Sol"], 5.0),
        (ids["Almacen central Madrid"], ids["Zara Gran Via"], 7.0),
        (ids["Zara Sol"], ids["Zara Gran Via"], 2.0),
        (ids["Zara Sol"], ids["Barrio Salamanca"], 4.0),
        (ids["Zara Gran Via"], ids["Barrio Usera"], 6.0),
        (ids["Barrio Salamanca"], ids["Barrio Usera"], 8.0),
    ]

    for origen, destino, dist in aristas:
        cur.execute(
            "INSERT INTO Arista (id_origen, id_destino, distancia) VALUES (?, ?, ?)",
            (origen, destino, dist)
        )

    conn.commit()
    conn.close()
    # Nota mental: si quiero cambiar el mapa, solo toco esta función.

if __name__ == "__main__":
    # Dejo preparado para ejecutar este fichero suelto y generar la BD de rutas.
    crear_db()
    insertar_datos_demo()
    print("Base de datos de rutas creada con datos de demo.")
