from sqlalchemy import text
from database import conectar

with conectar().connect() as conn:
    for linha in conn.execute(text("SELECT id, marca, modelo, placa FROM veiculos")):
        print(linha)