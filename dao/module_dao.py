from db import execute, query

SELECT = """
    SELECT m.id, m.nom, m.description, m.id_filiere, f.nom AS filiere_nom
    FROM module m JOIN filiere f ON f.id = m.id_filiere
"""


def lister(id_filiere=None):
    if id_filiere is None:
        return query(SELECT + " ORDER BY f.nom, m.nom")
    return query(SELECT + " WHERE m.id_filiere = ? ORDER BY m.nom", (id_filiere,))


def trouver(id_mod):
    return query(SELECT + " WHERE m.id = ?", (id_mod,), one=True)


def nom_existe(nom, id_filiere, id_exclu=None):
    """Même nom de module dans la même filière ?"""
    row = query(
        "SELECT id FROM module WHERE LOWER(nom) = LOWER(?) AND id_filiere = ? AND id <> ?",
        (nom, id_filiere, id_exclu if id_exclu is not None else -1), one=True)
    return row is not None


def compter_par_filiere(id_filiere):
    row = query("SELECT COUNT(*) AS n FROM module WHERE id_filiere = ?",
                (id_filiere,), one=True)
    return row["n"]


def inserer(nom, description, id_filiere):                  # S7
    new_id, _ = execute(
        "INSERT INTO module (nom, description, id_filiere) VALUES (?, ?, ?)",
        (nom, description, id_filiere))
    return new_id


def mettre_a_jour(id_mod, nom, description, id_filiere):    # S8
    _, n = execute(
        "UPDATE module SET nom = ?, description = ?, id_filiere = ? WHERE id = ?",
        (nom, description, id_filiere, id_mod))
    return n > 0


def supprimer(id_mod):                                      # S9
    _, n = execute("DELETE FROM module WHERE id = ?", (id_mod,))
    return n > 0
