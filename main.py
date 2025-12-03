# main.py
# Pequeña simulación de una "web de Zara" pero todo por consola.
# Aquí junto la parte de BD (zara.db) con la de rutas (rutas_zara.db) y el grafo.

from zara import ZaraDB
from grafo_envios import (
    calcular_rutas_paquetes,
    recomendar_tienda_recogida,
    buscar_tienda_con_stock,
)
import sqlite3


def obtener_nodo_por_nombre(nombre):
    """
    Función auxiliar para recuperar el id de un nodo del grafo por su nombre.
    Así no dependo de qué IDs haya puesto SQLite internamente.
    """
    conn = sqlite3.connect("rutas_zara.db")
    cur = conn.cursor()
    cur.execute("SELECT id FROM Nodo WHERE nombre = ?", (nombre,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise ValueError(f"No se ha encontrado el nodo con nombre '{nombre}'. ¿Has ejecutado rutas_zara.py?")
    return row[0]


def poblar_datos_demo(db: ZaraDB):
    """
    Relleno zara.db con algunos datos de ejemplo:
    - 2 clientes
    - 2 tiendas (Sol y Gran Via)
    - 3 productos
    - stock en cada tienda
    """
    # borro datos previos para que cada ejecución empiece limpia
    db.cursor.execute("DELETE FROM Paquete")
    db.cursor.execute("DELETE FROM LineaPedido")
    db.cursor.execute("DELETE FROM Pedido")
    db.cursor.execute("DELETE FROM Stock")
    db.cursor.execute("DELETE FROM Producto")
    db.cursor.execute("DELETE FROM Tienda")
    db.cursor.execute("DELETE FROM Cliente")
    db.conn.commit()

    # nodos del grafo que necesito (barrios y tiendas)
    nodo_salamanca = obtener_nodo_por_nombre("Barrio Salamanca")
    nodo_usera = obtener_nodo_por_nombre("Barrio Usera")
    nodo_zara_sol = obtener_nodo_por_nombre("Zara Sol")
    nodo_zara_granvia = obtener_nodo_por_nombre("Zara Gran Via")

    # clientes (cada uno "vive" en un nodo del grafo)
    id_cliente1 = db.insertar_cliente("Manuel", "manu@example.com", nodo_salamanca)
    id_cliente2 = db.insertar_cliente("Lucía", "lucia@example.com", nodo_usera)

    # tiendas Zara asociadas a nodos del grafo
    id_tienda_sol = db.insertar_tienda("Zara Sol", nodo_zara_sol)
    id_tienda_granvia = db.insertar_tienda("Zara Gran Via", nodo_zara_granvia)

    # productos básicos
    id_prod_camiseta = db.insertar_producto("Camiseta básica", "HOMBRE", 19.99)
    id_prod_pantalon = db.insertar_producto("Pantalón chino", "HOMBRE", 29.99)
    id_prod_sudadera = db.insertar_producto("Sudadera oversize", "HOMBRE", 39.99)

    # stock: dejo a Zara Sol sin sudaderas para probar la redistribución con el grafo
    db.establecer_stock(id_tienda_sol, id_prod_camiseta, 10)
    db.establecer_stock(id_tienda_sol, id_prod_pantalon, 5)
    db.establecer_stock(id_tienda_sol, id_prod_sudadera, 0)

    db.establecer_stock(id_tienda_granvia, id_prod_camiseta, 3)
    db.establecer_stock(id_tienda_granvia, id_prod_pantalon, 1)
    db.establecer_stock(id_tienda_granvia, id_prod_sudadera, 4)

    return {
        "clientes": (id_cliente1, id_cliente2),
        "tiendas": (id_tienda_sol, id_tienda_granvia),
        "productos": (id_prod_camiseta, id_prod_pantalon, id_prod_sudadera),
    }


def simular_pedido_con_envio(db: ZaraDB, id_cliente: int, id_tienda: int, id_producto: int):
    """
    Simulo que el cliente hace un pedido online a una tienda concreta.
    Si esa tienda no tiene stock del producto, busco otra tienda con stock usando Dijkstra.
    Luego creo el pedido y el paquete con origen=tienda y destino=cliente.
    """
    cliente = db.obtener_cliente_por_id(id_cliente)
    tienda = db.obtener_tienda_por_id(id_tienda)

    print("\n=== Simulación de pedido ===")
    print(f"Cliente: {cliente['nombre']}")
    print(f"Tienda online seleccionada: {tienda['nombre']}")

    stock_actual = db.obtener_stock(id_tienda, id_producto)
    if stock_actual <= 0:
        print("No hay stock en la tienda seleccionada, busco otra tienda con stock usando el grafo...")
        resultado = buscar_tienda_con_stock(id_producto, id_tienda)
        if resultado is None:
            print("No hay ninguna tienda con stock suficiente. Pedido cancelado.")
            return
        id_tienda_origen, nombre_tienda_origen, distancia, unidades = resultado
        print(
            f"Traigo el producto desde {nombre_tienda_origen} "
            f"(distancia entre tiendas = {distancia})."
        )
        # aquí podría actualizar el stock de verdad (restar en la tienda origen, sumar en destino...)
        # pero para la práctica solo me interesa mostrar la lógica de Dijkstra

    precio = db.obtener_precio_producto(id_producto)
    total = precio  # solo compro una unidad

    id_pedido = db.insertar_pedido(id_cliente, id_tienda, total)
    db.insertar_linea_pedido(id_pedido, id_producto, 1)

    # datos para el paquete: nodos del grafo
    origen_nodo_id = tienda["nodo_id"]
    destino_nodo_id = cliente["direccion_nodo_id"]

    id_paquete = db.insertar_paquete(id_pedido, origen_nodo_id, destino_nodo_id)

    print(f"Pedido creado con id {id_pedido}, paquete asociado con id {id_paquete}.")
    print("Ahora puedo usar el grafo para calcular la ruta óptima del paquete.\n")


def main():
    # 1) Preparo la BD principal de Zara
    db = ZaraDB()
    db.crear_tablas()

    # 2) Relleno con datos de demo
    ids = poblar_datos_demo(db)
    id_cliente1, id_cliente2 = ids["clientes"]
    id_tienda_sol, id_tienda_granvia = ids["tiendas"]
    id_prod_camiseta, id_prod_pantalon, id_prod_sudadera = ids["productos"]

    # 3) Ejemplo idea extra 1: recomendar la tienda de recogida más cercana para el cliente 1
    print("=== Recomendación de tienda de recogida (Click & Collect) ===")
    recomendar_tienda_recogida(id_cliente1)

    # 4) Simulo un pedido de sudadera para el cliente 1 desde la tienda Zara Sol
    simular_pedido_con_envio(db, id_cliente1, id_tienda_sol, id_prod_sudadera)

    # 5) Calculo la ruta del paquete con Dijkstra (grafo tienda -> cliente)
    print("=== Cálculo de rutas para paquetes (Dijkstra) ===")
    calcular_rutas_paquetes()

    db.cerrar()
    print("\nFin de la simulación.")

if __name__ == "__main__":
    main()
