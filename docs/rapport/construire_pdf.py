"""Assemble le rapport : les parties Markdown de ce dossier -> rapport.html -> rapport.pdf (Chrome sans fenêtre).

Usage, depuis la racine du dépôt : python docs/rapport/construire_pdf.py
Dépendances : markdown, pygments (pip install markdown pygments) et Google Chrome.
"""
import os
import re
import subprocess

import markdown
from pygments.formatters import HtmlFormatter

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
PARTIES = [
    "01-contexte-et-objectifs", "02-acteurs-et-cas-d-utilisation", "03-classes-et-base-de-donnees",
    "04-realisation", "05-securite", "06-llm-et-limites-medicales", "07-mise-en-ligne", "08-tests-et-bilan",
    "choix-et-ajouts",
]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

corps = []
for nom in PARTIES:
    md = open(os.path.join(ICI, nom + ".md"), encoding="utf-8").read()
    md = md.replace("](../", f"](file://{RACINE}/docs/")
    html = markdown.markdown(md, extensions=["tables", "fenced_code", "codehilite"],
                             extension_configs={"codehilite": {"guess_lang": False}})
    # Une légende suivie d'une image forment un bloc insécable : la légende ne reste pas seule en bas de page.
    html = re.sub(r"<p>(<strong>\d\d\. .*?)</p>\s*<p>(<img[^>]*>)</p>", r'<div class="capture"><p>\1</p>\2</div>', html, flags=re.S)
    # Captures du code et du Terminal : une figure avec sa légende, sans bordure (la fenêtre a la sienne).
    html = re.sub(r'<p><img alt="([^"]*)" src="([^"]*/captures/(?:code|terminal)/[^"]*)"\s*/?></p>',
                  r'<figure class="fenetre"><img alt="\1" src="\2"><figcaption>\1</figcaption></figure>', html)
    corps.append(f'<section class="partie">{html}</section>')

css_code = HtmlFormatter(style="friendly").get_style_defs(".codehilite")
page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>WellMind-Lab, rapport technique</title>
<style>
@page {{ size: A4; margin: 18mm 16mm; }}
body {{ font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1a1a1a; }}
.couverture {{ height: 90vh; display: flex; flex-direction: column; justify-content: center; }}
.couverture h1 {{ font-size: 32pt; margin: 0 0 8pt; border: 0; }}
.couverture p {{ font-size: 12pt; color: #444; margin: 2pt 0; }}
.partie, .sommaire {{ page-break-before: always; }}
.sommaire ol {{ font-size: 12pt; line-height: 1.9; padding-left: 1.4em; }}
.sommaire li span {{ color: #666; font-size: 10pt; }}
h1 {{ font-size: 20pt; margin: 0 0 12pt; color: #0b4f4a; border-bottom: 2px solid #0f766e; padding-bottom: 4pt; }}
h2 {{ font-size: 14pt; margin: 16pt 0 6pt; color: #0e7490; }}
h3 {{ font-size: 11.5pt; margin: 12pt 0 4pt; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.5pt; page-break-inside: avoid; }}
th, td {{ border: 1px solid #cfd8da; padding: 4pt 6pt; vertical-align: top; text-align: left; }}
th {{ background: #e0f2f1; }}
code {{ font-family: Menlo, Consolas, monospace; font-size: 9pt; background: #f3f6f7; padding: 0 3px; border-radius: 3px; }}
pre {{ font-size: 8.5pt; line-height: 1.35; padding: 8pt 10pt; border: 1px solid #dfe6e8; border-radius: 6px; background: #f8fafb; white-space: pre-wrap; page-break-inside: avoid; }}
pre code {{ background: none; padding: 0; }}
img {{ max-width: 100%; max-height: 215mm; object-fit: contain; display: block; margin: 8pt auto; border: 1px solid #dfe6e8; page-break-inside: avoid; }}
.capture {{ page-break-inside: avoid; margin: 10pt 0; }}
figure.fenetre {{ margin: 10pt 0 14pt; page-break-inside: avoid; }}
figure.fenetre img {{ border: 0; margin: 0 auto; max-height: 225mm; }}
figure.fenetre figcaption {{ font-size: 9pt; color: #555; text-align: center; margin-top: 4pt; }}
.capture p {{ margin: 0 0 4pt; }}
blockquote {{ margin: 8pt 0; padding: 6pt 12pt; border-left: 3px solid #0f766e; background: #f3f6f7; }}
.codehilite {{ background: transparent; }}
{css_code}
</style></head><body>
<div class="couverture">
  <p>Université Marie et Louis Pasteur · Master 1 · Système de santé · TP2</p>
  <h1>WellMind-Lab</h1>
  <p>Application web de suivi du bien-être fondée sur le questionnaire WHO-5 de l'OMS</p>
  <p><strong>Rapport technique</strong> · 20 décembre 2026</p>
  <p>Halima Lena Camara · Joseph Auryl Akakpo</p>
  <p>Dépôt : github.com/halima2406/WellMind-Lab</p>
  <p style="margin-top:24pt;color:#888">Application à des fins éducatives, avec des données fictives : elle n'établit aucun diagnostic et ne propose aucun traitement.</p>
</div>
<div class="sommaire">
  <h1>Sommaire</h1>
  <ol>
    <li>Contexte, cahier des charges et déroulement <span>· exigences, branches, du 6 novembre au 20 décembre 2026</span></li>
    <li>Acteurs et cas d'utilisation <span>· contexte en boîte noire, quatre acteurs, deux diagrammes</span></li>
    <li>Diagramme de classes et base de données <span>· onze classes, cinq tables, conformité UML ↔ code</span></li>
    <li>Réalisation <span>· choix techniques, structure Flask, installation, Qwen3-4B, pages, dépôt</span></li>
    <li>Sécurité <span>· hachage, sessions, CSRF, code OTP, validation, données de chacun, rôles</span></li>
    <li>Modèle de langage et limites médicales <span>· prompt, paramètres Ollama / Groq, filtres, secours</span></li>
    <li>Mise en ligne <span>· Render, PostgreSQL Neon, API Groq, SMTP, variables et clés, procédure</span></li>
    <li>Tests, bilan et perspectives <span>· 208 tests Pytest, intégration continue, bilan par exigence</span></li>
  </ol>
  <p>Annexe A. Choix de conception et ajouts au-delà du sujet (tableau).</p>
</div>
{''.join(corps)}
</body></html>"""
chemin_html = os.path.join(ICI, "rapport.html")
open(chemin_html, "w", encoding="utf-8").write(page)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=5000",
                f"--print-to-pdf={os.path.join(ICI, 'rapport.pdf')}", "file://" + chemin_html],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(chemin_html)
print("rapport.pdf écrit")
