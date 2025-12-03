# grafo_envios.py
# En este módulo cargo el grafo desde rutas_zara.db y hago cosas chulas con Dijkstra.
# Además ahora dibujo el grafo y marco en rojo la ruta mínima del paquete.

import sqlite3
import networkx as nx  # pip install networkx
import matplotlib.pyplot as plt  # para dibujar el grafo

DB_RUTAS = "rutas_zara.db"
DB_ZARA = "zara.db"


def cargar_grafo():
    """
    Construye el grafo de rutas a partir de la base de datos rutas_zara.db.
    Devuelve el grafo y un diccionario id_nodo -> nombre, para imprimir rutas legibles.
    """
    conn = sqlite3.connect(DB_RUTAS)
    cur = conn.cursor()

    G = nx.Graph()
    nombres_nodos = {}

    # cargo nodos
    for nodo_id, nombre, tipo in cur.execute("SELECT id, nombre, tipo FROM Nodo"):
        G.add_node(nodo_id, nombre=nombre, tipo=tipo)
        nombres_nodos[nodo_id] = nombre

    # cargo aristas (con distancia como peso)
    for id_origen, id_destino, distancia in cur.execute(
        "SELECT id_origen, id_destino, distancia FROM Arista"
    ):
        G.add_edge(id_origen, id_destino, weight=distancia)

    conn.close()
    return G, nombres_nodos


def dibujar_grafo_con_ruta(G, nombres_nodos, ruta_nodos, titulo="Ruta paquete"):
    """
    Dibujo el grafo completo y pinto en rojo la ruta indicada en ruta_nodos.
    Lo hago sencillo: layout automático y ya.
    """
    # posición de los nodos (spring_layout queda resultón sin pensar mucho)
    pos = nx.spring_layout(G)

    # todos los nodos en azul clarito
    nx.draw_networkx_nodes(G, pos, node_size=700)

    # todas las aristas en gris
    nx.draw_networkx_edges(G, pos, width=1)

    # etiquetas de los nodos con sus nombres (los que tengo guardados en el dict)
    etiquetas = {n: nombres_nodos.get(n, str(n)) for n in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels=etiquetas, font_size=8)

    # si tengo ruta, la pinto más gruesa y en rojo
    if ruta_nodos and len(ruta_nodos) > 1:
        path_edges = list(zip(ruta_nodos, ruta_nodos[1:]))
        nx.draw_networkx_edges(
            G,
            pos,
            edgelist=path_edges,
            width=3,
            edge_color="red",
        )

    plt.title(titulo)
    plt.axis("off")  # quito ejes que sobran

    # si quiero guardar el grafo en un PNG, descomento esto:
    # plt.savefig("ruta_paquete.png", dpi=300)

    plt.show()  # muy importante para que salga la ventanita del grafo


def calcular_rutas_paquetes():
    """
    Recorre los paquetes de zara.db que no tienen distancia/ruta
    y les calcula la ruta mínima usando Dijkstra. Además dibuja el grafo.
    """
    G, nombres_nodos = cargar_grafo()

    conn = sqlite3.connect(DB_ZARA)
    cur = conn.cursor()

    paquetes = cur.execute(
        """
        SELECT id, origen_nodo_id, destino_nodo_id
        FROM Paquete
        WHERE distancia IS NULL
    """
    ).fetchall()

    if not paquetes:
        print("No hay paquetes pendientes de calcular ruta (distancia IS NULL).")
        conn.close()
        return

    for id_paquete, origen, destino in paquetes:
        try:
            # Dijkstra para longitud mínima
            distancia = nx.shortest_path_length(G, origen, destino, weight="weight")
            # y la ruta concreta (lista de nodos)
            ruta_nodos = nx.shortest_path(G, origen, destino, weight="weight")
            # convierto los IDs a nombres para que quede más bonito en el print
            ruta_nombres = " -> ".join(nombres_nodos[n] for n in ruta_nodos)

            print(f"[Paquete {id_paquete}] Distancia mínima: {distancia}")
            print(f"  Ruta: {ruta_nombres}")

            cur.execute(
                """
                UPDATE Paquete
                SET distancia = ?, ruta = ?
                WHERE id = ?
            """,
                (distancia, ruta_nombres, id_paquete),
            )

            # aquí dibujo el grafo con la ruta marcada en rojo
            titulo = f"Ruta paquete {id_paquete}"
            dibujar_grafo_con_ruta(G, nombres_nodos, ruta_nodos, titulo=titulo)

        except nx.NetworkXNoPath:
            print(
                f"No hay ruta posible para el paquete {id_paquete} "
                f"(origen {origen}, destino {destino})."
            )

    conn.commit()
    conn.close()


