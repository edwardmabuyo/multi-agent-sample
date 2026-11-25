PY = .venv/bin/python

.PHONY: install backend frontend test smoke models graphs

install:  ## create the Python 3.12 venv and install both halves
	uv venv --allow-existing --python 3.12 .venv
	uv pip install --python $(PY) -r backend/requirements.txt
	cd frontend && npm install

backend:  ## Flask API on http://localhost:5001
	cd backend && ../.venv/bin/flask --app app.api run --port 5001 --debug

frontend:  ## chat UI on http://localhost:5173
	cd frontend && npm run dev

test:  ## no AWS needed: a fake model drives the agents
	.venv/bin/pytest -q

smoke:  ## three sample messages through every pattern, on Bedrock (needs .env)
	$(PY) scripts/smoke.py

models:  ## the Claude model ids your AWS account can call
	$(PY) scripts/list_models.py

graphs:  ## print each pattern's compiled graph as Mermaid
	$(PY) scripts/draw_graphs.py
