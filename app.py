import calendar
from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st
from sqlalchemy import text

from database import conectar

st.set_page_config(page_title="AutoManutenção", page_icon="🚗", layout="wide")

COMBUSTIVEIS = ["Flex", "Gasolina", "Etanol", "Diesel", "Híbrido", "Elétrico"]
TIPOS = [
    "Troca de óleo", "Revisão", "Freios", "Pneus e alinhamento",
    "Suspensão", "Elétrica", "Arrefecimento", "Correia", "Outro",
]
CATEGORIAS_DESPESA = [
    "Combustível", "IPVA", "Seguro", "Licenciamento", "Multa",
    "Estacionamento", "Lavagem", "Peças", "Outro",
]
UNIDADES = ["unidade", "litro", "par", "jogo", "metro", "kg"]
MESES = [
    "Todos", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]

CSS = """
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1200px; }

.marca {
    font-size: 1.25rem; font-weight: 700; color: #2563EB;
    display: flex; align-items: center; gap: 10px; height: 40px;
}
.avatar {
    width: 36px; height: 36px; border-radius: 50%; background: #DBEAFE;
    color: #2563EB; font-weight: 600; display: flex;
    align-items: center; justify-content: center; margin-left: auto;
}
.separador { border-bottom: 1px solid #E5E7EB; margin: 10px 0 18px 0; }

.titulo { font-size: 1.6rem; font-weight: 700; color: #111827; margin: 0; }

.metric {
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 12px;
    padding: 16px 18px; height: 120px; box-sizing: border-box;
    display: flex; justify-content: space-between; align-items: center; gap: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05); overflow: hidden;
}
.metric .texto { min-width: 0; flex: 1; }
.metric .l {
    font-size: 0.85rem; color: #6B7280;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.metric .v {
    font-size: 1.5rem; font-weight: 700; color: #111827; margin-top: 6px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.metric .ic {
    flex-shrink: 0; width: 44px; height: 44px; border: 1px solid #E5E7EB;
    border-radius: 10px; background: #FFFFFF; color: #111827;
    display: flex; align-items: center; justify-content: center;
}
.metric .ic svg { width: 22px; height: 22px; }

.car-head {
    height: 110px; border-radius: 10px;
    background: linear-gradient(135deg, #3B82F6, #1D4ED8);
    display: flex; align-items: center; justify-content: center; font-size: 2.6rem;
}
.car-nome {
    font-weight: 700; font-size: 1.05rem; color: #111827; margin-top: 12px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.car-sub { font-size: 0.85rem; color: #6B7280; margin-top: 2px; }
.linha {
    display: flex; justify-content: space-between; font-size: 0.9rem;
    margin-top: 10px; gap: 8px;
}
.linha span { color: #6B7280; }
.linha b { color: #111827; text-align: right; }
.linha b.destaque { color: #2563EB; }

.subtitulo { font-weight: 600; font-size: 1.05rem; color: #111827; margin: 18px 0 8px 0; }
.total { text-align: right; color: #6B7280; margin-top: 8px; }
.total b { color: #2563EB; font-size: 1.1rem; }

.lembrete-titulo { font-weight: 600; color: #111827; }
.lembrete-sub, .lembrete-prazo { font-size: 0.85rem; color: #6B7280; }
.badge {
    display: inline-block; padding: 2px 10px; border-radius: 999px;
    font-size: 0.8rem; font-weight: 600;
}
.badge-ok { background: #DCFCE7; color: #166534; }
.badge-atraso { background: #FEE2E2; color: #991B1B; }
.badge-feito { background: #E5E7EB; color: #374151; }

div[data-testid="stButton"] button { border-radius: 8px; font-weight: 500; min-height: 42px; }
"""

st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ---------- Formatação ----------

def brl(valor):
    return f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_km(valor):
    return f"{int(valor or 0):,}".replace(",", ".")


def fmt_data(d):
    return d.strftime("%d/%m/%Y") if d else "—"


def nome_carro(v):
    apelido = v.get("apelido")
    if isinstance(apelido, str) and apelido.strip():
        return apelido
    return f"{v['marca']} {v['modelo']}"


def rotulo_manutencao(m):
    return f"{fmt_data(m['data_manutencao'])} • {m['tipo']} • {nome_carro(m)}"


def anos_disponiveis():
    hoje = date.today()
    return [hoje.year, hoje.year - 1, hoje.year - 2]


def intervalo(ano, mes):
    if mes == 0:
        return date(ano, 1, 1), date(ano, 12, 31)
    ultimo = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, 1), date(ano, mes, ultimo)


