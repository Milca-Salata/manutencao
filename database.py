import os
from pathlib import Path

import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


def _ler_config_banco():
    # 1. Tenta ler das variáveis de ambiente do Render
    # Aceita tanto DB_USERNAME/DB_DATABASE quanto DB_USER/DB_NAME
    host = os.getenv("DB_HOST")
    if host:
        username = os.getenv("DB_USERNAME") or os.getenv("DB_USER") or ""
        password = os.getenv("DB_PASSWORD") or ""
        port = int(os.getenv("DB_PORT", "3306"))
        database = os.getenv("DB_DATABASE") or os.getenv("DB_NAME") or ""
        return {
            "username": username,
            "password": password,
            "host": host,
            "port": port,
            "database": database,
        }

    # 2. Fallback para st.secrets em desenvolvimento local
    caminhos_secrets = [
        Path.home() / ".streamlit" / "secrets.toml",
        Path.cwd() / ".streamlit" / "secrets.toml",
    ]
    if any(p.is_file() for p in caminhos_secrets) and "database" in st.secrets:
        config = st.secrets["database"]
        return {
            "username": config.get("username") or config.get("user") or "",
            "password": config["password"],
            "host": config["host"],
            "port": int(config.get("port", 3306)),
            "database": config.get("database") or config.get("dbname") or "",
        }

    raise RuntimeError(
        "Configuração do banco não encontrada. No Render, vá em Environment e "
        "adicione: DB_HOST, DB_PORT, DB_USERNAME, DB_PASSWORD e DB_DATABASE."
    )


@st.cache_resource
def conectar():
    config = _ler_config_banco()
    ssl_verify = (
        os.getenv("DB_SSL_VERIFY") or os.getenv("DB_SSL") or "true"
    ).lower() in ("1", "true", "yes")

    url = URL.create(
        "mysql+mysqlconnector",
        username=config["username"],
        password=config["password"],
        host=config["host"],
        port=config["port"],
        database=config["database"],
        query={"charset": "utf8mb4"},
    )

    connect_args = {"connect_timeout": 30}
    if ssl_verify:
        connect_args["ssl_verify_cert"] = True
        connect_args["ssl_verify_identity"] = True

    return create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_size=3,
    )


def testar_conexao():
    engine = conectar()
    with engine.connect() as conn:
        return conn.execute(text("SELECT VERSION()")).scalar()