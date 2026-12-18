# Test du déclenchement automatique
from datetime import date, datetime
from prometheus_flask_exporter import PrometheusMetrics
from flask import Flask, jsonify, redirect, request, send_from_directory, session
from werkzeug.security import check_password_hash

import db
from dao import admin_dao
from dao import departement_dao as dao
from dao import filiere_dao
from dao import module_dao
from dao import element_module_dao
# ilyass12
app = Flask(__name__, static_folder="static", static_url_path="/static")
metrics = PrometheusMetrics(app)
app.secret_key = "change-moi-en-production"   # nécessaire pour la session (cookie signé)
db.init_db()


# ------------------------- Pages (interface) -------------------------
@app.get("/")
def accueil():
    return redirect("/departements" if session.get("admin") else "/login")


@app.get("/login")
def page_login():
    if session.get("admin"):
        return redirect("/departements")
    return send_from_directory(app.static_folder, "login.html")


@app.get("/departements")
def page_departements():
    if not session.get("admin"):
        return redirect("/login")
    return send_from_directory(app.static_folder, "departements.html")


@app.get("/filieres")
def page_filieres():
    if not session.get("admin"):
        return redirect("/login")
    return send_from_directory(app.static_folder, "filieres.html")


@app.get("/modules")
def page_modules():
    if not session.get("admin"):
        return redirect("/login")
    return send_from_directory(app.static_folder, "modules.html")


@app.get("/elements")
def page_elements():
    if not session.get("admin"):
        return redirect("/login")
    return send_from_directory(app.static_folder, "elements.html")


# ------------------------- Authentification -------------------------
@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    login_saisi = str(data.get("login") or "").strip()
    mdp = str(data.get("mot_de_passe") or "")

    erreurs = {}
    if not login_saisi:
        erreurs["login"] = "L'identifiant est obligatoire."
    if not mdp:
        erreurs["mot_de_passe"] = "Le mot de passe est obligatoire."
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400

    admin = admin_dao.trouver_par_login(login_saisi)
    if admin is None or not check_password_hash(admin["mot_de_passe"], mdp):
        return jsonify({"erreur": "Identifiant ou mot de passe incorrect."}), 401

    session.clear()
    session["admin"] = admin["login"]
    return jsonify({"login": admin["login"]})


@app.post("/api/logout")
def logout():
    session.clear()
    return "", 204


@app.get("/api/me")
def moi():
    if not session.get("admin"):
        return jsonify({"erreur": "Non connecté."}), 401
    return jsonify({"login": session["admin"]})


# Toute l'API (sauf le login) exige d'être connecté
@app.before_request
def proteger_api():
    if (request.path.startswith("/api/") and request.method != "OPTIONS"
            and request.path not in ("/api/login", "/api/logout")
            and not session.get("admin")):
        return jsonify({"erreur": "Authentification requise."}), 401


# Autorise le frontend (autre port/serveur) à appeler l'API
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return resp


def valider(data, id_exclu=None):
    """Retourne (données nettoyées, erreurs par champ)."""
    data = data if isinstance(data, dict) else {}
    propre = {c: str(data.get(c) or "").strip() for c in ("nom", "date_creation", "specialite")}
    erreurs = {}

    if not propre["nom"]:
        erreurs["nom"] = "Le nom est obligatoire."
    elif len(propre["nom"]) > 100:
        erreurs["nom"] = "Le nom ne doit pas dépasser 100 caractères."
    elif dao.nom_existe(propre["nom"], id_exclu):
        erreurs["nom"] = "Un département portant ce nom existe déjà."

    if not propre["date_creation"]:
        erreurs["date_creation"] = "La date de création est obligatoire."
    else:
        try:
            datetime.strptime(propre["date_creation"], "%Y-%m-%d")
        except ValueError:
            erreurs["date_creation"] = "Date invalide (format AAAA-MM-JJ)."

    if not propre["specialite"]:
        erreurs["specialite"] = "La spécialité est obligatoire."
    elif len(propre["specialite"]) > 100:
        erreurs["specialite"] = "La spécialité ne doit pas dépasser 100 caractères."

    return propre, erreurs


def introuvable():
    return jsonify({"erreur": "Département introuvable."}), 404


@app.get("/api/departements")
def liste():
    return jsonify(dao.lister())


@app.get("/api/departements/<int:id_dep>")          # préremplir le formulaire (S2)
def detail(id_dep):
    dep = dao.trouver(id_dep)
    return jsonify(dep) if dep else introuvable()


