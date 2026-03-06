import urllib.request
import json

base_url = "http://127.0.0.1:5000/api"

def post(endpoint, data):
    req = urllib.request.Request(f"{base_url}{endpoint}", 
                                 data=json.dumps(data).encode('utf-8'), 
                                 headers={'Content-Type': 'application/json'},
                                 method='POST')
    try:
        with urllib.request.urlopen(req) as f:
            print(f"POST {endpoint}:", f.read().decode('utf-8'))
    except Exception as e:
        print(f"Error POST {endpoint}:", e)

def put(endpoint, data):
    req = urllib.request.Request(f"{base_url}{endpoint}", 
                                 data=json.dumps(data).encode('utf-8'), 
                                 headers={'Content-Type': 'application/json'},
                                 method='PUT')
    try:
        with urllib.request.urlopen(req) as f:
            print(f"PUT {endpoint}:", f.read().decode('utf-8'))
    except Exception as e:
        print(f"Error PUT {endpoint}:", e)

print("--- INVENTARIO ---")
post("/inventario", {"sku": "SKU001", "descripcion": "Taladro", "categoria": "Herramienta", "proveedor": "Bosch", "cantidad_actual": 10, "stock_minimo": 5})
post("/inventario", {"sku": "SKU002", "descripcion": "Martillo", "categoria": "Herramienta", "proveedor": "Truper", "cantidad_actual": 2, "stock_minimo": 5}) # Alerta
post("/inventario", {"sku": "SKU003", "descripcion": "Destornillador", "categoria": "Herramienta", "proveedor": "Stanley", "cantidad_actual": 15, "stock_minimo": 10})

print("--- HERRAMIENTAS ---")
post("/herramientas", {"nombre": "Taladro Industrial", "estado": "Nueva"})
post("/herramientas", {"nombre": "Esmeriladora", "estado": "Desgastada"})
post("/herramientas", {"nombre": "Caladora", "estado": "Dañada"})
# Check-out
put("/herramientas/1", {"action": "checkout", "asignada_a": "Juan Perez", "fecha_entrega": "2026-03-06", "fecha_devolucion": "2026-03-10"})

print("--- EPP ---")
post("/epp", {"tipo": "Casco", "talla": "Unitalla", "empleado_receptor": "Pedro", "firma": "P.G.", "fecha_entrega": "2026-03-01"})
post("/epp", {"tipo": "Guantes Anticorte", "talla": "L", "empleado_receptor": "Maria", "firma": "M.M.", "fecha_entrega": "2026-03-05"})
post("/epp", {"tipo": "Lentes Seguridad", "talla": "Unitalla", "empleado_receptor": "Luis", "firma": "L.S.", "fecha_entrega": "2026-03-06"})

print("--- QUIMICOS ---")
post("/quimicos", {"nombre": "Alcohol Isopropílico", "clasificacion_riesgo": "Inflamable", "fecha_caducidad": "2027-12-31", "ubicacion_almacen": "Estante A1", "hoja_seguridad": "http://example.com/msds1"})
post("/quimicos", {"nombre": "Ácido Clorhídrico", "clasificacion_riesgo": "Corrosivo", "fecha_caducidad": "2028-05-15", "ubicacion_almacen": "Estante B2", "hoja_seguridad": "http://example.com/msds2"})
post("/quimicos", {"nombre": "Pintura Epóxica", "clasificacion_riesgo": "Tóxico", "fecha_caducidad": "2026-03-20", "ubicacion_almacen": "Estante C3", "hoja_seguridad": "http://example.com/msds3"}) # Alerta caducidad

print("--- TEST CSV EXPORT ---")
req = urllib.request.Request(f"{base_url}/export/csv", method='GET')
try:
    with urllib.request.urlopen(req) as f:
        csv_data = f.read().decode('utf-8')
        print("CSV Export Success. First 500 chars:")
        print(csv_data[:500])
except Exception as e:
    print(f"Error Exporting CSV:", e)
