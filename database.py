import os
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


def _ler_config_banco():
    """Lê config do banco: st.secrets ou variáveis de ambiente."""
    # 1) Streamlit secrets (local / Render com secrets.toml)
    try:
        if "database" in st.secrets:
            cfg = st.secrets["database"]
            return {
                "host": cfg["host"],
                "port": int(cfg.get("port", 3306)),
                "username": cfg["username"],
                "password": cfg["password"],
                "database": cfg["database"],
                "ssl": str(cfg.get("ssl", "true")).lower() in ("1", "true", "yes"),
            }
    except Exception:
        pass

    # 2) Variáveis de ambiente (Render / Docker / etc.)
    host = os.environ.get("DB_HOST")
    if not host:
        raise RuntimeError(
            "Configuração do banco não encontrada. "
            "Defina st.secrets['database'] ou as variáveis "
            "DB_HOST, DB_USER, DB_PASSWORD, DB_NAME (e opcionalmente DB_PORT, DB_SSL)."
        )

    return {
        "host": host,
        "port": int(os.environ.get("DB_PORT", "3306")),
        "username": os.environ["DB_USER"],
        "password": os.environ["DB_PASSWORD"],
        "database": os.environ["DB_NAME"],
        "ssl": os.environ.get("DB_SSL", "true").lower() in ("1", "true", "yes"),
    }


@st.cache_resource
def conectar():
    config = _ler_config_banco()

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
    if config["ssl"]:
        connect_args["ssl_verify_cert"] = True
        connect_args["ssl_verify_identity"] = True
    else:
        # Alguns provedores usam SSL sem verificação estrita de identidade
        connect_args["ssl_disabled"] = False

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
