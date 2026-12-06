import sqlite3
from pathlib import Path
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Controle Financeiro Familiar API")
DB_PATH = Path("financeiro.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS familias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                responsavel TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                familia_id INTEGER DEFAULT 1,
                descricao TEXT NOT NULL,
                tipo TEXT NOT NULL,
                categoria TEXT NOT NULL,
                valor REAL NOT NULL,
                data TEXT NOT NULL,
                FOREIGN KEY (familia_id) REFERENCES familias(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS metas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                familia_id INTEGER DEFAULT 1,
                nome TEXT NOT NULL,
                valor_alvo REAL NOT NULL,
                valor_atual REAL DEFAULT 0,
                prazo TEXT NOT NULL
            )
        """)


init_db()

# Serve o style.css estático
app.mount("/static", StaticFiles(directory="."), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    return Path("index.html").read_text(encoding="utf-8")


@app.post("/api/transacoes")
def criar_transacao(
    descricao: str = Form(...),
    tipo: str = Form(...),
    categoria: str = Form(...),
    valor: float = Form(...),
    data: str = Form(...),
):
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO transacoes (descricao, tipo, categoria, valor, data)
            VALUES (?, ?, ?, ?, ?)
            """,
            (descricao.strip(), tipo, categoria, valor, data),
        )
    return RedirectResponse(url="/", status_code=303)


@app.get("/api/resumo")
def obter_resumo(periodo: str = "2026-12"):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM transacoes WHERE data LIKE ? ORDER BY data DESC",
            (f"{periodo}%",),
        ).fetchall()

    transacoes = [dict(r) for r in rows]
    receitas = sum(t["valor"] for t in transacoes if t["tipo"] == "income")
    despesas = sum(t["valor"] for t in transacoes if t["tipo"] == "expense")
    guardado = sum(t["valor"] for t in transacoes if t["tipo"] in ("saving", "investment"))
    saldo = receitas - despesas - guardado

    return {
        "periodo": periodo,
        "receitas": receitas,
        "despesas": despesas,
        "guardado": guardado,
        "saldo": saldo,
        "transacoes": transacoes,
    }