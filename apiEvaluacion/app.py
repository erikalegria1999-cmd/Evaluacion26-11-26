import os
import re
from dotenv import load_dotenv
import certifi
from flask import Flask, jsonify
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv()

app = Flask(__name__)
app.json.ensure_ascii = False

MONGODB_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("DB_NAME", "CURSOS_CTPI_2026_ERIK")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "APRENDICES_ALEGRIA")

if not MONGODB_URI:
    raise ValueError("Falta configurar MONGODB_URI en el archivo .env")

client = MongoClient(
    MONGODB_URI,
    tlsCAFile=certifi.where(),
    serverSelectionTimeoutMS=5000,
)
db = client[DB_NAME]
aprendices = db[COLLECTION_NAME]


def exact_ci_regex(value: str) -> dict:
    """Coincidencia exacta insensible a mayúsculas/minúsculas."""
    cleaned = str(value or "").strip()
    return {"$regex": f"^{re.escape(cleaned)}$", "$options": "i"}


@app.route("/api/cantidadAprendices", methods=["GET"])
def cantidad_aprendices():
    print("DB:", db.name, "| Colección:", aprendices.name)
    cantidad = aprendices.count_documents({})
    return jsonify({"CantidadAprendices": cantidad})

# 10.2. Cantidad de aprendices por nivel de formacion
@app.route("/api/cantidadAprendices/<nivel>", methods=["GET"])
def cantidad_por_nivel(nivel):
    filtro = {"NIVEL_DE_FORMACION": exact_ci_regex(nivel)}
    cantidad = aprendices.count_documents(filtro)
    return jsonify({
        "CantidadAprendices": cantidad,
        "Nivel de formación": nivel
    })
# 10.3. Listado de programas unicos por nivel de formacion
@app.route("/api/programas/<nivel>", methods=["GET"])
def programas_por_nivel(nivel):
    filtro = {"NIVEL_DE_FORMACION": exact_ci_regex(nivel)}
    programas = sorted([
        p for p in aprendices.distinct("PROGRAMA", filtro) if p
    ])
    return jsonify({
        "nivel de formación": nivel,
        "programas": programas
    })
# 10.4. Aprendices certificados por programa (sin _id)
@app.route("/api/certificados/<programa>", methods=["GET"])
def aprendices_certificados(programa): 
    filtro = {
        "PROGRAMA": exact_ci_regex(programa),
        "ESTADO_APRENDIZ": exact_ci_regex("Certificado")
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    datos = list(aprendices.find(filtro, proyeccion))
    return jsonify({
        "Aprendices_Certificados": datos,
        "Programa": programa
    })
# 10.5. Cantidad N de aprendices por Ficha en estado ordenados por apellido
@app.route("/api/porCertificar/<ficha>/<int:cantidad>", methods=["GET"])
def por_certificar(ficha, cantidad):
    filtro = {
        "FICHA": ficha,
        "ESTADO_APRENDIZ": exact_ci_regex("Por certificar")
    }
    if ficha.isdigit():
        filtro["FICHA"] = {"$in": [ficha, int(ficha)]}
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "PROGRAMA": 1,
        "IDENTIFICACION": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    datos = list(
        aprendices.find(filtro, proyeccion)
        .sort([("PRIMER_APELLIDO", -1), ("SEGUNDO_APELLIDO", -1)])
        .limit(cantidad)
    )
    return jsonify({
        "Cantidad de Aprendices por Certificar": datos
    })
    # 10.6. Aprendices de un programa con estado de ficha 
@app.route("/api/terminadaPorUnificacion/<programa>", methods=["GET"])
def terminada_por_unificacion(programa):
    programa_consulta = (
        "ANALISIS Y DESARROLLO DE SOFTWARE."
        if programa.strip().upper() == "ADSO"
        else programa
    )

    print("Total programa:", aprendices.count_documents({"PROGRAMA": exact_ci_regex(programa_consulta)}))
    print("Estados ficha en ese programa:", aprendices.distinct("ESTADO_FICHA", {"PROGRAMA": exact_ci_regex(programa_consulta)}))

    filtro = {
        "PROGRAMA": exact_ci_regex(programa_consulta),
        "ESTADO_FICHA": exact_ci_regex("Terminada por unificación")
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "NUMERO_DOCUMENTO": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    datos = list(aprendices.find(filtro, proyeccion))
    return jsonify({
        "Programa": programa,
        "Estado_Ficha": "Terminada por unificación",
        "Aprendices": datos
    })
    
    # 10.7. Aprendices del programa VISUALIZACION DE DATOS POWER BI
@app.route("/api/powerbi/aprendices", methods=["GET"])
def aprendices_powerbi():
    programa = "VISUALIZACION DE DATOS USANDO POWER BI"
    filtro = {"PROGRAMA": exact_ci_regex(programa)}
    proyeccion = {
        "_id": 0,
        "PROGRAMA": 1,
        "FICHA": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    datos = list(aprendices.find(filtro, proyeccion))
    return jsonify({
        "Programa": programa,
        "Aprendices": datos
    })
# 10.8. Cantidad de aprendices en VISUALIZACION DE DATOS USANDO POWER BI con estado Certificado
@app.route("/api/powerbi/certificados/cantidad", methods=["GET"])
def cantidad_certificados_powerbi():
    programa = "VISUALIZACION DE DATOS USANDO POWER BI"
    filtro = {
        "PROGRAMA": exact_ci_regex(programa),
        "ESTADO_APRENDIZ": exact_ci_regex("Certificado")
    }
    cantidad = aprendices.count_documents(filtro)
    return jsonify({
        "Programa": programa,
        "Estado": "Certificado",
        "CantidadAprendices": cantidad
    })
    
# 10.9. Aprendices de una ficha 3312932 filtrados por estado del aprendiz
@app.route("/api/porEstado/<ficha>/<estado>", methods=["GET"])
def por_estado(ficha, estado):
    filtro_ficha = {"$in": [ficha, int(ficha)]} if ficha.isdigit() else ficha
    filtro = {
        "FICHA": filtro_ficha,
        "ESTADO_APRENDIZ": exact_ci_regex(estado)
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "NOMBRE": 1,
        "PROGRAMA": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    datos = list(aprendices.find(filtro, proyeccion))
    return jsonify({
        "Aprendices": datos,
        "Estado de los Aprendices": estado,
        "Ficha": ficha
    })
    
# 10.10. Programas únicos cuyo nivel de formación es COMPLEMENTARIA VIRTUAL
@app.route("/api/programasComplementariaVirtual", methods=["GET"])
def programas_complementaria_virtual():
    nivel = "COMPLEMENTARIA VIRTUAL"
    filtro = {"NIVEL_DE_FORMACION": exact_ci_regex(nivel)}
    programas = sorted([
        p for p in aprendices.distinct("PROGRAMA", filtro) if p
    ])
    return jsonify({
        "nivel de formación": nivel,
        "programas": programas
    })



    

if __name__ == "__main__":
    try:
        client.admin.command("ping")
        print("Conexión a MongoDB exitosa.")
    except PyMongoError as exc:
        print(f"Advertencia: no se pudo verificar MongoDB al inicio: {exc}")

    app.run(host="127.0.0.1", port=5000, debug=True)