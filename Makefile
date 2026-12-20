SHELL := /bin/bash
DC := docker compose
GODOT_BIN ?=
PY := python3
ifeq ($(OS),Windows_NT)
PY := python
endif

.PHONY: help install dev-backend test test-backend validate art build-web export-web up down logs ps backup restore deploy update clean

help:
	@echo "NEON TOWN · 常用命令"
	@echo "  make install        安装后端依赖到 .venv（需 Python 3.11/3.12）"
	@echo "  make dev-backend    本地启动 FastAPI（127.0.0.1:8000）"
	@echo "  make test           运行后端自动化测试（pytest）"
	@echo "  make validate       校验美术资源与数据配置"
	@echo "  make art            重新生成全部原创像素美术 / 音频 / 布局数据"
	@echo "  make build-web      导出 Godot Web 版本到 build/web（需 Godot 4.x + 导出模板）"
	@echo "  make up             构建并启动 Docker Compose 服务"
	@echo "  make deploy         一键部署（deploy/deploy.sh）"
	@echo "  make backup         数据库一致性备份"

install:
	$(PY) -m venv .venv
	.venv/bin/python -m pip install -r backend/requirements-dev.txt || .venv/Scripts/python.exe -m pip install -r backend/requirements-dev.txt

dev-backend:
	cd backend && DATABASE_URL="sqlite+aiosqlite:///./data/town.db" APP_ENV=development DEBUG=true SESSION_COOKIE_SECURE=false ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload || (cd backend && DATABASE_URL="sqlite+aiosqlite:///./data/town.db" APP_ENV=development DEBUG=true SESSION_COOKIE_SECURE=false ../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload)

test: test-backend

test-backend:
	cd backend && (../.venv/bin/python -m pytest -q || ../.venv/Scripts/python.exe -m pytest -q)

validate:
	$(PY) tools/validate_assets.py
	$(PY) tools/validate_data.py

art:
	$(PY) tools/gen_data.py
	$(PY) tools/art/generate_all.py

build-web: export-web

export-web:
	bash tools/export_web.sh

up:
	$(DC) -f compose.yaml up -d --build

down:
	$(DC) -f compose.yaml down

logs:
	$(DC) -f compose.yaml logs -f backend

ps:
	$(DC) -f compose.yaml ps

backup:
	bash deploy/backup.sh

restore:
	bash deploy/restore.sh $(FILE)

deploy:
	bash deploy/deploy.sh

update:
	bash deploy/update.sh

clean:
	rm -rf build/web/index.* backend/data/smoke.db* backend/.pytest_cache
