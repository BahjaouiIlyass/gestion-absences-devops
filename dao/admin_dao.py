from db import query


def trouver_par_login(login):
    return query("SELECT id, login, mot_de_passe FROM administrateur WHERE login = ?",
                 (login,), one=True)
