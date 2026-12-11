from db import execute, query


def lister():
    return query("SELECT id, nom, date_creation, specialite FROM departement ORDER BY nom")


def trouver(id_dep):
    return query("SELECT id, nom, date_creation, specialite FROM departement WHERE id = ?",
                 (id_dep,), one=True)


def nom_existe(nom, id_exclu=None):
    row = query("SELECT id FROM departement WHERE LOWER(nom) = LOWER(?) AND id <> ?",
                (nom, id_exclu if id_exclu is not None else -1), one=True)
    return row is not None


def inserer(nom, date_creation, specialite):                  # S1
    new_id, _ = execute(
        "INSERT INTO departement (nom, date_creation, specialite) VALUES (?, ?, ?)",
        (nom, date_creation, specialite))
    return new_id


def mettre_a_jour(id_dep, nom, date_creation, specialite):    # S2
    _, n = execute(
        "UPDATE departement SET nom = ?, date_creation = ?, specialite = ? WHERE id = ?",
        (nom, date_creation, specialite, id_dep))
    return n > 0


def supprimer(id_dep):                                        # S3
    _, n = execute("DELETE FROM departement WHERE id = ?", (id_dep,))
    return n > 0