def situacao_lembrete(l):
    if l["status"] != "Pendente":
        return "Concluído"
    atrasado = bool(l["data_prevista"] and l["data_prevista"] < date.today())
    atrasado = atrasado or bool(
        l["km_prevista"] and (l["km_atual"] or 0) >= l["km_prevista"]
    )
    return "Atrasado" if atrasado else "Em dia"


def prazo_lembrete(l):
    partes = []
    if l["data_prevista"]:
        partes.append(f"Até {fmt_data(l['data_prevista'])}")
    if l["km_prevista"]:
        partes.append(
            f"Em {fmt_km(l['km_prevista'])} km (atual: {fmt_km(l['km_atual'])} km)"
        )
    return " • ".join(partes) or "Sem prazo definido"


# ---------- Consultas (cache de 60 s) ----------

@st.cache_data(ttl=60)
def buscar_veiculos():
    with conectar().connect() as conn:
        linhas = conn.execute(text("""
            SELECT v.id, v.apelido, v.marca, v.modelo, v.placa, v.km_atual,
                   (SELECT MAX(m.data_manutencao) FROM manutencoes m
                     WHERE m.veiculo_id = v.id) AS ultima,
                   (SELECT COALESCE(SUM(m.valor_mao_obra), 0) FROM manutencoes m
                     WHERE m.veiculo_id = v.id) AS total
            FROM veiculos v
            WHERE v.ativo = TRUE
            ORDER BY v.marca, v.modelo
        """)).mappings().all()
    return [{**dict(l), "total": float(l["total"] or 0)} for l in linhas]


@st.cache_data(ttl=60)
def resumo():
    hoje = date.today()
    with conectar().connect() as conn:
        total = conn.execute(
            text("SELECT COUNT(*) FROM veiculos WHERE ativo = TRUE")
        ).scalar()
        gasto_mes = conn.execute(text("""
            SELECT COALESCE(SUM(valor_mao_obra), 0) FROM manutencoes
            WHERE YEAR(data_manutencao) = :a AND MONTH(data_manutencao) = :m
        """), {"a": hoje.year, "m": hoje.month}).scalar()
        gasto_ano = conn.execute(text("""
            SELECT COALESCE(SUM(valor_mao_obra), 0) FROM manutencoes
            WHERE YEAR(data_manutencao) = :a
        """), {"a": hoje.year}).scalar()
        lembretes = conn.execute(
            text("SELECT COUNT(*) FROM lembretes WHERE status = 'Pendente'")
        ).scalar()
    return int(total or 0), float(gasto_mes or 0), float(gasto_ano or 0), int(lembretes or 0)


@st.cache_data(ttl=60)
def buscar_manutencoes(veiculo_id=None, de=None, ate=None, limite=None):
    sql = """
        SELECT m.data_manutencao, m.quilometragem, m.tipo, m.descricao,
               m.oficina, m.valor_mao_obra, v.apelido, v.marca, v.modelo
        FROM manutencoes m
        JOIN veiculos v ON v.id = m.veiculo_id
        WHERE 1 = 1
    """
    params = {}
    if veiculo_id:
        sql += " AND m.veiculo_id = :vid"
        params["vid"] = veiculo_id
    if de:
        sql += " AND m.data_manutencao >= :de"
        params["de"] = de
    if ate:
        sql += " AND m.data_manutencao <= :ate"
        params["ate"] = ate
    sql += " ORDER BY m.data_manutencao DESC, m.quilometragem DESC"
    if limite:
        sql += " LIMIT :lim"
        params["lim"] = int(limite)
    with conectar().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


@st.cache_data(ttl=60)
def listar_manutencoes_para_link():
    with conectar().connect() as conn:
        linhas = conn.execute(text("""
            SELECT m.id, m.data_manutencao, m.tipo, v.apelido, v.marca, v.modelo
            FROM manutencoes m
            JOIN veiculos v ON v.id = m.veiculo_id
            ORDER BY m.data_manutencao DESC, m.id DESC
        """)).mappings().all()
    return [dict(l) for l in linhas]


@st.cache_data(ttl=60)
def buscar_despesas(veiculo_id=None, de=None, ate=None):
    sql = """
        SELECT d.data_despesa, d.categoria, d.descricao, d.valor,
               v.apelido, v.marca, v.modelo, m.tipo AS servico
        FROM despesas d
        JOIN veiculos v ON v.id = d.veiculo_id
        LEFT JOIN manutencoes m ON m.id = d.manutencao_id
        WHERE d.data_despesa BETWEEN :de AND :ate
    """
    params = {"de": de, "ate": ate}
    if veiculo_id:
        sql += " AND d.veiculo_id = :vid"
        params["vid"] = veiculo_id
    sql += " ORDER BY d.data_despesa DESC, d.id DESC"
    with conectar().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


