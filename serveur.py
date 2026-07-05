from flask import Flask, request, render_template_string, jsonify, redirect, url_for, session
from datetime import datetime

app = Flask(__name__)
app.secret_key = "CLE_SECRETE_SUPER_SECURISEE_UNIKOL"

# Identifiants du Dashboard
ADMIN_USER = "admin_esi"
ADMIN_PASSWORD = "UNIKOL_Securite_2026"

# === SÉCURITÉ AJOUTÉE : CLÉ D'API POUR LA BARRIÈRE ===
CLE_API_VALIDE = "UNIKOL_SECRET_API_KEY_2026"

historique_alertes = []

HTML_LOGIN = """
<!DOCTYPE html>
<html>
<head>
    <title>Connexion - Sécurité ESI</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; background-color: #2c3e50; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .login-card { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.3); width: 300px; }
        h2 { text-align: center; color: #333; }
        input { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
        button { width: 100%; padding: 10px; background: #2980b9; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
        button:hover { background: #3498db; }
        .error { color: red; font-size: 0.9em; text-align: center; }
    </style>
</head>
<body>
    <div class="login-card">
        <h2>Connexion Admin</h2>
        {% if erreur %} <p class="error">{{ erreur }}</p> {% endif %}
        <form method="POST" action="/login">
            <input type="text" name="username" placeholder="Nom d'utilisateur" required>
            <input type="password" name="password" placeholder="Mot de passe" required>
            <button type="submit">Se connecter</button>
        </form>
    </div>
</body>
</html>
"""

HTML_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
    <title>UNIKOL - Dashboard Sécurité ESI</title>
    <meta charset="utf-8">
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; background-color: #f4f6f9; margin: 0; padding: 20px; }
        .container { max-width: 900px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #2980b9; padding-bottom: 10px; }
        h1 { color: #2c3e50; margin: 0; }
        .btn-logout { background: #e74c3c; color: white; padding: 8px 15px; border-radius: 4px; text-decoration: none; font-weight: bold; }
        .alert-box { background-color: #e74c3c; color: white; padding: 15px; border-radius: 5px; margin-top: 20px; font-weight: bold; animation: clignote 1.5s infinite; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #34495e; color: white; }
        tr:nth-child(even) { background-color: #f9f9f9; }
        .status-badge { padding: 5px 10px; border-radius: 4px; font-size: 0.9em; font-weight: bold; }
        .badge-intrus { background-color: #e74c3c; color: white; }
        @keyframes clignote { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
    </style>
    <meta http-equiv="refresh" content="5">
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>ESI - Contrôle à Distance</h1>
            <a href="/logout" class="btn-logout">Déconnexion</a>
        </div>
        
        {% if alertes and alertes[0].statut == "INCONNU / INTRUS" %}
        <div class="alert-box">⚠️ ALERTE : Une tentative d'intrusion a été détectée à la barrière !</div>
        {% endif %}

        <h3>Journal des accès en temps réel</h3>
        <table>
            <tr>
                <th>Horodatage</th>
                <th>Événement / Identité</th>
                <th>Statut Réseau</th>
            </tr>
            {% for alerte in alertes %}
            <tr>
                <td>{{ alerte.heure }}</td>
                <td>{{ alerte.identite }}</td>
                <td><span class="status-badge badge-intrus">{{ alerte.statut }}</span></td>
            </tr>
            {% else %}
            <tr>
                <td colspan="3" style="text-align: center; color: #7f8c8d;">Aucun mouvement détecté pour le moment.</td>
            </tr>
            {% endfor %}
        </table>
    </div>
</body>
</html>
"""

@app.route('/')
def dashboard():
    if 'connecte' not in session:
        return redirect(url_for('login'))
    return render_template_string(HTML_DASHBOARD, alertes=historique_alertes)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USER and password == ADMIN_PASSWORD:
            session['connecte'] = True
            return redirect(url_for('dashboard'))
        else:
            return render_template_string(HTML_LOGIN, erreur="Identifiants incorrects !")
    return render_template_string(HTML_LOGIN, erreur=None)

@app.route('/logout')
def logout():
    session.pop('connecte', None)
    return redirect(url_for('login'))

# --- DISPOSITIF DE SÉCURITÉ SUR L'API ---
@app.route('/api/alerte', methods=['POST'])
def recevoir_alerte():
    # On extrait la clé d'API envoyée dans les en-têtes HTTP de la requête
    cle_recue = request.headers.get("X-API-KEY")
    
    # Si la clé n'est pas fournie ou est incorrecte -> REJET DE L'INTRUS LOGIQUE
    if cle_recue != CLE_API_VALIDE:
        return jsonify({"error": "Authentification API échouée. Accès refusé."}), 403

    donnees = request.get_json()
    if donnees:
        nouvelle_alerte = {
            "heure": donnees.get("heure"),
            "identite": donnees.get("identite"),
            "statut": donnees.get("statut")
        }
        historique_alertes.insert(0, nouvelle_alerte)
        return jsonify({"message": "Alerte reçue et authentifiée sur le Cloud UNIKOL"}), 200
    return jsonify({"error": "Données invalides"}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)