"""Classe CodeOTP («ajout») : code à usage unique envoyé par e-mail à l'inscription, pour vérifier l'adresse.

Le code (six chiffres) n'est jamais stocké en clair : seul son haché l'est, comme pour un mot de passe. Il expire
au bout de dix minutes et trois essais faux l'invalident ; il faut alors en demander un nouveau.
"""
import secrets
from datetime import datetime, timedelta, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models.compte import METHODE_HACHAGE


def maintenant():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class CodeOTP(db.Model):
    """Code de vérification en attente pour un compte (au plus un par compte)."""

    __tablename__ = "code_otp"

    LONGUEUR = 6  # chiffres
    VALIDITE_MINUTES = 10
    NB_ESSAIS_MAX = 3

    id = db.Column(db.Integer, primary_key=True)
    compte_id = db.Column(db.Integer, db.ForeignKey("compte.id", ondelete="CASCADE"), nullable=False, unique=True)
    code_hache = db.Column(db.String(255), nullable=False)
    expire_le = db.Column(db.DateTime, nullable=False)
    tentatives = db.Column(db.Integer, nullable=False, default=0)

    compte = db.relationship("Compte", back_populates="code_otp")

    @classmethod
    def generer(cls, compte):
        """Crée (ou remplace) le code du compte et l'enregistre. Le code en clair n'existe que dans l'attribut
        `code` de l'objet renvoyé, le temps de l'envoyer : il n'est pas écrit en base."""
        if compte.code_otp is not None:
            db.session.delete(compte.code_otp)
            db.session.flush()
        code = f"{secrets.randbelow(10 ** cls.LONGUEUR):0{cls.LONGUEUR}d}"
        otp = cls(compte=compte, code_hache=generate_password_hash(code, method=METHODE_HACHAGE),
                  expire_le=maintenant() + timedelta(minutes=cls.VALIDITE_MINUTES), tentatives=0)
        otp.code = code
        db.session.add(otp)
        db.session.commit()
        return otp

    def est_expire(self):
        """Vrai si la validité est dépassée ou si les essais sont épuisés."""
        return maintenant() > self.expire_le or self.tentatives >= self.NB_ESSAIS_MAX

    def verifier(self, code):
        """Compare le code saisi au haché. Chaque essai est compté ; un code expiré n'est jamais accepté."""
        if self.est_expire():
            return False
        self.tentatives += 1
        db.session.commit()
        return check_password_hash(self.code_hache, (code or "").strip())

    def __repr__(self):
        return f"<CodeOTP compte={self.compte_id} expire_le={self.expire_le:%H:%M}>"