@st.cache_data(ttl=60)
def buscar_lembretes():
    with conectar().connect() as conn:
        linhas = conn.execute(text("""
            SELECT l.id, l.descricao, l.data_prevista, l.km_prevista, l.status,
                   v.apelido, v.marca, v.modelo, v.km_atual
            FROM lembretes l
            JOIN veiculos v ON v.id = l.veiculo_id
            ORDER BY l.data_prevista IS NULL, l.data_prevista, l.km_prevista
        """)).mappings().all()
    return [dict(l) for l in linhas]


@st.cache_data(ttl=60)
def buscar_pecas():
    with conectar().connect() as conn:
        linhas = conn.execute(text("""
            SELECT id, nome, marca, codigo, unidade
            FROM pecas
            ORDER BY nome
        """)).mappings().all()
    return [dict(l) for l in linhas]


@st.cache_data(ttl=60)
def buscar_pecas_usadas():
    with conectar().connect() as conn:
        return pd.read_sql(text("""
            SELECT m.data_manutencao, m.tipo, v.apelido, v.marca, v.modelo,
                   p.nome, p.marca AS marca_peca, mp.quantidade, mp.valor_unitario
            FROM manutencao_pecas mp
            JOIN manutencoes m ON m.id = mp.manutencao_id
            JOIN veiculos v ON v.id = m.veiculo_id
            JOIN pecas p ON p.id = mp.peca_id
            ORDER BY m.data_manutencao DESC, p.nome
        """), conn)


# ---------- Componentes ----------

ICONES = {
    "carro": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 17h14M5 17a2 2 0 0 1-2-2v-4l2.5-5h13L21 11v4a2 2 0 0 1-2 2"/><circle cx="7.5" cy="17" r="1.5"/><circle cx="16.5" cy="17" r="1.5"/></svg>',
    "dinheiro": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/></svg>',
    "calendario": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg>',
    "sino": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/></svg>',
}


def cartao_metrica(coluna, rotulo, valor, icone):
    coluna.markdown(
        f'<div class="metric"><div class="texto">'
        f'<div class="l">{rotulo}</div>'
        f'<div class="v">{valor}</div></div>'
        f'<div class="ic">{ICONES[icone]}</div></div>',
        unsafe_allow_html=True,
    )


def mostrar_tabela(df):
    tabela = pd.DataFrame({
        "Data": pd.to_datetime(df["data_manutencao"]).dt.strftime("%d/%m/%Y"),
        "Carro": [nome_carro(r) for r in df.to_dict("records")],
        "Serviço": df["tipo"],
        "O que foi feito": df["descricao"],
        "Km": df["quilometragem"],
        "Oficina": df["oficina"].fillna("—"),
        "Mão de obra": df["valor_mao_obra"].astype(float),
    })
    st.dataframe(
        tabela,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Km": st.column_config.NumberColumn(format="%d"),
            "Mão de obra": st.column_config.NumberColumn(format="R$ %.2f"),
        },
    )


def cartao_carro(v):
    with st.container(border=True, height=330):
        st.markdown(
            f'<div class="car-head">🚗</div>'
            f'<div class="car-nome">{nome_carro(v)}</div>'
            f'<div class="car-sub">Placa: {v["placa"] or "sem placa"} • '
            f'{fmt_km(v["km_atual"])} km</div>'
            f'<div class="linha"><span>Última manutenção</span>'
            f'<b>{fmt_data(v["ultima"])}</b></div>'
            f'<div class="linha"><span>Mão de obra total</span>'
            f'<b class="destaque">{brl(v["total"])}</b></div>',
            unsafe_allow_html=True,
        )
        b1, b2 = st.columns(2)
        b1.button("Histórico", key=f"hist_{v['id']}", on_click=abrir_historico,
                  args=(v["id"],), use_container_width=True)
        b2.button("Manutenção", key=f"manut_{v['id']}", type="primary",
                  on_click=abrir_manutencao, args=(v["id"],), use_container_width=True)


# ---------- Ações (callbacks) ----------

def ir(pagina):
    st.session_state["pagina"] = pagina


def abrir_historico(veiculo_id):
    st.session_state["pagina"] = "historico"
    st.session_state["filtro_carro_hist"] = veiculo_id


def abrir_manutencao(veiculo_id):
    st.session_state["pagina"] = "nova_manutencao"
    st.session_state["manut_carro"] = veiculo_id


