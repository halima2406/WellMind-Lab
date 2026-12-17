"""Le diagramme de classes (StarUML) et le code Python décrivent la même chose : mêmes classes, mêmes
attributs, mêmes méthodes avec les mêmes paramètres, mêmes rôles d'association. Le test lit le fichier
docs/uml/WellMind-Lab.mdj et le compare aux classes réellement définies dans app/."""
import inspect
import json
from pathlib import Path

import pytest
from sqlalchemy import inspect as inspecter_sqla

from app.models import Administrateur, Compte, Evaluation, PlanBienEtre, Question, Questionnaire, Reponse, Utilisateur
from app.services.service_llm import ServiceLLM

MDJ = Path(__file__).resolve().parent.parent / "docs" / "uml" / "WellMind-Lab.mdj"
CLASSES_PYTHON = {c.__name__: c for c in
                  (Compte, Utilisateur, Administrateur, Evaluation, Reponse, PlanBienEtre, Questionnaire, Question, ServiceLLM)}
# Membres techniques de SQLAlchemy / Flask-Login qui ne sont pas des éléments de conception.
MEMBRES_TECHNIQUES = {"query", "metadata", "registry", "query_class"}


def charger_modele():
    donnees = json.loads(MDJ.read_text(encoding="utf-8"))
    index = {}

    def parcourir(e):
        if isinstance(e, dict):
            if "_id" in e:
                index[e["_id"]] = e
            for v in e.values():
                parcourir(v)
        elif isinstance(e, list):
            for x in e:
                parcourir(x)

    parcourir(donnees)
    return index


INDEX = charger_modele()
CLASSES_UML = {e["name"]: e for e in INDEX.values() if e.get("_type") == "UMLClass"}


def parametres_uml(operation):
    return [p["name"] for p in operation.get("parameters", []) if p.get("direction") != "return"]


def exemple(classe):
    """Une instance des classes construites en mémoire (leurs attributs sont posés dans __init__)."""
    return {"Question": lambda: Question(1, "libellé"), "Questionnaire": Questionnaire, "ServiceLLM": ServiceLLM}[
        classe.__name__]()


def membres_python(classe):
    """Attributs et méthodes définis par la classe elle-même (pas hérités), hors technique et dunder."""
    attributs, methodes = set(), {}
    relations, cles_etrangeres = set(), set()
    if hasattr(classe, "__table__"):
        mapper = inspecter_sqla(classe)
        relations = set(mapper.relationships.keys())
        cles_etrangeres = {c.key for c in mapper.columns if c.foreign_keys}
    herites = {nom for base in classe.__mro__[1:] for nom in vars(base)}  # colonnes recopiées par l'héritage à table unique
    for nom, valeur in vars(classe).items():
        if nom.startswith(("__", "_sa_")) or nom in MEMBRES_TECHNIQUES or nom in relations or nom in cles_etrangeres:
            continue
        if isinstance(valeur, (classmethod, staticmethod)):
            methodes[nom] = inspect.signature(valeur.__func__)
        elif inspect.isfunction(valeur):
            methodes[nom] = inspect.signature(valeur)
        elif isinstance(valeur, property) or nom not in herites:
            attributs.add(nom)
    if not hasattr(classe, "__table__"):  # classes en mémoire : attributs posés dans __init__
        attributs |= set(vars(exemple(classe)))
    noms_params = {nom: [p for p in sig.parameters if p not in ("self", "cls")] for nom, sig in methodes.items()}
    return attributs, noms_params


def test_les_neuf_classes_du_diagramme_sont_les_classes_python():
    assert set(CLASSES_UML) == set(CLASSES_PYTHON)


@pytest.mark.parametrize("nom", sorted(CLASSES_PYTHON))
def test_attributs_et_methodes_identiques(nom):
    uml = CLASSES_UML[nom]
    attributs_uml = {a["name"] for a in uml.get("attributes", [])}
    operations_uml = {o["name"]: parametres_uml(o) for o in uml.get("operations", [])}
    attributs_py, methodes_py = membres_python(CLASSES_PYTHON[nom])
    attributs_py.discard("questions")  # Questionnaire.questions : composition Questionnaire ◆— Question (rôle), pas un attribut

    assert attributs_uml == attributs_py, f"{nom} : attributs UML {sorted(attributs_uml)} ≠ code {sorted(attributs_py)}"
    assert set(operations_uml) == set(methodes_py), f"{nom} : méthodes UML {sorted(operations_uml)} ≠ code {sorted(methodes_py)}"
    for methode, params in operations_uml.items():
        assert params == methodes_py[methode], f"{nom}.{methode} : paramètres UML {params} ≠ code {methodes_py[methode]}"


def test_les_roles_d_association_sont_des_attributs_de_relation():
    """Un rôle nommé à une extrémité est l'attribut porté par la classe de l'autre extrémité."""
    for e in INDEX.values():
        if e.get("_type") != "UMLAssociation":
            continue
        c1, c2 = INDEX[e["end1"]["reference"]["$ref"]], INDEX[e["end2"]["reference"]["$ref"]]
        if c1.get("_type") != "UMLClass" or c2.get("_type") != "UMLClass":
            continue  # associations acteur — cas d'utilisation
        for bout, porteuse in ((e["end1"], c2), (e["end2"], c1)):
            if bout.get("name"):
                classe = CLASSES_PYTHON[porteuse["name"]]
                cible = classe if hasattr(classe, "__table__") else exemple(classe)
                assert hasattr(cible, bout["name"]), f"{porteuse['name']}.{bout['name']} manque dans le code"


def test_les_generalisations_sont_des_heritages_python():
    """Utilisateur et Administrateur héritent tous deux de Compte, et de rien d'autre."""
    gen = {(INDEX[e["source"]["$ref"]]["name"], INDEX[e["target"]["$ref"]]["name"])
           for e in INDEX.values() if e.get("_type") == "UMLGeneralization"
           and INDEX[e["source"]["$ref"]].get("_type") == "UMLClass"}
    assert gen == {("Utilisateur", "Compte"), ("Administrateur", "Compte")}
    assert issubclass(Utilisateur, Compte) and issubclass(Administrateur, Compte)
    assert not issubclass(Administrateur, Utilisateur) and not issubclass(Utilisateur, Administrateur)


def test_les_membres_ajoutes_portent_le_stereotype_ajout():
    """Les ajouts de l'équipe au-delà du sujet sont marqués «ajout» sur le diagramme."""
    attendus = {("Utilisateur", "demande_reactivation"), ("Utilisateur", "demander_reactivation"),
                ("Administrateur", "reactiver_compte"), ("Evaluation", "commentaire"), ("Evaluation", "lecture_score"),
                ("PlanBienEtre", "cocher_jour"), ("PlanBienEtre", "jours_realises")}
    marques = set()
    for nom, c in CLASSES_UML.items():
        for membre in c.get("attributes", []) + c.get("operations", []):
            if membre.get("stereotype") == "ajout":
                marques.add((nom, membre["name"]))
    assert attendus <= marques
