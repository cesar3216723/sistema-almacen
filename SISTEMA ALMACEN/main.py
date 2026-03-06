from flask import Flask, render_template, request, jsonify, Response
import sqlite3
import pandas as pd
import json
import os
from datetime import datetime
from database import get_db_connection, init_db
import io

app = Flask(__name__)

# Aseguraremos que la DB existe
init_db()

@app.route('/')
def index():
    return render_template('index.html')

# --- INVENTARIO GENERAL ---
@app.route('/api/inventario', methods=['GET'])
def get_inventario():
    conn = get_db_connection()
    items = conn.execute('SELECT * FROM inventario ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(ix) for ix in items])

@app.route('/api/inventario', methods=['POST'])
def add_inventario():
    data = request.json
    conn = get_db_connection()
    try:
        cur = conn.execute('''
            INSERT INTO inventario (sku, descripcion, categoria, proveedor, cantidad_actual, stock_minimo)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (data.get('sku'), data.get('descripcion'), data.get('categoria', ''), data.get('proveedor', ''), data.get('cantidad_actual', 0), data.get('stock_minimo', 0)))
        conn.commit()
        item_id = cur.lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"error": "SKU ya existe"}), 400
    finally:
        conn.close()
    return jsonify({"success": True, "id": item_id}), 201

@app.route('/api/inventario/<int:id>', methods=['PUT'])
def update_inventario(id):
    data = request.json
    conn = get_db_connection()
    # Modifica la cantidad (+ o -) o actualiza datos
    if 'operacion' in data: # "sumar" o "restar"
        cantidad = int(data.get('cantidad', 0))
        if data['operacion'] == 'restar': cantidad = -cantidad
        conn.execute('UPDATE inventario SET cantidad_actual = cantidad_actual + ? WHERE id = ?', (cantidad, id))
    else:
        conn.execute('''
            UPDATE inventario SET sku=?, descripcion=?, categoria=?, proveedor=?, cantidad_actual=?, stock_minimo=?
            WHERE id=?
        ''', (data.get('sku'), data.get('descripcion'), data.get('categoria'), data.get('proveedor'), data.get('cantidad_actual'), data.get('stock_minimo'), id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/inventario/<int:id>', methods=['DELETE'])
def delete_inventario(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM inventario WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# --- CONTROL DE HERRAMIENTAS ---
@app.route('/api/herramientas', methods=['GET'])
def get_herramientas():
    conn = get_db_connection()
    items = conn.execute('SELECT * FROM herramientas ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(ix) for ix in items])

@app.route('/api/herramientas', methods=['POST'])
def add_herramientas():
    data = request.json
    conn = get_db_connection()
    cur = conn.execute('''
        INSERT INTO herramientas (nombre, estado, asignada_a, fecha_entrega, fecha_devolucion, estatus)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (data.get('nombre'), data.get('estado'), data.get('asignada_a'), data.get('fecha_entrega'), data.get('fecha_devolucion'), data.get('estatus', 'En almacén')))
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "id": item_id}), 201

