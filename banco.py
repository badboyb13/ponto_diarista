import calendar
import datetime
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "ponto_diarista.db"

MESES_PT = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro",
}


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def criar_tabelas():
    with conectar() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS registros_ponto (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_iso TEXT NOT NULL UNIQUE,
                dia_semana TEXT NOT NULL,
                hora_registro TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('trabalhado')),
                pago INTEGER NOT NULL DEFAULT 0,
                criado_em TEXT NOT NULL
            )
            """
        )
        colunas = [row["name"] for row in conn.execute("PRAGMA table_info(registros_ponto)").fetchall()]
        if "pago" not in colunas:
            conn.execute("ALTER TABLE registros_ponto ADD COLUMN pago INTEGER NOT NULL DEFAULT 0")
        conn.commit()


def nome_dia_semana_pt(data_obj: datetime.date) -> str:
    dias = [
        "Segunda-feira",
        "Terça-feira",
        "Quarta-feira",
        "Quinta-feira",
        "Sexta-feira",
        "Sábado",
        "Domingo",
    ]
    return dias[data_obj.weekday()]


def calcular_pascoa(ano: int) -> datetime.date:
    """Algoritmo de Meeus/Jones/Butcher para calcular o domingo de Páscoa."""
    a = ano % 19
    b = ano // 100
    c = ano % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(ano, mes, dia)


def feriados_nacionais(ano: int) -> dict[str, str]:
    """Retorna dicionário { 'YYYY-MM-DD': 'Nome do Feriado' }."""
    pascoa = calcular_pascoa(ano)
    carnaval = pascoa - datetime.timedelta(days=47)
    sexta_santa = pascoa - datetime.timedelta(days=2)
    corpus_christi = pascoa + datetime.timedelta(days=60)

    fixos = {
        f"{ano}-01-01": "Confraternização Universal",
        f"{ano}-04-21": "Tiradentes",
        f"{ano}-05-01": "Dia do Trabalho",
        f"{ano}-09-07": "Independência do Brasil",
        f"{ano}-10-12": "Nossa Senhora Aparecida",
        f"{ano}-11-02": "Finados",
        f"{ano}-11-15": "Proclamação da República",
        f"{ano}-11-20": "Dia Nacional de Zumbi e da Consciência Negra",
        f"{ano}-12-25": "Natal",
    }

    moveis = {
        carnaval.isoformat(): "Carnaval",
        sexta_santa.isoformat(): "Sexta-feira Santa",
        corpus_christi.isoformat(): "Corpus Christi",
    }

    fixos.update(moveis)
    return fixos


def bater_ponto_hoje(data_iso: str, hora_registro: str):
    data_obj = datetime.date.fromisoformat(data_iso)
    dia_semana = nome_dia_semana_pt(data_obj)
    agora_iso = datetime.datetime.now().isoformat(timespec="seconds")

    with conectar() as conn:
        conn.execute(
            """
            INSERT INTO registros_ponto (
                data_iso, dia_semana, hora_registro, status, pago, criado_em
            )
            VALUES (?, ?, ?, 'trabalhado', 0, ?)
            ON CONFLICT(data_iso) DO UPDATE SET
                dia_semana = excluded.dia_semana,
                hora_registro = excluded.hora_registro,
                status = 'trabalhado',
                criado_em = excluded.criado_em
            """,
            (data_iso, dia_semana, hora_registro, agora_iso),
        )
        conn.commit()


def marcar_dia_trabalhado(data_iso: str, hora_registro: str):
    """Marca qualquer data válida (YYYY-MM-DD) como trabalhada."""
    data_obj = datetime.date.fromisoformat(data_iso)
    dia_semana = nome_dia_semana_pt(data_obj)
    agora_iso = datetime.datetime.now().isoformat(timespec="seconds")
    hora_limpa = hora_registro.strip() or datetime.datetime.now().strftime("%H:%M")

    with conectar() as conn:
        conn.execute(
            """
            INSERT INTO registros_ponto (
                data_iso, dia_semana, hora_registro, status, pago, criado_em
            )
            VALUES (?, ?, ?, 'trabalhado', 0, ?)
            ON CONFLICT(data_iso) DO UPDATE SET
                dia_semana = excluded.dia_semana,
                hora_registro = excluded.hora_registro,
                status = 'trabalhado',
                criado_em = excluded.criado_em
            """,
            (data_obj.isoformat(), dia_semana, hora_limpa, agora_iso),
        )
        conn.commit()


def marcar_dia_pago(data_iso: str, hora_registro: str = ""):
    """Marca qualquer data válida (YYYY-MM-DD) como paga (funciona mesmo se estiver não trabalhado)."""
    data_obj = datetime.date.fromisoformat(data_iso)
    dia_semana = nome_dia_semana_pt(data_obj)
    agora_iso = datetime.datetime.now().isoformat(timespec="seconds")
    hora_limpa = hora_registro.strip() or datetime.datetime.now().strftime("%H:%M")

    with conectar() as conn:
        conn.execute(
            """
            INSERT INTO registros_ponto (
                data_iso, dia_semana, hora_registro, status, pago, criado_em
            )
            VALUES (?, ?, ?, 'trabalhado', 1, ?)
            ON CONFLICT(data_iso) DO UPDATE SET
                dia_semana = excluded.dia_semana,
                hora_registro = COALESCE(NULLIF(registros_ponto.hora_registro, ''), excluded.hora_registro),
                status = 'trabalhado',
                pago = 1,
                criado_em = excluded.criado_em
            """,
            (data_obj.isoformat(), dia_semana, hora_limpa, agora_iso),
        )
        conn.commit()


def desmarcar_dia_pago(data_iso: str):
    """Remove o status de pago da data, mantendo o registro como trabalhado."""
    data_obj = datetime.date.fromisoformat(data_iso)
    with conectar() as conn:
        conn.execute(
            """
            UPDATE registros_ponto
            SET pago = 0
            WHERE data_iso = ?
            """,
            (data_obj.isoformat(),),
        )
        conn.commit()


def remover_registro(data_iso: str):
    data_obj = datetime.date.fromisoformat(data_iso)
    with conectar() as conn:
        conn.execute("DELETE FROM registros_ponto WHERE data_iso = ?", (data_obj.isoformat(),))
        conn.commit()


def listar_registros_ano(ano: int) -> dict[str, dict]:
    inicio = f"{ano:04d}-01-01"
    fim = f"{ano + 1:04d}-01-01"
    with conectar() as conn:
        rows = conn.execute(
            """
            SELECT * FROM registros_ponto
            WHERE data_iso >= ? AND data_iso < ?
            ORDER BY data_iso ASC
            """,
            (inicio, fim),
        ).fetchall()

    return {row["data_iso"]: dict(row) for row in rows}


def montar_calendario_mes(
    ano: int,
    mes: int,
    registros_ano: dict[str, dict] | None = None,
    feriados_ano: dict[str, str] | None = None,
) -> dict:
    """Monta os dados de um mês (vermelho por padrão, verde quando trabalhado, azul quando pago)."""
    cal = calendar.Calendar(firstweekday=0)  # Segunda a Domingo
    semanas_raw = cal.monthdatescalendar(ano, mes)

    if registros_ano is None:
        registros_ano = listar_registros_ano(ano)
    if feriados_ano is None:
        feriados_ano = feriados_nacionais(ano)

    prefixo_mes = f"{ano:04d}-{mes:02d}-"
    semanas = []
    total_trabalhados = 0
    total_nao_trabalhados = 0
    total_pendentes = 0
    feriados_do_mes = []
    registros_do_mes = []

    for iso, reg in registros_ano.items():
        if iso.startswith(prefixo_mes) and reg["status"] == "trabalhado":
            d_reg = datetime.date.fromisoformat(iso)
            registros_do_mes.append(
                {
                    "data_iso": iso,
                    "dia": d_reg.day,
                    "dia_semana": reg["dia_semana"],
                    "hora_registro": reg["hora_registro"],
                    "pago": bool(reg.get("pago", 0)),
                }
            )

    for semana in semanas_raw:
        dias_semana = []
        for d in semana:
            iso = d.isoformat()
            no_mes = d.month == mes
            reg = registros_ano.get(iso)
            feriado_nome = feriados_ano.get(iso)
            pago = bool(reg and reg["status"] == "trabalhado" and reg.get("pago", 0))

            if no_mes and feriado_nome:
                feriados_do_mes.append(
                    {
                        "data_iso": iso,
                        "dia": d.day,
                        "dia_semana": nome_dia_semana_pt(d),
                        "nome": feriado_nome,
                    }
                )

            if reg and reg["status"] == "trabalhado":
                cor_classe = "azul" if pago else "verde"
                trabalhado = True
                if no_mes:
                    total_trabalhados += 1
                    if not pago:
                        total_pendentes += 1
            else:
                cor_classe = "vermelho"
                trabalhado = False
                pago = False
                if no_mes:
                    total_nao_trabalhados += 1

            dias_semana.append(
                {
                    "data_iso": iso,
                    "dia": d.day,
                    "no_mes": no_mes,
                    "dia_semana": nome_dia_semana_pt(d),
                    "registro": reg,
                    "trabalhado": trabalhado,
                    "pago": pago,
                    "cor": cor_classe,
                    "feriado": feriado_nome,
                }
            )
        semanas.append(dias_semana)

    return {
        "ano": ano,
        "mes": mes,
        "nome_mes": MESES_PT[mes],
        "semanas": semanas,
        "total_trabalhados": total_trabalhados,
        "total_pendentes": total_pendentes,
        "total_nao_trabalhados": total_nao_trabalhados,
        "feriados_do_mes": feriados_do_mes,
        "registros_do_mes": registros_do_mes,
    }


def montar_calendario_anual(ano: int) -> list[dict]:
    """Monta todos os 12 meses do ano para a rolagem horizontal."""
    registros_ano = listar_registros_ano(ano)
    feriados_ano = feriados_nacionais(ano)
    return [
        montar_calendario_mes(ano, m, registros_ano=registros_ano, feriados_ano=feriados_ano)
        for m in range(1, 13)
    ]