@app.post("/api/departements")                      # S1
def creer():
    payload = request.get_json(silent=True)
    payload = dict(payload) if isinstance(payload, dict) else {}
    payload["date_creation"] = date.today().isoformat()   # date automatique (jour de la création)
    data, erreurs = valider(payload)
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    new_id = dao.inserer(**data)
    return jsonify(dao.trouver(new_id)), 201


@app.put("/api/departements/<int:id_dep>")          # S2
def modifier(id_dep):
    existant = dao.trouver(id_dep)
    if existant is None:
        return introuvable()
    payload = request.get_json(silent=True)
    payload = dict(payload) if isinstance(payload, dict) else {}
    payload["date_creation"] = existant["date_creation"]   # la date de création ne change jamais
    data, erreurs = valider(payload, id_exclu=id_dep)
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    dao.mettre_a_jour(id_dep, **data)
    return jsonify(dao.trouver(id_dep))


@app.delete("/api/departements/<int:id_dep>")       # S3
def supprimer(id_dep):
    if dao.trouver(id_dep) is None:
        return introuvable()
    if filiere_dao.compter_par_departement(id_dep) > 0:
        return jsonify({"erreur": "Impossible de supprimer : des filières sont rattachées à ce département."}), 409
    dao.supprimer(id_dep)
    return "", 204


# ======================= FILIÈRES =======================
def valider_filiere(data, id_exclu=None):
    """Retourne (données nettoyées, erreurs par champ)."""
    data = data if isinstance(data, dict) else {}
    nom = str(data.get("nom") or "").strip()
    erreurs = {}

    try:
        id_dep = int(data.get("id_departement"))
    except (TypeError, ValueError):
        id_dep = None

    if not nom:
        erreurs["nom"] = "Le nom est obligatoire."
    elif len(nom) > 100:
        erreurs["nom"] = "Le nom ne doit pas dépasser 100 caractères."

    if id_dep is None:
        erreurs["id_departement"] = "Le département est obligatoire."
    elif dao.trouver(id_dep) is None:
        erreurs["id_departement"] = "Ce département n'existe pas."

    if not erreurs and filiere_dao.nom_existe(nom, id_dep, id_exclu):
        erreurs["nom"] = "Une filière portant ce nom existe déjà dans ce département."

    return {"nom": nom, "id_departement": id_dep}, erreurs


def filiere_introuvable():
    return jsonify({"erreur": "Filière introuvable."}), 404


@app.get("/api/filieres")
def liste_filieres():
    return jsonify(filiere_dao.lister(request.args.get("id_departement", type=int)))


@app.get("/api/filieres/<int:id_fil>")
def detail_filiere(id_fil):
    fil = filiere_dao.trouver(id_fil)
    return jsonify(fil) if fil else filiere_introuvable()


@app.post("/api/filieres")
def creer_filiere():
    data, erreurs = valider_filiere(request.get_json(silent=True))
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    new_id = filiere_dao.inserer(**data)
    return jsonify(filiere_dao.trouver(new_id)), 201


@app.put("/api/filieres/<int:id_fil>")
def modifier_filiere(id_fil):
    if filiere_dao.trouver(id_fil) is None:
        return filiere_introuvable()
    data, erreurs = valider_filiere(request.get_json(silent=True), id_exclu=id_fil)
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    filiere_dao.mettre_a_jour(id_fil, **data)
    return jsonify(filiere_dao.trouver(id_fil))


@app.delete("/api/filieres/<int:id_fil>")
def supprimer_filiere(id_fil):
    if filiere_dao.trouver(id_fil) is None:
        return filiere_introuvable()
    if module_dao.compter_par_filiere(id_fil) > 0:
        return jsonify({"erreur": "Impossible de supprimer : des modules sont rattachés à cette filière."}), 409
    filiere_dao.supprimer(id_fil)
    return "", 204


# ======================= MODULES (Sprint 3) =======================
def valider_module(data, id_exclu=None):
    """Retourne (données nettoyées, erreurs par champ)."""
    data = data if isinstance(data, dict) else {}
    nom = str(data.get("nom") or "").strip()
    description = str(data.get("description") or "").strip()
    erreurs = {}

    try:
        id_fil = int(data.get("id_filiere"))
    except (TypeError, ValueError):
        id_fil = None

    if not nom:
        erreurs["nom"] = "Le nom est obligatoire."
    elif len(nom) > 100:
        erreurs["nom"] = "Le nom ne doit pas dépasser 100 caractères."

    if not description:
        erreurs["description"] = "La description est obligatoire."

    if id_fil is None:
        erreurs["id_filiere"] = "La filière est obligatoire."
    elif filiere_dao.trouver(id_fil) is None:
        erreurs["id_filiere"] = "Cette filière n'existe pas."

    if not erreurs and module_dao.nom_existe(nom, id_fil, id_exclu):
        erreurs["nom"] = "Un module portant ce nom existe déjà dans cette filière."

    return {"nom": nom, "description": description, "id_filiere": id_fil}, erreurs


