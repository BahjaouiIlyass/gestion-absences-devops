from db import execute, query

SELECT = """
    SELECT f.id, f.nom, f.id_departement, d.nom AS departement_nom
    FROM filiere f JOIN departement d ON d.id = f.id_departement
"""


def lister(id_departement=None):
    if id_departement is None:
        return query(SELECT + " ORDER BY d.nom, f.nom")
    return query(SELECT + " WHERE f.id_departement = ? ORDER BY f.nom", (id_departement,))


def trouver(id_fil):
    return query(SELECT + " WHERE f.id = ?", (id_fil,), one=True)


def nom_existe(nom, id_departement, id_exclu=None):
    """Même nom de filière dans le même département ?"""
    row = query(
        "SELECT id FROM filiere WHERE LOWER(nom) = LOWER(?) AND id_departement = ? AND id <> ?",
        (nom, id_departement, id_exclu if id_exclu is not None else -1), one=True)
    return row is not None


def compter_par_departement(id_departement):
    row = query("SELECT COUNT(*) AS n FROM filiere WHERE id_departement = ?",
                (id_departement,), one=True)
    return row["n"]


def inserer(nom, id_departement):
    new_id, _ = execute("INSERT INTO filiere (nom, id_departement) VALUES (?, ?)",
                        (nom, id_departement))
    return new_id


def mettre_a_jour(id_fil, nom, id_departement):
    _, n = execute("UPDATE filiere SET nom = ?, id_departement = ? WHERE id = ?",
                   (nom, id_departement, id_fil))
    return n > 0


def supprimer(id_fil):
    _, n = execute("DELETE FROM filiere WHERE id = ?", (id_fil,))
    return n > 0