def concluir_lembrete(lembrete_id):
    with conectar().begin() as conn:
        conn.execute(
            text("UPDATE lembretes SET status = 'Concluído' WHERE id = :id"),
            {"id": lembrete_id},
        )
    st.cache_data.clear()


# ---------- Páginas existentes ----------

def pagina_visao():
    total, gasto_mes, gasto_ano, lembretes = resumo()

    t1, t2 = st.columns([5, 1.6], vertical_alignment="center")
    t1.markdown('<div class="titulo">Visão Geral</div>', unsafe_allow_html=True)
    t2.button("＋ Nova Manutenção", type="primary", on_click=ir,
              args=("nova_manutencao",), use_container_width=True)

    st.write("")
    m1, m2, m3, m4 = st.columns(4)
    cartao_metrica(m1, "Total de carros", total, "carro")
    cartao_metrica(m2, "Gasto no mês", brl(gasto_mes), "dinheiro")
    cartao_metrica(m3, "Gasto no ano", brl(gasto_ano), "calendario")
    cartao_metrica(m4, "Lembretes pendentes", lembretes, "sino")

    st.write("")

    veiculos = buscar_veiculos()
    ids = [None] + [v["id"] for v in veiculos]
    nomes = {v["id"]: nome_carro(v) for v in veiculos}
    anos = [None] + anos_disponiveis()

    f1, f2, f3 = st.columns([3, 2, 1.3])
    carro = f1.selectbox(
        "Filtrar por carro",
        ids,
        index=0,
        format_func=lambda i: "Todos os carros" if i is None else nomes[i],
        key="filtro_carro_dash",
    )
    mes = f2.selectbox(
        "Mês",
        range(13),
        index=0,
        format_func=lambda i: "Nenhum" if i == 0 else MESES[i],
        key="filtro_mes_dash",
    )
    ano = f3.selectbox(
        "Ano",
        anos,
        index=0,
        format_func=lambda a: "Nenhum" if a is None else str(a),
        key="filtro_ano_dash",
    )

    if carro is None and mes == 0 and ano is None:
        st.markdown('<div class="subtitulo">Últimas 5 manutenções</div>', unsafe_allow_html=True)
        df = buscar_manutencoes(limite=5)
    elif mes != 0:
        ano_ref = ano if ano is not None else date.today().year
        de, ate = intervalo(ano_ref, mes)
        st.markdown('<div class="subtitulo">Manutenções do mês</div>', unsafe_allow_html=True)
        df = buscar_manutencoes(veiculo_id=carro, de=de, ate=ate)
    elif ano is not None:
        de, ate = intervalo(ano, 0)
        st.markdown('<div class="subtitulo">Manutenções do ano</div>', unsafe_allow_html=True)
        df = buscar_manutencoes(veiculo_id=carro, de=de, ate=ate)
    else:
        st.markdown('<div class="subtitulo">Manutenções do veículo</div>', unsafe_allow_html=True)
        df = buscar_manutencoes(veiculo_id=carro)

    if df.empty:
        st.info("Nenhuma manutenção encontrada.")
    else:
        mostrar_tabela(df)


def pagina_carros():
    t1, t2 = st.columns([5, 1.6], vertical_alignment="center")
    t1.markdown('<div class="titulo">Meus Carros</div>', unsafe_allow_html=True)
    t2.button("＋ Cadastrar Carro", type="primary", on_click=ir,
              args=("cadastrar_carro",), use_container_width=True)

    st.write("")
    veiculos = buscar_veiculos()
    if not veiculos:
        st.info("Nenhum carro cadastrado ainda. Use o botão 'Cadastrar Carro'.")
        return

    for i in range(0, len(veiculos), 3):
        colunas = st.columns(3)
        for coluna, v in zip(colunas, veiculos[i:i + 3]):
            with coluna:
                cartao_carro(v)


def pagina_historico():
    st.markdown('<div class="titulo">Histórico de Manutenções</div>', unsafe_allow_html=True)
    st.write("")

    veiculos = buscar_veiculos()
    if not veiculos:
        st.info("Nenhum carro cadastrado ainda.")
        return

    ids = [None] + [v["id"] for v in veiculos]
    nomes = {v["id"]: nome_carro(v) for v in veiculos}

    f1, f2, f3 = st.columns([3, 2, 2])
    carro = f1.selectbox("Carro", ids,
                         format_func=lambda i: "Todos" if i is None else nomes[i],
                         key="filtro_carro_hist")
    de = f2.date_input("De", value=date(date.today().year, 1, 1), key="hist_de")
    ate = f3.date_input("Até", value=date.today(), key="hist_ate")

    df = buscar_manutencoes(veiculo_id=carro, de=de, ate=ate)
    if df.empty:
        st.info("Nenhuma manutenção encontrada para este filtro.")
        return

    mostrar_tabela(df)
    st.markdown(
        f'<div class="total">Total em mão de obra: <b>{brl(df["valor_mao_obra"].sum())}</b></div>',
        unsafe_allow_html=True,
    )


