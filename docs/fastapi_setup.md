mkdir -p backend/app/{api,domain,services,models,db}

cd backend

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install --upgrade pip

# core
pip install fastapi "uvicorn[standard]" pydantic pydantic-settings python-dotenv

# auth
pip install "python-jose[cryptography]" "passlib[bcrypt]"

# HTTP client (Judge0 proxy)
pip install httpx

# testing
pip install pytest pytest-asyncio

pip freeze > requirements.txt

cd ..
don't follow it 100% i used uv insted of pip