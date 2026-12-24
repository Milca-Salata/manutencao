import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


@st.cache_resource
def conectar():
    config = st.secrets["database"]
    url = URL.create(
        "mysql+mysqlconnector",
        username=config["username"],
        password=config["password"],
        host=config["host"],
        port=int(config["port"]),
        database=config["database"],
        query={"charset": "utf8mb4"},
    )
    return create_engine(
        url,
        connect_args={
            "ssl_verify_cert": True,
            "ssl_verify_identity": True,
            "connect_timeout": 30,
        },
        pool_pre_ping=True,
        pool_size=3,
    )


def testar_conexao():
    engine = conectar()
    with engine.connect() as conn:
        return conn.execute(text("SELECT VERSION()")).scalar()