def pagina_cadastrar_carro():
    st.markdown('<div class="titulo">Cadastrar Novo Carro</div>', unsafe_allow_html=True)
    st.write("")

    with st.form("form_carro", clear_on_submit=True):
        c1, c2 = st.columns(2)
        marca = c1.text_input("Marca", placeholder="Ex.: Honda")
        modelo = c1.text_input("Modelo", placeholder="Ex.: Civic")
        apelido = c1.text_input("Apelido (opcional)", placeholder="Ex.: Carro da família")
        ano = c2.number_input("Ano de fabricação", min_value=1950, max_value=2035, value=2020)
        placa = c2.text_input("Placa", placeholder="ABC1D23")
        combustivel = c2.selectbox("Combustível", COMBUSTIVEIS)
        km = c2.number_input("Quilometragem atual", min_value=0, value=0, step=100)
        salvar = st.form_submit_button("Salvar carro", type="primary")

    if salvar:
        if not marca.strip() or not modelo.strip():
            st.error("Preencha marca e modelo.")
            return
        try:
            with conectar().begin() as conn:
                conn.execute(text("""
                    INSERT INTO veiculos
                    (apelido, marca, modelo, ano_fabricacao, placa, combustivel, km_atual)
                    VALUES (:apelido, :marca, :modelo, :ano, :placa, :combustivel, :km)
                """), {
                    "apelido": apelido.strip() or None,
                    "marca": marca.strip(),
                    "modelo": modelo.strip(),
                    "ano": ano,
                    "placa": placa.strip().upper() or None,
                    "combustivel": combustivel,
                    "km": km,
                })
            st.cache_data.clear()
            st.success("Carro cadastrado!")
        except Exception as erro:
            st.error("Não foi possível salvar. Verifique se a placa já não está cadastrada.")
            st.code(str(erro))


def pagina_nova_manutencao():
    st.markdown('<div class="titulo">Registrar Manutenção</div>', unsafe_allow_html=True)
    st.write("")

    veiculos = buscar_veiculos()
    if not veiculos:
        st.info("Cadastre um carro primeiro.")
        return

    por_id = {v["id"]: v for v in veiculos}

    with st.form("form_manutencao", clear_on_submit=True):
        c1, c2 = st.columns(2)
        veiculo_id = c1.selectbox("Carro", list(por_id.keys()),
                                  format_func=lambda i: nome_carro(por_id[i]),
                                  key="manut_carro")
        data_manutencao = c1.date_input("Data", value=date.today())
        tipo = c1.selectbox("Tipo de serviço", TIPOS)
        oficina = c1.text_input("Oficina ou mecânico", placeholder="Ex.: Auto Center Silva")
        km_servico = c2.number_input("Km no momento", min_value=0, value=0, step=100)
        valor = c2.number_input("Mão de obra (R$)", min_value=0.0, value=0.0, step=10.0)
        proxima_km = c2.number_input("Próxima revisão (km), 0 se não souber",
                                     min_value=0, value=0, step=1000)
        descricao = st.text_area("O que foi feito", placeholder="Ex.: troca de óleo 5W30 e filtro de ar")
        observacoes = st.text_area("Observações (opcional)")
        salvar = st.form_submit_button("Salvar manutenção", type="primary")

    if salvar:
        if not descricao.strip():
            st.error("Descreva o que foi feito no serviço.")
            return
        try:
            with conectar().begin() as conn:
                conn.execute(text("""
                    INSERT INTO manutencoes
                    (veiculo_id, data_manutencao, quilometragem, tipo, descricao,
                     oficina, valor_mao_obra, observacoes, proxima_km)
                    VALUES (:veiculo_id, :data, :km, :tipo, :descricao,
                            :oficina, :valor, :observacoes, :proxima_km)
                """), {
                    "veiculo_id": veiculo_id,
                    "data": data_manutencao,
                    "km": km_servico,
                    "tipo": tipo,
                    "descricao": descricao.strip(),
                    "oficina": oficina.strip() or None,
                    "valor": valor,
                    "observacoes": observacoes.strip() or None,
                    "proxima_km": proxima_km or None,
                })
                conn.execute(text("""
                    UPDATE veiculos SET km_atual = :km
                    WHERE id = :id AND km_atual < :km
                """), {"km": km_servico, "id": veiculo_id})
            st.cache_data.clear()
            st.success("Manutenção registrada!")
        except Exception as erro:
            st.error("Não foi possível salvar a manutenção.")
            st.code(str(erro))