@app.route('/api/herramientas/<int:id>', methods=['PUT'])
def update_herramientas(id):
    data = request.json
    conn = get_db_connection()
    # Check-in / Check-out rápido
    if 'action' in data:
        if data['action'] == 'checkout':
            conn.execute('UPDATE herramientas SET estatus = "Prestada", asignada_a = ?, fecha_entrega = ?, fecha_devolucion = ? WHERE id = ?', 
                         (data.get('asignada_a'), data.get('fecha_entrega'), data.get('fecha_devolucion'), id))
        elif data['action'] == 'checkin':
            conn.execute('UPDATE herramientas SET estatus = "En almacén", asignada_a = NULL, fecha_entrega = NULL, fecha_devolucion = NULL WHERE id = ?', (id,))
    else:
        conn.execute('''
            UPDATE herramientas SET nombre=?, estado=?, asignada_a=?, fecha_entrega=?, fecha_devolucion=?, estatus=?
            WHERE id=?
        ''', (data.get('nombre'), data.get('estado'), data.get('asignada_a'), data.get('fecha_entrega'), data.get('fecha_devolucion'), data.get('estatus'), id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/herramientas/<int:id>', methods=['DELETE'])
def delete_herramientas(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM herramientas WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# --- EPP ---
@app.route('/api/epp', methods=['GET'])
def get_epp():
    conn = get_db_connection()
    items = conn.execute('SELECT * FROM epp ORDER BY fecha_entrega DESC').fetchall()
    conn.close()
    return jsonify([dict(ix) for ix in items])

@app.route('/api/epp', methods=['POST'])
def add_epp():
    data = request.json
    conn = get_db_connection()
    cur = conn.execute('''
        INSERT INTO epp (tipo, talla, empleado_receptor, fecha_entrega, firma)
        VALUES (?, ?, ?, ?, ?)
    ''', (data.get('tipo'), data.get('talla'), data.get('empleado_receptor'), data.get('fecha_entrega'), data.get('firma')))
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "id": item_id}), 201

@app.route('/api/epp/<int:id>', methods=['PUT'])
def update_epp(id):
    data = request.json
    conn = get_db_connection()
    conn.execute('''
        UPDATE epp SET tipo=?, talla=?, empleado_receptor=?, fecha_entrega=?, firma=? WHERE id=?
    ''', (data.get('tipo'), data.get('talla'), data.get('empleado_receptor'), data.get('fecha_entrega'), data.get('firma'), id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/epp/<int:id>', methods=['DELETE'])
def delete_epp(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM epp WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# --- QUIMICOS ---
@app.route('/api/quimicos', methods=['GET'])
def get_quimicos():
    conn = get_db_connection()
    # Ordenamiento automático por fecha de caducidad más próxima
    items = conn.execute('SELECT * FROM quimicos ORDER BY fecha_caducidad ASC').fetchall()
    conn.close()
    return jsonify([dict(ix) for ix in items])

@app.route('/api/quimicos', methods=['POST'])
def add_quimicos():
    data = request.json
    conn = get_db_connection()
    cur = conn.execute('''
        INSERT INTO quimicos (nombre, clasificacion_riesgo, fecha_caducidad, ubicacion_almacen, hoja_seguridad)
        VALUES (?, ?, ?, ?, ?)
    ''', (data.get('nombre'), data.get('clasificacion_riesgo'), data.get('fecha_caducidad'), data.get('ubicacion_almacen'), data.get('hoja_seguridad')))
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "id": item_id}), 201

@app.route('/api/quimicos/<int:id>', methods=['PUT'])
def update_quimicos(id):
    data = request.json
    conn = get_db_connection()
    conn.execute('''
        UPDATE quimicos SET nombre=?, clasificacion_riesgo=?, fecha_caducidad=?, ubicacion_almacen=?, hoja_seguridad=? WHERE id=?
    ''', (data.get('nombre'), data.get('clasificacion_riesgo'), data.get('fecha_caducidad'), data.get('ubicacion_almacen'), data.get('hoja_seguridad'), id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/quimicos/<int:id>', methods=['DELETE'])
def delete_quimicos(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM quimicos WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# --- DASHBOARD STATS ---
@app.route('/api/dashboard/stats', methods=['GET'])
def dashboard_stats():
    conn = get_db_connection()
    total_inventario = conn.execute('SELECT COUNT(*) FROM inventario').fetchone()[0]
    alertas_stock = conn.execute('SELECT COUNT(*) FROM inventario WHERE cantidad_actual <= stock_minimo').fetchone()[0]
    herramientas_prestadas = conn.execute('SELECT COUNT(*) FROM herramientas WHERE estatus = \'Prestada\'').fetchone()[0]
    
    # Químicos próximos a caducar
    is_postgres = bool(os.environ.get('DATABASE_URL'))
    if is_postgres:
        quim_q = "SELECT COUNT(*) FROM quimicos WHERE fecha_caducidad <= CURRENT_DATE + INTERVAL '30 days'"
    else:
        quim_q = 'SELECT COUNT(*) FROM quimicos WHERE fecha_caducidad <= date("now", "+30 days")'
        
    quimicos_caducos = conn.execute(quim_q).fetchone()[0]
    conn.close()
    return jsonify({
        "total_inventario": total_inventario,
        "alertas_stock": alertas_stock,
        "herramientas_prestadas": herramientas_prestadas,
        "quimicos_caducar": quimicos_caducos
    })

# --- DASHBOARD CHARTS DATA ---
@app.route('/api/dashboard/charts', methods=['GET'])
def dashboard_charts():
    conn = get_db_connection()

    # Bar chart: Stock actual vs Stock mínimo por producto
    inv_items = conn.execute('SELECT descripcion, cantidad_actual, stock_minimo FROM inventario ORDER BY id').fetchall()
    bar_labels = [r[0] if isinstance(r, (tuple, list)) else r['descripcion'] for r in inv_items]
    bar_actual = [r[1] if isinstance(r, (tuple, list)) else r['cantidad_actual'] for r in inv_items]
    bar_minimo = [r[2] if isinstance(r, (tuple, list)) else r['stock_minimo'] for r in inv_items]

    # Pie chart: Distribución por categoría de inventario
    cat_rows = conn.execute('SELECT COALESCE(categoria, \'Sin categoría\') as cat, COUNT(*) as total FROM inventario GROUP BY categoria').fetchall()
    pie_inv_labels = [r[0] if isinstance(r, (tuple, list)) else r['cat'] for r in cat_rows]
    pie_inv_values = [r[1] if isinstance(r, (tuple, list)) else r['total'] for r in cat_rows]

    # Pie chart: Estado de herramientas (En almacén vs Prestada)
    herr_rows = conn.execute('SELECT estatus, COUNT(*) as total FROM herramientas GROUP BY estatus').fetchall()
    pie_herr_labels = [r[0] if isinstance(r, (tuple, list)) else r['estatus'] for r in herr_rows]
    pie_herr_values = [r[1] if isinstance(r, (tuple, list)) else r['total'] for r in herr_rows]

    # Pie chart: Clasificación de riesgo de químicos
    quim_rows = conn.execute('SELECT clasificacion_riesgo, COUNT(*) as total FROM quimicos GROUP BY clasificacion_riesgo').fetchall()
    pie_quim_labels = [r[0] if isinstance(r, (tuple, list)) else r['clasificacion_riesgo'] for r in quim_rows]
    pie_quim_values = [r[1] if isinstance(r, (tuple, list)) else r['total'] for r in quim_rows]

    # Bar chart: EPP entregas por tipo
    epp_rows = conn.execute('SELECT tipo, COUNT(*) as total FROM epp GROUP BY tipo ORDER BY total DESC').fetchall()
    bar_epp_labels = [r[0] if isinstance(r, (tuple, list)) else r['tipo'] for r in epp_rows]
    bar_epp_values = [r[1] if isinstance(r, (tuple, list)) else r['total'] for r in epp_rows]

    conn.close()
    return jsonify({
        "inventario_bar": {"labels": bar_labels, "actual": bar_actual, "minimo": bar_minimo},
        "inventario_pie": {"labels": pie_inv_labels, "values": pie_inv_values},
        "herramientas_pie": {"labels": pie_herr_labels, "values": pie_herr_values},
        "quimicos_pie": {"labels": pie_quim_labels, "values": pie_quim_values},
        "epp_bar": {"labels": bar_epp_labels, "values": bar_epp_values}
    })

# --- CSV EXPORT (FLAT FILE, ISO 8601) ---
@app.route('/api/export/csv', methods=['GET'])
def export_csv():
    # Use Pandas directly against SQLAlchemy/DB connection.
    # To keep dependencies low for now and support both SQLite/Postgres natively without sqlalchemy plugin:
    conn = get_db_connection()
    is_postgres = bool(os.environ.get('DATABASE_URL'))
    
    # Postgres doesn't easily support JSON_OBJECT without explicit casting sometimes in union
    # We will fetch tables individually via pandas to assure compatibility across DB engines.
    
    # We must fetch the connection properly for pandas if it's psycopg2
    try:
        if is_postgres:
            # psycopg2 connection works fine with read_sql_query
            df_inv = pd.read_sql_query("SELECT id, sku, descripcion, categoria, proveedor, cantidad_actual, stock_minimo, created_at FROM inventario", conn)
            df_herr = pd.read_sql_query("SELECT id, nombre, estado, asignada_a, fecha_entrega, fecha_devolucion, estatus, created_at FROM herramientas", conn)
            df_epp = pd.read_sql_query("SELECT id, tipo, talla, empleado_receptor, fecha_entrega, firma, created_at FROM epp", conn)
            df_quim = pd.read_sql_query("SELECT id, nombre, clasificacion_riesgo, fecha_caducidad, ubicacion_almacen, hoja_seguridad, created_at FROM quimicos", conn)
        else:
            df_inv = pd.read_sql_query("SELECT * FROM inventario", conn)
            df_herr = pd.read_sql_query("SELECT * FROM herramientas", conn)
            df_epp = pd.read_sql_query("SELECT * FROM epp", conn)
            df_quim = pd.read_sql_query("SELECT * FROM quimicos", conn)
    except Exception as e:
        conn.close()
        return jsonify({"error": str(e)}), 500
    
    conn.close()
    
    # Process into unified flat structure
    df_list = []
    
    if not df_inv.empty:
        df_i = df_inv.copy()
        df_i['Modulo'] = 'Inventario'
        df_i['Metrica_Principal'] = df_i['cantidad_actual']
        df_i['Referencia_Principal'] = df_i['sku']
        df_i['Categoria'] = df_i['categoria']
        df_i['Datos_Adicionales'] = df_i[['descripcion','proveedor','stock_minimo']].apply(lambda x: x.to_json(), axis=1)
        df_list.append(df_i[['Modulo', 'id', 'Referencia_Principal', 'Categoria', 'Metrica_Principal', 'created_at', 'Datos_Adicionales']])
        
    if not df_herr.empty:
        df_h = df_herr.copy()
        df_h['Modulo'] = 'Herramientas'
        df_h['Metrica_Principal'] = df_h['estatus']
        df_h['Referencia_Principal'] = df_h['nombre']
        df_h['Categoria'] = df_h['estado']
        df_h['Datos_Adicionales'] = df_h[['asignada_a','fecha_entrega','fecha_devolucion']].apply(lambda x: x.to_json(), axis=1)
        df_list.append(df_h[['Modulo', 'id', 'Referencia_Principal', 'Categoria', 'Metrica_Principal', 'created_at', 'Datos_Adicionales']])
        
    if not df_epp.empty:
        df_e = df_epp.copy()
        df_e['Modulo'] = 'EPP'
        df_e['Metrica_Principal'] = df_e['tipo']
        df_e['Referencia_Principal'] = df_e['empleado_receptor']
        df_e['Categoria'] = df_e['talla']
        df_e['Datos_Adicionales'] = df_e[['fecha_entrega','firma']].apply(lambda x: x.to_json(), axis=1)
        df_list.append(df_e[['Modulo', 'id', 'Referencia_Principal', 'Categoria', 'Metrica_Principal', 'created_at', 'Datos_Adicionales']])
        
    if not df_quim.empty:
        df_q = df_quim.copy()
        df_q['Modulo'] = 'Quimicos'
        df_q['Metrica_Principal'] = df_q['clasificacion_riesgo']
        df_q['Referencia_Principal'] = df_q['nombre']
        df_q['Categoria'] = df_q['ubicacion_almacen']
        df_q['Datos_Adicionales'] = df_q[['fecha_caducidad','hoja_seguridad']].apply(lambda x: x.to_json(), axis=1)
        df_list.append(df_q[['Modulo', 'id', 'Referencia_Principal', 'Categoria', 'Metrica_Principal', 'created_at', 'Datos_Adicionales']])

    if not df_list:
        return Response("No data", mimetype="text/csv")

    df = pd.concat(df_list, ignore_index=True)
    df.rename(columns={'id': 'ID_Interno'}, inplace=True)
    
    # Asegurar timestamp formato ISO 8601
    df['Timestamp_ISO'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    df.drop(columns=['created_at'], inplace=True)
    
    # Reordenar columnas para limpiar archivo
    df = df[['Modulo', 'ID_Interno', 'Referencia_Principal', 'Categoria', 'Metrica_Principal', 'Timestamp_ISO', 'Datos_Adicionales']]
    
    # CSV to String
    out = io.StringIO()
    df.to_csv(out, index=False)
    out.seek(0)
    
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=base_de_datos_almacen.csv"}
    )

if __name__ == '__main__':
    app.run(debug=True, port=5000)
