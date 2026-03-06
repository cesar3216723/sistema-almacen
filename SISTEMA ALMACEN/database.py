import os
import sqlite3
try:
    import psycopg2
    from psycopg2.extras import DictCursor
except ImportError:
    psycopg2 = None

DB_NAME = "inventario.db"

def get_db_connection():
    db_url = os.environ.get('DATABASE_URL')
    if db_url:
        # PostgreSQL Connection
        if not psycopg2:
            raise RuntimeError("psycopg2 is required for PostgreSQL connections.")
        conn = psycopg2.connect(db_url, cursor_factory=DictCursor)
        # Add a custom `row_factory`-like behavior for dict access if not using DictCursor globally
        return conn
    else:
        # SQLite Connection
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        return conn

def init_db():
    db_url = os.environ.get('DATABASE_URL')
    is_postgres = bool(db_url)
    
    conn = get_db_connection()
    c = conn.cursor()

    # Syntax differences
    serial_type = "SERIAL" if is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
    datetime_type = "TIMESTAMP" if is_postgres else "DATETIME"

    # Tabla Inventario General
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS inventario (
            id {serial_type} {"PRIMARY KEY" if is_postgres else ""},
            sku TEXT UNIQUE NOT NULL,
            descripcion TEXT NOT NULL,
            categoria TEXT,
            proveedor TEXT,
            cantidad_actual INTEGER NOT NULL DEFAULT 0,
            stock_minimo INTEGER NOT NULL DEFAULT 0,
            created_at {datetime_type} DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Tabla Control de Herramientas
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS herramientas (
            id {serial_type} {"PRIMARY KEY" if is_postgres else ""},
            nombre TEXT NOT NULL,
            estado TEXT NOT NULL CHECK(estado IN ('Nueva', 'Desgastada', 'Dañada')),
            asignada_a TEXT,
            fecha_entrega DATE,
            fecha_devolucion DATE,
            estatus TEXT NOT NULL CHECK(estatus IN ('En almacén', 'Prestada')),
            created_at {datetime_type} DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Tabla Gestión de EPP
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS epp (
            id {serial_type} {"PRIMARY KEY" if is_postgres else ""},
            tipo TEXT NOT NULL,
            talla TEXT,
            empleado_receptor TEXT NOT NULL,
            fecha_entrega DATE NOT NULL,
            firma TEXT,
            created_at {datetime_type} DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Tabla Control de Químicos
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS quimicos (
            id {serial_type} {"PRIMARY KEY" if is_postgres else ""},
            nombre TEXT NOT NULL,
            clasificacion_riesgo TEXT NOT NULL,
            fecha_caducidad DATE NOT NULL,
            ubicacion_almacen TEXT NOT NULL,
            hoja_seguridad TEXT,
            created_at {datetime_type} DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    db_type = "PostgreSQL" if os.environ.get('DATABASE_URL') else "SQLite"
    print(f"Base de datos {db_type} inicializada con éxito.")