# ---------- Novas páginas ----------

def pagina_despesas():
    st.markdown('<div class="titulo">Despesas</div>', unsafe_allow_html=True)
    st.write("")

    veiculos = buscar_veiculos()
    if not veiculos:
        st.info("Cadastre um carro primeiro.")
        return

    por_id = {v["id"]: v for v in veiculos}
    manuts = listar_manutencoes_para_link()
    mapa_manut = {m["id"]: m for m in manuts}

    aba1, aba2 = st.tabs(["Registrar despesa", "Lista de despesas"])

    with aba1:
        with st.form("form_despesa", clear_on_submit=True):
            c1, c2 = st.columns(2)
            veiculo_id = c1.selectbox("Carro", list(por_id.keys()),
                                      format_func=lambda i: nome_carro(por_id[i]))
            data_despesa = c1.date_input("Data", value=date.today())
            categoria = c1.selectbox("Categoria", CATEGORIAS_DESPESA)
            descricao = c2.text_input("Descrição", placeholder="Ex.: Gasolina no posto X")
            valor = c2.number_input("Valor (R$)", min_value=0.0, value=0.0, step=10.0)
            manut_id = c2.selectbox(
                "Vincular a uma manutenção (opcional)",
                [None] + list(mapa_manut.keys()),
                format_func=lambda i: "Nenhuma" if i is None else rotulo_manutencao(mapa_manut[i]),
            )
            salvar = st.form_submit_button("Salvar despesa", type="primary")

        if salvar:
            if valor <= 0:
                st.error("Informe um valor maior que zero.")
            else:
                try:
                    with conectar().begin() as conn:
                        conn.execute(text("""
                            INSERT INTO despesas
                            (veiculo_id, manutencao_id, data_despesa, categoria, descricao, valor)
                            VALUES (:veiculo_id, :manutencao_id, :data, :categoria, :descricao, :valor)
                        """), {
                            "veiculo_id": veiculo_id,
                            "manutencao_id": manut_id,
                            "data": data_despesa,
                            "categoria": categoria,
                            "descricao": descricao.strip() or None,
                            "valor": valor,
                        })
                    st.cache_data.clear()
                    st.success("Despesa registrada!")
                except Exception as erro:
                    st.error("Não foi possível salvar a despesa.")
                    st.code(str(erro))

    with aba2:
        f1, f2, f3 = st.columns([3, 2, 2])
        carro = f1.selectbox(
            "Carro", [None] + list(por_id.keys()),
            format_func=lambda i: "Todos" if i is None else nome_carro(por_id[i]),
            key="filtro_desp_carro",
        )
        de = f2.date_input("De", value=date(date.today().year, 1, 1), key="desp_de")
        ate = f3.date_input("Até", value=date.today(), key="desp_ate")

        df = buscar_despesas(carro, de, ate)
        if df.empty:
            st.info("Nenhuma despesa neste período.")
            return

        tabela = pd.DataFrame({
            "Data": pd.to_datetime(df["data_despesa"]).dt.strftime("%d/%m/%Y"),
            "Carro": [nome_carro(r) for r in df.to_dict("records")],
            "Categoria": df["categoria"],
            "Descrição": df["descricao"].fillna("—"),
            "Serviço vinculado": df["servico"].fillna("—"),
            "Valor": df["valor"].astype(float),
        })
        st.dataframe(
            tabela,
            hide_index=True,
            use_container_width=True,
            column_config={"Valor": st.column_config.NumberColumn(format="R$ %.2f")},
        )
        st.markdown(
            f'<div class="total">Total no período: <b>{brl(df["valor"].astype(float).sum())}</b></div>',
            unsafe_allow_html=True,
        )


