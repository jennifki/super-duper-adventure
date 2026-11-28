"""Проверка окружения: python setup/check_env.py (или запускается в конце install.bat)."""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok_all = True


def line(ok, text):
    global ok_all
    ok_all &= ok
    print(('  ✅ ' if ok else '  ❌ ') + text)


print(f'Python {sys.version.split()[0]}  ({sys.executable})')
line(sys.version_info >= (3, 11), 'версия Python 3.11 или новее')
line('.venv' in sys.executable, 'запущено из .venv проекта')

for mod, why in [('pandas', 'таблицы'), ('numpy', 'числа'), ('matplotlib', 'графики'),
                 ('plotly', 'интерактивные графики'), ('nbformat', 'графики plotly в тетрадках'),
                 ('ipykernel', 'запуск тетрадок'), ('sklearn', 'машинное обучение (урок 8 и модуль 4)')]:
    try:
        m = importlib.import_module(mod)
        line(True, f'{mod} {getattr(m, "__version__", "")} — {why}')
    except Exception as e:  # noqa: BLE001
        line(False, f'{mod} не установлен ({e.__class__.__name__}) — {why}')

for f in ['nobel.csv', 'nobel_raw.csv', 'ai_models.csv', 'ai_models_raw.csv']:
    line((ROOT / 'data' / f).exists(), f'данные data/{f}')

try:
    import pandas as pd
    import plotly.express as px
    df = pd.read_csv(ROOT / 'data' / 'nobel.csv')
    px.histogram(df, x='age')
    line(len(df) > 1000, f'таблица читается: {len(df)} строк; график строится')
except Exception as e:  # noqa: BLE001
    line(False, f'тестовый расчёт не прошёл: {e}')

try:
    sys.path.insert(0, str(ROOT))
    from tools.helper import _norm  # noqa: F401
    line(True, 'автопроверка tools/helper.py')
except Exception as e:  # noqa: BLE001
    line(False, f'tools/helper.py: {e}')

git = shutil.which('git')
if git:
    v = subprocess.run([git, '--version'], capture_output=True, text=True).stdout.strip()
    print(f'  ✅ {v}')
else:
    print('  ⚠️  git не найден (можно работать и без него, но сохранять в облако не получится)')

print()
print('🎉 Всё готово к работе!' if ok_all else '⚠️  Есть проблемы — см. строки с ❌ и setup/README.md')
