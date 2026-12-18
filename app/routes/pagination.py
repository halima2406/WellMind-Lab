"""Découpage d'une liste en pages, pour l'historique et la gestion des comptes.

Présentation seulement : les classes du modèle rendent des listes complètes, la route choisit la page.
"""


def numero_de_page(valeur):
    """Numéro de page lu dans l'adresse (`?page=3`) : un entier d'au moins 1, sinon 1."""
    try:
        return max(1, int(valeur))
    except (TypeError, ValueError):
        return 1


def paginer(elements, page, par_page):
    """Retourne la page demandée d'une liste et de quoi afficher la navigation.

    Une page hors limites est ramenée à la première ou à la dernière page.
    """
    total = len(elements)
    nb_pages = max(1, -(-total // par_page))
    page = min(max(1, page), nb_pages)
    debut = (page - 1) * par_page
    return {
        "elements": elements[debut:debut + par_page],
        "page": page,
        "nb_pages": nb_pages,
        "total": total,
        "debut": debut + 1 if total else 0,
        "fin": min(debut + par_page, total),
        "precedente": page - 1 if page > 1 else None,
        "suivante": page + 1 if page < nb_pages else None,
        "numeros": _numeros(page, nb_pages),
    }


def _numeros(page, nb_pages):
    """Numéros à afficher : tous jusqu'à sept pages ; sinon la première, la dernière et les voisines de la
    page courante, avec None là où des pages sont passées sous silence (« … »)."""
    if nb_pages <= 7:
        return list(range(1, nb_pages + 1))
    voulus = sorted({1, nb_pages, *[n for n in (page - 1, page, page + 1) if 1 <= n <= nb_pages]})
    numeros, precedent = [], None
    for numero in voulus:
        if precedent is not None and numero - precedent > 1:
            numeros.append(None)
        numeros.append(numero)
        precedent = numero
    return numeros