def module_introuvable():
    return jsonify({"erreur": "Module introuvable."}), 404


@app.get("/api/modules")
def liste_modules():
    return jsonify(module_dao.lister(request.args.get("id_filiere", type=int)))


@app.get("/api/modules/<int:id_mod>")               # préremplir le formulaire (S8)
def detail_module(id_mod):
    mod = module_dao.trouver(id_mod)
    return jsonify(mod) if mod else module_introuvable()


@app.post("/api/modules")                           # S7
def creer_module():
    data, erreurs = valider_module(request.get_json(silent=True))
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    new_id = module_dao.inserer(**data)
    return jsonify(module_dao.trouver(new_id)), 201


@app.put("/api/modules/<int:id_mod>")               # S8
def modifier_module(id_mod):
    if module_dao.trouver(id_mod) is None:
        return module_introuvable()
    data, erreurs = valider_module(request.get_json(silent=True), id_exclu=id_mod)
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    module_dao.mettre_a_jour(id_mod, **data)
    return jsonify(module_dao.trouver(id_mod))


@app.delete("/api/modules/<int:id_mod>")            # S9
def supprimer_module(id_mod):
    if module_dao.trouver(id_mod) is None:
        return module_introuvable()
    if element_module_dao.compter_par_module(id_mod) > 0:
        return jsonify({"erreur": "Impossible de supprimer : des éléments de module sont rattachés à ce module."}), 409
    module_dao.supprimer(id_mod)
    return "", 204


# ======================= ÉLÉMENTS DE MODULE (Sprint 4) =======================
def valider_element(data, id_exclu=None):
    """Retourne (données nettoyées, erreurs par champ)."""
    data = data if isinstance(data, dict) else {}
    nom = str(data.get("nom") or "").strip()
    description = str(data.get("description") or "").strip()
    erreurs = {}

    try:
        id_mod = int(data.get("id_module"))
    except (TypeError, ValueError):
        id_mod = None

    if not nom:
        erreurs["nom"] = "Le nom est obligatoire."
    elif len(nom) > 100:
        erreurs["nom"] = "Le nom ne doit pas dépasser 100 caractères."

    if not description:
        erreurs["description"] = "La description est obligatoire."

    if id_mod is None:
        erreurs["id_module"] = "Le module est obligatoire."
    elif module_dao.trouver(id_mod) is None:
        erreurs["id_module"] = "Ce module n'existe pas."

    if not erreurs and element_module_dao.nom_existe(nom, id_mod, id_exclu):
        erreurs["nom"] = "Un élément de module portant ce nom existe déjà dans ce module."

    return {"nom": nom, "description": description, "id_module": id_mod}, erreurs


def element_introuvable():
    return jsonify({"erreur": "Élément de module introuvable."}), 404


@app.get("/api/elements")
def liste_elements():
    return jsonify(element_module_dao.lister(request.args.get("id_module", type=int)))


@app.get("/api/elements/<int:id_elt>")              # préremplir le formulaire (S11)
def detail_element(id_elt):
    elt = element_module_dao.trouver(id_elt)
    return jsonify(elt) if elt else element_introuvable()


@app.post("/api/elements")                          # S10
def creer_element():
    data, erreurs = valider_element(request.get_json(silent=True))
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    new_id = element_module_dao.inserer(**data)
    return jsonify(element_module_dao.trouver(new_id)), 201


@app.put("/api/elements/<int:id_elt>")              # S11
def modifier_element(id_elt):
    if element_module_dao.trouver(id_elt) is None:
        return element_introuvable()
    data, erreurs = valider_element(request.get_json(silent=True), id_exclu=id_elt)
    if erreurs:
        return jsonify({"erreurs": erreurs}), 400
    element_module_dao.mettre_a_jour(id_elt, **data)
    return jsonify(element_module_dao.trouver(id_elt))


@app.delete("/api/elements/<int:id_elt>")           # S12
def supprimer_element(id_elt):
    if element_module_dao.trouver(id_elt) is None:
        return element_introuvable()
    element_module_dao.supprimer(id_elt)
    return "", 204


if __name__ == "__main__":
    app.run(debug=True)
