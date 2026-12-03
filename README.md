# Домашнее задание 6. Статический анализ и CI

Клиент для учебного Java-сервера и 71 тест pytest. GitHub Actions последовательно запускает шесть анализаторов и тесты при `push` и `pull_request`.

- [Аналитический отчёт](REPORT.md) содержит разбор замечаний и ссылки на исходные и итоговые логи.
- [GitHub Actions](https://github.com/ShkundinG/hw6-static-analysis/actions/workflows/static-analysis.yml) публикует фактический отчёт в сводке задания и в артефакте `static-analysis-report`.

## Локальный запуск

Нужны Python 3.12 и Java 17 или новее. Используйте изолированное окружение Python и убедитесь, что команда `java -version` запускает подходящую версию Java.

```sh
python -m pip install -r requirements-ci.txt
python scripts/static_analysis.py
```

Фактический отчёт сохраняется в `build/static-analysis.md`. Системные тесты запускают сервер из приложенных JAR-файлов на свободном локальном порту.
