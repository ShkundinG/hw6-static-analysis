# Фактический отчёт

## Black

````text
$ python -m black --check --diff src tests
All done! ✨ 🍰 ✨
16 files would be left unchanged.
````

Код завершения **0**.

## Flake8

````text
$ python -m flake8 src --extend-ignore=CCR001
(нет вывода)
````

Код завершения **0**.

## Когнитивная сложность

````text
$ python -m flake8 src --select=CCR001 --max-cognitive-complexity=7
(нет вывода)
````

Код завершения **0**.

## Pyrefly

````text
$ python -m pyrefly check --config pyrefly.toml --python-interpreter-path '<VENV>\Scripts\python.exe'
 INFO Checking project configured at `<PROJECT>\pyrefly.toml`
 INFO 0 errors
````

Код завершения **0**.

## Vulture

````text
$ python -m vulture src vulture_whitelist.py
(нет вывода)
````

Код завершения **0**.

## Bandit

````text
$ python -m bandit -r src
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.6
Run started:2026-12-03 12:22:00.190506+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 498
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 1

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
````

Код завершения **0**.

## Pytest

````text
$ python -m pytest -q
.......................................................................  [100%]
71 passed in 8.63s
````

Код завершения **0**.
