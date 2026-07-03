import requests
from flask import Flask, jsonify, render_template, request

from weather import get_weather

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/weather")
def weather():
    city = request.args.get("city", "").strip()
    if not city:
        return jsonify({"error": "Nome da cidade é obrigatório"}), 400

    try:
        data = get_weather(city)
    except requests.RequestException:
        return jsonify({"error": "Falha ao obter dados meteorológicos"}), 502

    if data is None:
        return jsonify({"error": "Cidade não encontrada"}), 404

    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True)
