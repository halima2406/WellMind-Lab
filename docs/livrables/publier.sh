#!/bin/zsh
# Publie les deux branches de livrables (conception, rapport) à partir du contenu du dépôt courant.
# Usage, depuis la racine de main : zsh docs/livrables/publier.sh "$PWD" docs/livrables
# Chaque branche ne contient que son livrable ; son historique repart de zéro à chaque publication.
set -e
DEPOT="$1"            # racine du dépôt git
LIVRABLES="$2"        # dossier contenant conception/README.md et rapport/README.md
TRAVAIL="${TMPDIR:-/tmp}/wellmind-livrables"
cd "$DEPOT"
SOURCE=$(git rev-parse --short HEAD)

construire() {  # nom_branche dossier message
  local branche="$1" dossier="$2" message="$3"
  local index="$TRAVAIL/index-$branche"
  rm -f "$index"
  local arbre
  arbre=$(GIT_INDEX_FILE="$index" git --work-tree="$dossier" add -A && GIT_INDEX_FILE="$index" git write-tree)
  local commit
  commit=$(git commit-tree "$arbre" -m "$message")
  git update-ref "refs/heads/$branche" "$commit"
  git push -q --force origin "$branche"
  echo "branche $branche publiée : $(git rev-parse --short "$branche") ($(git ls-tree -r --name-only "$branche" | wc -l | tr -d ' ') fichiers)"
}

# --- conception : modèle StarUML, images des diagrammes, documentation d'architecture
rm -rf "$TRAVAIL/conception"; mkdir -p "$TRAVAIL/conception/images"
cp docs/conception/WellMind-Lab.mdj "$TRAVAIL/conception/"
cp docs/conception/images/*.png "$TRAVAIL/conception/images/"
cp "$LIVRABLES/README-conception.md" "$TRAVAIL/conception/README.md"
construire conception "$TRAVAIL/conception" "Conception UML : modèle StarUML, diagrammes et documentation d'architecture (état de main à $SOURCE)"

# --- rapport : PDF, sources, captures, images des diagrammes, sujet, correspondance
rm -rf "$TRAVAIL/rapport"; mkdir -p "$TRAVAIL/rapport/rapport" "$TRAVAIL/rapport/captures" "$TRAVAIL/rapport/conception/images" "$TRAVAIL/rapport/sujet"
cp docs/rapport/rapport.pdf "$TRAVAIL/rapport/rapport.pdf"
cp docs/rapport/*.md docs/rapport/construire_pdf.py "$TRAVAIL/rapport/rapport/"
cp docs/captures/*.png docs/captures/README.md "$TRAVAIL/rapport/captures/"
cp docs/conception/images/*.png "$TRAVAIL/rapport/conception/images/"
cp docs/sujet/* "$TRAVAIL/rapport/sujet/"
cp docs/correspondance.md "$TRAVAIL/rapport/"
cp "$LIVRABLES/README-rapport.md" "$TRAVAIL/rapport/README.md"
construire rapport "$TRAVAIL/rapport" "Rapport technique : PDF, sources, captures d'écran et correspondance avec le sujet (état de main à $SOURCE)"