def recomendar_tienda_recogida(id_cliente):
    """
    Idea extra 1:
    Dado un cliente de zara.db, busco la tienda más cercana usando el grafo.
    Esto simula la típica recomendación de "recogida en tienda más cercana".
    """
    G, _ = cargar_grafo()

    conn = sqlite3.connect(DB_ZARA)
    cur = conn.cursor()

    # saco el nodo del cliente (su barrio)
    cur.execute(
        "SELECT nombre, direccion_nodo_id FROM Cliente WHERE id = ?", (id_cliente,)
    )
    row = cur.fetchone()
    if not row:
        print(f"No existe el cliente con id {id_cliente}")
        conn.close()
        return None

    nombre_cliente, nodo_cliente = row

    # saco todas las tiendas y sus nodos
    tiendas = cur.execute("SELECT id, nombre, nodo_id FROM Tienda").fetchall()
    if not tiendas:
        print("No hay tiendas en la base de datos.")
        conn.close()
        return None

    mejor_tienda = None
    mejor_distancia = float("inf")

    for id_tienda, nombre_tienda, nodo_tienda in tiendas:
        try:
            distancia = nx.shortest_path_length(
                G, nodo_cliente, nodo_tienda, weight="weight"
            )
            # dejo el print para ver por pantalla todas las opciones (modo debug)
            print(
                f"Distancia cliente {nombre_cliente} -> tienda {nombre_tienda}: {distancia}"
            )
            if distancia < mejor_distancia:
                mejor_distancia = distancia
                mejor_tienda = (id_tienda, nombre_tienda)
        except nx.NetworkXNoPath:
            # si no hay camino entre el cliente y la tienda, la ignoro
            continue

    conn.close()

    if mejor_tienda is None:
        print("No he encontrado ninguna tienda conectada al cliente en el grafo.")
        return None

    id_tienda, nombre_tienda = mejor_tienda
    print(
        f"Tienda recomendada para {nombre_cliente}: {nombre_tienda} (id={id_tienda}), "
        f"distancia {mejor_distancia}"
    )
    return id_tienda, mejor_distancia


def buscar_tienda_con_stock(id_producto, id_tienda_destino):
    """
    Idea extra 3:
    Supongamos que una tienda no tiene stock de un producto.
    Busco la tienda con stock más cercana a esa tienda (usando Dijkstra).
    """
    G, _ = cargar_grafo()

    conn = sqlite3.connect(DB_ZARA)
    cur = conn.cursor()

    # nodo de la tienda destino (la que quiere el stock)
    cur.execute("SELECT nombre, nodo_id FROM Tienda WHERE id = ?", (id_tienda_destino,))
    row = cur.fetchone()
    if not row:
        print(f"No existe la tienda con id {id_tienda_destino}")
        conn.close()
        return None

    nombre_tienda_destino, nodo_destino = row

    # tiendas que tienen stock del producto
    tiendas_con_stock = cur.execute(
        """
        SELECT Stock.id_tienda, Tienda.nombre, Tienda.nodo_id, Stock.unidades
        FROM Stock
        JOIN Tienda ON Stock.id_tienda = Tienda.id
        WHERE Stock.id_producto = ? AND Stock.unidades > 0
    """,
        (id_producto,),
    ).fetchall()

    if not tiendas_con_stock:
        print(f"Ninguna tienda tiene stock del producto {id_producto}.")
        conn.close()
        return None

    mejor = None
    mejor_distancia = float("inf")

    for id_tienda, nombre_tienda, nodo_tienda, unidades in tiendas_con_stock:
        try:
            distancia = nx.shortest_path_length(
                G, nodo_tienda, nodo_destino, weight="weight"
            )
            print(
                f"Distancia {nombre_tienda} -> {nombre_tienda_destino}: "
                f"{distancia} (stock={unidades})"
            )
            if distancia < mejor_distancia:
                mejor_distancia = distancia
                mejor = (id_tienda, nombre_tienda, unidades)
        except nx.NetworkXNoPath:
            continue

    conn.close()

    if mejor is None:
        print("No he encontrado ninguna tienda con camino hasta la tienda destino.")
        return None

    id_tienda_origen, nombre_tienda_origen, unidades = mejor
    print(
        f"Tienda con stock más cercana para el producto {id_producto}: "
        f"{nombre_tienda_origen} (id={id_tienda_origen}), "
        f"distancia {mejor_distancia}, unidades={unidades}"
    )
    return id_tienda_origen, nombre_tienda_origen, mejor_distancia, unidades


if __name__ == "__main__":
    # si ejecuto este archivo directamente, solo recalculo rutas de paquetes como prueba
    calcular_rutas_paquetes()