def pagina_lembretes():
    st.markdown('<div class="titulo">Lembretes</div>', unsafe_allow_html=True)
    st.write("")

    veiculos = buscar_veiculos()
    if not veiculos:
        st.info("Cadastre um carro primeiro.")
        return

    por_id = {v["id"]: v for v in veiculos}

    aba1, aba2 = st.tabs(["Novo lembrete", "Meus lembretes"])

    with aba1:
        with st.form("form_lembrete", clear_on_submit=True):
            c1, c2 = st.columns(2)
            veiculo_id = c1.selectbox("Carro", list(por_id.keys()),
                                      format_func=lambda i: nome_carro(por_id[i]))
            descricao = c1.text_input("O que lembrar", placeholder="Ex.: Troca de óleo")
            tem_data = c2.checkbox("Lembrar por data", value=True)
            data_prevista = c2.date_input("Data prevista",
                                          value=date.today() + timedelta(days=180))
            tem_km = c2.checkbox("Lembrar por quilometragem", value=False)
            km_prevista = c2.number_input("Quilometragem prevista", min_value=0,
                                          value=0, step=1000)
            salvar = st.form_submit_button("Salvar lembrete", type="primary")

        if salvar:
            if not descricao.strip():
                st.error("Descreva o que você quer lembrar.")
            elif not tem_data and not tem_km:
                st.error("Escolha lembrar por data, por quilometragem ou pelos dois.")
            elif tem_km and km_prevista <= 0:
                st.error("Informe a quilometragem prevista.")
            else:
                try:
                    with conectar().begin() as conn:
                        conn.execute(text("""
                            INSERT INTO lembretes
                            (veiculo_id, descricao, data_prevista, km_prevista, status)
                            VALUES (:veiculo_id, :descricao, :data, :km, 'Pendente')
                        """), {
                            "veiculo_id": veiculo_id,
                            "descricao": descricao.strip(),
                            "data": data_prevista if tem_data else None,
                            "km": km_prevista if tem_km else None,
                        })
                    st.cache_data.clear()
                    st.success("Lembrete salvo!")
                except Exception as erro:
                    st.error("Não foi possível salvar o lembrete.")
                    st.code(str(erro))

    with aba2:
        filtro = st.radio("Mostrar", ["Pendentes", "Concluídos", "Todos"],
                          horizontal=True, key="filtro_lembretes")
        lembretes = buscar_lembretes()
        mostrados = 0

        for l in lembretes:
            if filtro == "Pendentes" and l["status"] != "Pendente":
                continue
            if filtro == "Concluídos" and l["status"] == "Pendente":
                continue
            mostrados += 1

            situacao = situacao_lembrete(l)
            classe = {"Em dia": "badge-ok", "Atrasado": "badge-atraso"}.get(situacao, "badge-feito")

            with st.container(border=True):
                c1, c2, c3 = st.columns([5, 3, 1.6], vertical_alignment="center")
                c1.markdown(
                    f'<div class="lembrete-titulo">{escape(l["descricao"])}</div>'
                    f'<div class="lembrete-sub">{escape(nome_carro(l))}</div>',
                    unsafe_allow_html=True,
                )
                c2.markdown(
                    f'<div class="lembrete-prazo">{prazo_lembrete(l)}</div>'
                    f'<span class="badge {classe}">{situacao}</span>',
                    unsafe_allow_html=True,
                )
                if l["status"] == "Pendente":
                    c3.button("Concluir", key=f"concluir_{l['id']}",
                              on_click=concluir_lembrete, args=(l["id"],),
                              use_container_width=True)

        if mostrados == 0:
            st.info("Nenhum lembrete nesta lista.")


