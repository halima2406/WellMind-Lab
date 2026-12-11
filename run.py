"""Lance l'application en mode développement : python run.py"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
