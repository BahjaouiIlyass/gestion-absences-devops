from db import execute, query

SELECT = """
    SELECT e.id, e.nom, e.description, e.id_module,
           m.nom AS module_nom, f.nom AS filiere_nom
    FROM element_module e
    JOIN module m ON m.id = e.id_module
    JOIN filiere f ON f.id = m.id_filiere
"""


def lister(id_module=None):
    if id_module is None:
        return query(SELECT + " ORDER BY m.nom, e.nom")
    return query(SELECT + " WHERE e.id_module = ? ORDER BY e.nom", (id_module,))


def trouver(id_elt):
    return query(SELECT + " WHERE e.id = ?", (id_elt,), one=True)


def nom_existe(nom, id_module, id_exclu=None):
    """Même nom d'élément dans le même module ?"""
    row = query(
        "SELECT id FROM element_module WHERE LOWER(nom) = LOWER(?) AND id_module = ? AND id <> ?",
        (nom, id_module, id_exclu if id_exclu is not None else -1), one=True)
    return row is not None


def compter_par_module(id_module):
    row = query("SELECT COUNT(*) AS n FROM element_module WHERE id_module = ?",
                (id_module,), one=True)
    return row["n"]


def inserer(nom, description, id_module):                  # S10
    new_id, _ = execute(
        "INSERT INTO element_module (nom, description, id_module) VALUES (?, ?, ?)",
        (nom, description, id_module))
    return new_id


def mettre_a_jour(id_elt, nom, description, id_module):    # S11
    _, n = execute(
        "UPDATE element_module SET nom = ?, description = ?, id_module = ? WHERE id = ?",
        (nom, description, id_module, id_elt))
    return n > 0


def supprimer(id_elt):                                     # S12
    _, n = execute("DELETE FROM element_module WHERE id = ?", (id_elt,))
    return n > 0