def pagina_pecas():
    st.markdown('<div class="titulo">Peças</div>', unsafe_allow_html=True)
    st.write("")

    aba1, aba2, aba3 = st.tabs(["Cadastrar peça", "Vincular a manutenção", "Peças usadas"])

    with aba1:
        with st.form("form_peca", clear_on_submit=True):
            c1, c2 = st.columns(2)
            nome = c1.text_input("Nome da peça", placeholder="Ex.: Filtro de óleo")
            marca = c1.text_input("Marca", placeholder="Ex.: Tecfil")
            codigo = c2.text_input("Código / referência (opcional)")
            unidade = c2.selectbox("Unidade", UNIDADES)
            salvar = st.form_submit_button("Salvar peça", type="primary")

        if salvar:
            if not nome.strip():
                st.error("Informe o nome da peça.")
            else:
                try:
                    with conectar().begin() as conn:
                        conn.execute(text("""
                            INSERT INTO pecas (nome, marca, codigo, unidade)
                            VALUES (:nome, :marca, :codigo, :unidade)
                        """), {
                            "nome": nome.strip(),
                            "marca": marca.strip() or None,
                            "codigo": codigo.strip() or None,
                            "unidade": unidade,
                        })
                    st.cache_data.clear()
                    st.success("Peça cadastrada!")
                except Exception as erro:
                    st.error("Não foi possível salvar a peça.")
                    st.code(str(erro))

    with aba2:
        manuts = listar_manutencoes_para_link()
        pecas = buscar_pecas()
        if not manuts:
            st.info("Registre uma manutenção antes de vincular peças.")
        elif not pecas:
            st.info("Cadastre uma peça na aba anterior primeiro.")
        else:
            mapa_manut = {m["id"]: m for m in manuts}
            mapa_pecas = {p["id"]: p for p in pecas}
            with st.form("form_vinculo_peca", clear_on_submit=True):
                c1, c2 = st.columns(2)
                manut_id = c1.selectbox(
                    "Manutenção",
                    list(mapa_manut.keys()),
                    format_func=lambda i: rotulo_manutencao(mapa_manut[i]),
                )
                peca_id = c2.selectbox(
                    "Peça",
                    list(mapa_pecas.keys()),
                    format_func=lambda i: (
                        f"{mapa_pecas[i]['nome']}"
                        + (
                            f" ({mapa_pecas[i]['marca']})"
                            if mapa_pecas[i].get("marca")
                            else ""
                        )
                    ),
                )
                quantidade = c1.number_input(
                    "Quantidade", min_value=0.01, value=1.0, step=1.0
                )
                valor_unitario = c2.number_input(
                    "Valor unitário (R$)", min_value=0.0, value=0.0, step=5.0
                )
                vincular = st.form_submit_button("Vincular peça", type="primary")

            if vincular:
                try:
                    with conectar().begin() as conn:
                        conn.execute(
                            text("""
                                INSERT INTO manutencao_pecas
                                (manutencao_id, peca_id, quantidade, valor_unitario)
                                VALUES (:mid, :pid, :qtd, :vu)
                            """),
                            {
                                "mid": manut_id,
                                "pid": peca_id,
                                "qtd": quantidade,
                                "vu": valor_unitario,
                            },
                        )
                    st.cache_data.clear()
                    st.success("Peça vinculada à manutenção!")
                except Exception as erro:
                    st.error("Não foi possível vincular a peça.")
                    st.code(str(erro))

    with aba3:
        df_pecas = buscar_pecas_usadas()
        if df_pecas.empty:
            st.info("Nenhuma peça vinculada a manutenções ainda.")
        else:
            tabela_pecas = pd.DataFrame({
                "Data": pd.to_datetime(df_pecas["data_manutencao"]).dt.strftime("%d/%m/%Y"),
                "Carro": [nome_carro(r) for r in df_pecas.to_dict("records")],
                "Serviço": df_pecas["tipo"],
                "Peça": df_pecas["nome"],
                "Marca": df_pecas["marca_peca"].fillna("—"),
                "Qtd": df_pecas["quantidade"].astype(float),
                "Valor unit.": df_pecas["valor_unitario"].astype(float),
                "Subtotal": (
                    df_pecas["quantidade"].astype(float)
                    * df_pecas["valor_unitario"].astype(float)
                ),
            })
            st.dataframe(
                tabela_pecas,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Qtd": st.column_config.NumberColumn(format="%.2f"),
                    "Valor unit.": st.column_config.NumberColumn(format="R$ %.2f"),
                    "Subtotal": st.column_config.NumberColumn(format="R$ %.2f"),
                },
            )


# ---------- Navegação ----------

PAGINAS = {
    "visao": pagina_visao,
    "carros": pagina_carros,
    "historico": pagina_historico,
    "cadastrar_carro": pagina_cadastrar_carro,
    "nova_manutencao": pagina_nova_manutencao,
    "despesas": pagina_despesas,
    "lembretes": pagina_lembretes,
    "pecas": pagina_pecas,
}

if "pagina" not in st.session_state:
    st.session_state["pagina"] = "visao"

topo = st.columns([2.2, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 0.7], vertical_alignment="center")
topo[0].markdown('<div class="marca">🚗 AutoManutenção</div>', unsafe_allow_html=True)
topo[1].button("Visão Geral", on_click=ir, args=("visao",), use_container_width=True)
topo[2].button("Carros", on_click=ir, args=("carros",), use_container_width=True)
topo[3].button("Histórico", on_click=ir, args=("historico",), use_container_width=True)
topo[4].button("Despesas", on_click=ir, args=("despesas",), use_container_width=True)
topo[5].button("Lembretes", on_click=ir, args=("lembretes",), use_container_width=True)
topo[6].button("Peças", on_click=ir, args=("pecas",), use_container_width=True)
topo[7].markdown('<div class="avatar">A</div>', unsafe_allow_html=True)
st.markdown('<div class="separador"></div>', unsafe_allow_html=True)

pagina_atual = st.session_state.get("pagina", "visao")
PAGINAS.get(pagina_atual, pagina_visao)()