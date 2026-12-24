import os
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


def _ler_config_banco():
  if os.getenv("DB_HOST"):
    return {
        "username": os.getenv("DB_USERNAME", ""),
        "password": os.getenv("DB_PASSWORD", ""),
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "database": os.getenv("DB_DATABASE", ""),
    }

  config = st.secrets["database"]
  return {
      "username": config["username"],
      "password": config["password"],
      "host": config["host"],
      "port": int(config["port"]),
      "database": config["database"],
  }


@st.cache_resource
def conectar():
  config = _ler_config_banco()
  ssl_verify = os.getenv("DB_SSL_VERIFY", "true").lower() in (
      "1",
      "true",
      "yes",
  )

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