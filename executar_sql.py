import sys
from sqlalchemy import text
from database import conectar

arquivo = sys.argv[1]
with open(arquivo, encoding="utf-8") as f:
    comandos = [c.strip() for c in f.read().split(";") if c.strip()]

engine = conectar()
with engine.begin() as conn:
    for comando in comandos:
        conn.execute(text(comando))
    tabelas = conn.execute(text("SHOW TABLES")).fetchall()

print("Comandos executados com sucesso.")
print("Tabelas:", [t[0] for t in tabelas])