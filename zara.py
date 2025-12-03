# zara.py
# Mini proyecto tipo "web de Zara" pero en consola.
# Intento seguir la estructura del proyecto smartcoffee que ya tenía hecho.

import sqlite3

class Cliente:
    def __init__(self, id_cliente, nombre, email, direccion_nodo_id):
        self.id_cliente = id_cliente
        self.nombre = nombre
        self.email = email
        # este campo enlaza con un nodo de rutas_zara.db (por ejemplo "Barrio Salamanca")
        self.direccion_nodo_id = direccion_nodo_id

    def __repr__(self):
        return f"Cliente(id={self.id_cliente}, nombre={self.nombre})"


class Producto:
    def __init__(self, id_producto, nombre, categoria, precio):
        self.id_producto = id_producto
        self.nombre = nombre
        self.categoria = categoria
        self.precio = precio

    def __repr__(self):
        return f"Producto(id={self.id_producto}, nombre={self.nombre}, precio={self.precio})"


class Tienda:
    def __init__(self, id_tienda, nombre, nodo_id):
        self.id_tienda = id_tienda
        self.nombre = nombre
        # nodo en el grafo de rutas (rutas_zara.db)
        self.nodo_id = nodo_id

    def __repr__(self):
        return f"Tienda(id={self.id_tienda}, nombre={self.nombre})"


class Pedido:
    def __init__(self, id_pedido, cliente, tienda, productos):
        self.id_pedido = id_pedido
        self.cliente = cliente
        self.tienda = tienda
        # para simplificar, uso lista de productos sin cantidades
        self.productos = productos

    def calcular_total(self):
        # aquí podría meter descuentos, etc. pero de momento solo sumo precios
        return sum(p.precio for p in self.productos)

    def __repr__(self):
        return f"Pedido(id={self.id_pedido}, cliente={self.cliente.nombre}, tienda={self.tienda.nombre})"


class Paquete:
    def __init__(self, id_paquete, pedido, origen_nodo_id, destino_nodo_id, estado="pendiente", distancia=None, ruta=None):
        self.id_paquete = id_paquete
        self.pedido = pedido
        # estos dos campos son los importantes para el grafo + Dijkstra
        self.origen_nodo_id = origen_nodo_id
        self.destino_nodo_id = destino_nodo_id
        self.estado = estado
        self.distancia = distancia
        self.ruta = ruta

    def __repr__(self):
        return f"Paquete(id={self.id_paquete}, estado={self.estado})"


class ZaraDB:
    """
    Clase muy sencilla para manejar sqlite3.
    No me complico con ORM ni nada porque es un proyecto pequeño.
    """
    def __init__(self, db_name="zara.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()

    def crear_tablas(self):
        # Creo todas las tablas a mano, a pelo, para tener control total.
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Cliente(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT,
                email TEXT,
                direccion_nodo_id INTEGER
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Tienda(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT,
                nodo_id INTEGER
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Producto(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT,
                categoria TEXT,
                precio REAL
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Stock(
                id_tienda INTEGER,
                id_producto INTEGER,
                unidades INTEGER,
                PRIMARY KEY (id_tienda, id_producto)
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Pedido(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_cliente INTEGER,
                id_tienda INTEGER,
                total REAL
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS LineaPedido(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_pedido INTEGER,
                id_producto INTEGER,
                unidades INTEGER
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Paquete(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_pedido INTEGER,
                origen_nodo_id INTEGER,
                destino_nodo_id INTEGER,
                distancia REAL,
                ruta TEXT
            )
        """)
        self.conn.commit()

    # ==== métodos de inserción básicos ====

    def insertar_cliente(self, nombre, email, direccion_nodo_id):
        self.cursor.execute(
            "INSERT INTO Cliente (nombre, email, direccion_nodo_id) VALUES (?, ?, ?)",
            (nombre, email, direccion_nodo_id)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def insertar_tienda(self, nombre, nodo_id):
        self.cursor.execute(
            "INSERT INTO Tienda (nombre, nodo_id) VALUES (?, ?)",
            (nombre, nodo_id)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def insertar_producto(self, nombre, categoria, precio):
        self.cursor.execute(
            "INSERT INTO Producto (nombre, categoria, precio) VALUES (?, ?, ?)",
            (nombre, categoria, precio)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def establecer_stock(self, id_tienda, id_producto, unidades):
        # ON CONFLICT para hacer un "upsert" rapido
        self.cursor.execute("""
            INSERT INTO Stock (id_tienda, id_producto, unidades)
            VALUES (?, ?, ?)
            ON CONFLICT(id_tienda, id_producto) DO UPDATE SET unidades=excluded.unidades
        """, (id_tienda, id_producto, unidades))
        self.conn.commit()

    def obtener_stock(self, id_tienda, id_producto):
        self.cursor.execute(
            "SELECT unidades FROM Stock WHERE id_tienda = ? AND id_producto = ?",
            (id_tienda, id_producto)
        )
        row = self.cursor.fetchone()
        return row[0] if row else 0

    def insertar_pedido(self, id_cliente, id_tienda, total):
        self.cursor.execute(
            "INSERT INTO Pedido (id_cliente, id_tienda, total) VALUES (?, ?, ?)",
            (id_cliente, id_tienda, total)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def insertar_linea_pedido(self, id_pedido, id_producto, unidades):
        self.cursor.execute(
            "INSERT INTO LineaPedido (id_pedido, id_producto, unidades) VALUES (?, ?, ?)",
            (id_pedido, id_producto, unidades)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def insertar_paquete(self, id_pedido, origen_nodo_id, destino_nodo_id):
        self.cursor.execute(
            "INSERT INTO Paquete (id_pedido, origen_nodo_id, destino_nodo_id, distancia, ruta) VALUES (?, ?, ?, NULL, NULL)",
            (id_pedido, origen_nodo_id, destino_nodo_id)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    # ==== métodos de consulta rápidos para el main ====

    def obtener_precio_producto(self, id_producto):
        self.cursor.execute(
            "SELECT precio FROM Producto WHERE id = ?",
            (id_producto,)
        )
        row = self.cursor.fetchone()
        return row[0] if row else None

    def obtener_cliente_por_id(self, id_cliente):
        self.cursor.execute(
            "SELECT id, nombre, email, direccion_nodo_id FROM Cliente WHERE id = ?",
            (id_cliente,)
        )
        row = self.cursor.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "nombre": row[1],
            "email": row[2],
            "direccion_nodo_id": row[3],
        }

    def obtener_tienda_por_id(self, id_tienda):
        self.cursor.execute(
            "SELECT id, nombre, nodo_id FROM Tienda WHERE id = ?",
            (id_tienda,)
        )
        row = self.cursor.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "nombre": row[1],
            "nodo_id": row[2],
        }

    def listar_clientes(self):
        self.cursor.execute("SELECT id, nombre, email FROM Cliente")
        return self.cursor.fetchall()

    def listar_tiendas(self):
        self.cursor.execute("SELECT id, nombre FROM Tienda")
        return self.cursor.fetchall()

    def listar_productos(self):
        self.cursor.execute("SELECT id, nombre, precio FROM Producto")
        return self.cursor.fetchall()

    def cerrar(self):
        # cierro la conexión limpia al final
        self.conn.close()
