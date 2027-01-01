# Пользовательские операции olist-lakehouse-gcp. Логику и длинные команды держит Justfile.
# Настройки — в .env (создаётся из .env.template автоматически). Справка: make help

.DEFAULT_GOAL := help
JUST ?= just
RUN   := $(JUST)

.PHONY: help init doctor test test-dag run deploy teardown

help: ## Список команд
	@grep -hE '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-20s %s\n", $$1, $$2}'

.env:
	cp .env.template .env
	@echo "Создан .env из шаблона — проверьте значения."

init: .env ## Создать .env, подтянуть подмодуль core и зависимости
	@$(RUN) init

doctor: .env ## Проверить окружение
	@$(RUN) doctor

test: .env ## Тесты (без обращения к GCP)
	@$(RUN) test

test-dag: .env ## Проверить разбор DAG для Composer (отдельное окружение с Airflow)
	@$(RUN) test-dag

run: .env ## Загрузить CSV в BigQuery, собрать модели dbt, открыть страницу со ссылками
	@$(RUN) run

deploy: .env ## Выложить DAG, проект и CSV в окружение Composer
	@$(RUN) deploy

teardown: .env ## Удалить оба датасета BigQuery и то, что deploy положил в Composer
	@$(RUN) teardown
