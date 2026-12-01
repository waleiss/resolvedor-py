# resolvedor-py (TutorIA)

## Como Rodar com Docker (Recomendado)

Com Docker e Docker Compose instalados, na raiz do projeto rode:

```bash
cp .env.example .env
docker compose up --build
```

Serviços disponíveis:
- **Frontend (TutorIA):** `http://localhost:5173`
- **Backend API (Flask):** `http://localhost:3001` (`GET /health`)
- **MongoDB local:** `localhost:27017` (banco `tcc`, volume persistente `tutoria_mongo_data`)

> **Dica:** Para usar **MongoDB Atlas** em vez do container local, preencha `MONGODB_URI` no arquivo `.env` da raiz. Para habilitar os pipelines com Gemini (`W → LLM` e `LLM → W`), preencha também `GEMINI_API_KEY`.

Para encerrar os containers:

```bash
docker compose down
```

---

## Como Rodar Manualmente (Desenvolvimento)

### Servidor Python
Com Python 3.10+ instalado, na raiz do projeto rode:

```bash
python -m venv venv
source venv/bin/activate
cd server/
pip install -r requirements.txt
python app.py
```

Crie um arquivo `.env` dentro da pasta `server/` contendo:
```env
GEMINI_API_KEY=<sua_chave>
MONGODB_URI=<sua_uri_mongodb_ou_mongodb://localhost:27017/tcc>
AUTH_SECRET_KEY=<sua_chave_secreta>
```

### Frontend Svelte
Com Node.js 22+ instalado, na raiz do projeto rode:

```bash
cd webapp/
npm install
npm run dev
```
