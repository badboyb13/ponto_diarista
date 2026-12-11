import datetime
from flask import Flask, jsonify, redirect, render_template, request, url_for
import banco

app = Flask(__name__)
banco.criar_tabelas()


@app.route("/")
def index():
    hoje = datetime.date.today()
    ano = hoje.year
    mes_atual = hoje.month

    meses_ano = banco.montar_calendario_anual(ano)
    calendario_atual = meses_ano[mes_atual - 1]
    hora_atual = datetime.datetime.now().strftime("%H:%M")

    return render_template(
        "index.html",
        meses_ano=meses_ano,
        calendario_atual=calendario_atual,
        nome_mes_atual=banco.MESES_PT[mes_atual],
        ano=ano,
        mes_atual=mes_atual,
        mes_foco=mes_atual,
        hoje_iso=hoje.isoformat(),
        hoje_br=hoje.strftime("%d/%m/%Y"),
        dia_semana_hoje=banco.nome_dia_semana_pt(hoje),
        hora_atual=hora_atual,
    )


@app.route("/bater-ponto", methods=["POST"])
def bater_ponto():
    hoje_iso = datetime.date.today().isoformat()
    data_iso = request.form.get("data_iso", "").strip()
    hora_registro = request.form.get("hora_registro", "").strip()

    if not hora_registro:
        hora_registro = datetime.datetime.now().strftime("%H:%M")

    if data_iso == hoje_iso:
        banco.bater_ponto_hoje(data_iso=hoje_iso, hora_registro=hora_registro)

    return redirect(url_for("index"))


@app.route("/marcar-dia/<data_iso>", methods=["POST"])
def marcar_dia(data_iso):
    hora_registro = request.form.get("hora_registro", "").strip()
    try:
        banco.marcar_dia_trabalhado(data_iso=data_iso, hora_registro=hora_registro)
    except ValueError:
        pass
    return redirect(url_for("index"))


@app.route("/marcar-pago/<data_iso>", methods=["POST"])
def marcar_pago(data_iso):
    hora_registro = request.form.get("hora_registro", "").strip()
    try:
        banco.marcar_dia_pago(data_iso=data_iso, hora_registro=hora_registro)
    except ValueError:
        pass
    return redirect(url_for("index"))


@app.route("/desmarcar-pago/<data_iso>", methods=["POST"])
def desmarcar_pago(data_iso):
    try:
        banco.desmarcar_dia_pago(data_iso)
    except ValueError:
        pass
    return redirect(url_for("index"))


@app.route("/remover/<data_iso>", methods=["POST"])
def remover(data_iso):
    try:
        banco.remover_registro(data_iso)
    except ValueError:
        pass
    return redirect(url_for("index"))


@app.route("/api/calendario/<int:ano>/<int:mes>")
def api_calendario(ano, mes):
    if mes < 1 or mes > 12:
        return jsonify({"erro": "Mês inválido"}), 400
    return jsonify(banco.montar_calendario_mes(ano, mes))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=False, use_reloader=False)
