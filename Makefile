# Compatible with GNU Make 3.81 (the version shipped with macOS).
SHELL := /bin/bash
COMPOSE := docker compose
RUN := $(COMPOSE) run --rm app
DBT := $(RUN) dbt
MIN_MEM_BYTES := 7516192768
MIN_DISK_KB := 5242880
DELAYED_INVOICE := 529368

.PHONY: check env build up down clean load-w1 load-w2 dbt snapshot test reco score demo-leak demo-leak-restore docs all

## check: verify prerequisites (installs nothing)
check:
	@command -v docker >/dev/null 2>&1 || { echo "FALTA: Docker. Instalar Docker Desktop: https://docs.docker.com/desktop/"; exit 1; }
	@docker info >/dev/null 2>&1 || { echo "FALTA: el daemon de Docker no responde. Abrir Docker Desktop y reintentar."; exit 1; }
	@docker compose version >/dev/null 2>&1 || { echo "FALTA: Docker Compose v2 (docker compose). https://docs.docker.com/compose/install/"; exit 1; }
	@mem=$$(docker info --format '{{.MemTotal}}'); [ "$$mem" -ge $(MIN_MEM_BYTES) ] || { echo "FALTA: Docker tiene $$((mem/1024/1024)) MiB; se necesitan >= 7168 MiB: asignar 8 GB en Docker Desktop > Settings > Resources."; exit 1; }
	@disk=$$(df -Pk . | awk 'NR==2 {print $$4}'); [ "$$disk" -ge $(MIN_DISK_KB) ] || { echo "FALTA: se necesitan >= 5 GB libres en disco."; exit 1; }
	@echo "OK: docker, daemon, compose v2, memoria y disco."

env:
	@[ -f .env ] || cp .env.example .env

build: env
	$(COMPOSE) build

up: env
	$(COMPOSE) up -d --wait db

down:
	$(COMPOSE) down

## clean: drop containers and the database volume (re-run `make all` from zero)
clean:
	$(COMPOSE) down -v

load-w1: up
	$(RUN) python -m cashea_reco.load.landing --through 2010-11 --delayed-invoice $(DELAYED_INVOICE)

load-w2: up
	$(RUN) python -m cashea_reco.load.landing --start-after 2010-11 --delayed-invoice $(DELAYED_INVOICE)

dbt: up
	$(DBT) build

snapshot: up
	$(DBT) snapshot

test: up
	$(DBT) test
	$(RUN) pytest -q
	$(RUN) pytest -q -m integration

reco: up
	$(RUN) python -m cashea_reco.reco.run --val 2011-08-01 --test 2011-09-01 2011-10-01 2011-11-01 --out reports/

## score: train the final model, register it in models/ and write today's top-10 to serving.recommendations
score: up
	$(RUN) python -m cashea_reco.reco.score --val 2011-08-01 --models-dir models/

## demo-leak: rebuild the point-in-time set with a 7-day leak; the leak test MUST fail
demo-leak: up
	-$(DBT) build -s ml_customer_at_cutoff+ ml_product_at_cutoff+ --vars '{pit_leak_days: 7}'
	@echo "Esperado: assert_train_pit_no_future_features en FAIL. Restaurar con: make demo-leak-restore"

## demo-leak-restore: rebuild the point-in-time set without the leak
demo-leak-restore: up
	$(DBT) build -s ml_customer_at_cutoff+ ml_product_at_cutoff+

docs: up
	$(DBT) docs generate

## all: two load windows, each followed by dbt build + snapshot, then the final model and today's
## recommendations (Make runs a target once per invocation, so the passes are recursive calls)
all: check build
	$(MAKE) load-w1
	$(MAKE) dbt
	$(MAKE) snapshot
	$(MAKE) load-w2
	$(MAKE) dbt
	$(MAKE) snapshot
	$(MAKE) score
