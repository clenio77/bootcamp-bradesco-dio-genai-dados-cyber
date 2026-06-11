import os
from pathlib import Path
from dotenv import load_dotenv

# Caminhos de Diretórios
SRC_DIR = Path(__file__).resolve().parent
ROOT_DIR = SRC_DIR.parent
DATA_DIR = ROOT_DIR / "data"

# Carrega variáveis do arquivo .env localizado na raiz do projeto (força o recarregamento ao alterar)
load_dotenv(ROOT_DIR / ".env", override=True)

# Gemini API Configs
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
DEMO_MODE = not bool(GEMINI_API_KEY)

