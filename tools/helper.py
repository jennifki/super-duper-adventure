"""Помощники для тетрадок модуля «Анализ данных».

Главное:
    start('L1_history')      — начать урок (один раз, в первой ячейке)
    check('1.2', answer)     — проверить ответ задания
    what(x)                  — что это за объект: таблица, столбец или число?
    before_after(df, df2)    — что физически произошло с данными
    progress()               — сколько заданий урока уже решено

Ответы хранятся в виде «отпечатков» (хешей): по ним можно проверить ответ,
но нельзя его подсмотреть. Если сумеешь взломать — расскажи учителю, это
отдельное достижение :)
"""
from __future__ import annotations

import hashlib
import json
import math
import numbers
import os
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
except ImportError:  # pragma: no cover
    np = pd = None

ROOT = Path(__file__).resolve().parent.parent
ANSWERS_DIR = Path(__file__).resolve().parent / 'answers'
PROGRESS_FILE = ROOT / 'progress.json'
SALT = 'da-2026'
RECORD = os.environ.get('DA_RECORD') == '1'      # режим учителя: записать эталонные ответы

_state = {'lesson': None, 'answers': {}, 'solved': set(), 'tries': {}, 'recorded': {}}


# ----------------------------------------------------------------------------- нормализация
def _norm(x):
    """Приводит ответ к единому текстовому виду, чтобы 3, 3.0 и np.int64(3) совпадали."""
    if x is None:
        return 'none'
    if np is not None and isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, bool):
        return 'true' if x else 'false'
    if isinstance(x, numbers.Integral):
        return str(int(x))
    if isinstance(x, numbers.Real):
        x = float(x)
        if math.isnan(x):
            return 'nan'
        if abs(x - round(x)) < 1e-9:
            return str(int(round(x)))
        return f'{x:.2f}'
    if isinstance(x, str):
        return ' '.join(x.strip().lower().split())
    if isinstance(x, (list, tuple, set, frozenset)) or (np is not None and isinstance(x, np.ndarray)) \
            or (pd is not None and isinstance(x, pd.Index)):
        return '|'.join(sorted(_norm(i) for i in list(x)))
    return str(x)


def _variants(x):
    """Допустимые формы правильного ответа: 60.61 → '60.61' или '60.60' (до десятых);
    до целых округлять можно только большие числа (от 1000), иначе 61 совпало бы с другим ответом."""
    base = _norm(x)
    out = [base]
    if np is not None and isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not isinstance(x, bool) and not math.isnan(x):
        if abs(x) >= 1:
            out.append(_norm(round(x, 1)))
        if abs(x) >= 1000:
            out.append(_norm(round(x)))
    return list(dict.fromkeys(out))


def _hash(lesson, task, normed):
    return hashlib.sha256(f'{SALT}:{lesson}:{task}:{normed}'.encode('utf-8')).hexdigest()[:20]


# ----------------------------------------------------------------------------- урок
def start(lesson: str, teacher: bool = False):
    """Начинает урок: загружает отпечатки ответов и показывает приветствие."""
    _state['lesson'] = lesson
    _state['teacher'] = teacher
    _state['solved'] = set()
    _state['tries'] = {}
    _state['recorded'] = {}
    path = ANSWERS_DIR / f'{lesson}.json'
    if path.exists():
        _state['answers'] = json.loads(path.read_text(encoding='utf-8'))
    else:
        _state['answers'] = {}
    done = set() if teacher else set(_load_progress().get(lesson, []))
    _state['solved'] |= done
    total = len(_state['answers'])
    if RECORD:
        print(f'📝 Режим записи эталонных ответов: {lesson}')
        return
    msg = f'🚀 Урок {lesson} готов к работе.'
    if total:
        msg += f' Заданий с автопроверкой: {total}.'
    if done:
        msg += f' Уже решено раньше: {len(done)}.'
    print(msg)
    try:
        import pandas
        print(f'   pandas {pandas.__version__} — всё на месте.')
    except Exception:
        print('   ⚠️ pandas не найден — запусти install.bat в корне папки.')


def check(task: str, answer, *, quiet: bool = False):
    """Проверяет ответ задания. Пример: check('1.2', answer)."""
    lesson = _state['lesson']
    if lesson is None:
        print('⚠️ Сначала запусти первую ячейку урока (там есть start(...)).')
        return None

    if answer is Ellipsis:
        print(f'✏️ Задание {task}: замени ... на свой код и запусти ячейку ещё раз.')
        return None
    if pd is not None and isinstance(answer, pd.DataFrame):
        print(f'🧩 Задание {task}: ты передал целую таблицу (DataFrame {answer.shape[0]}×{answer.shape[1]}).\n'
              '   Ответ должен быть одним числом или словом. Достань из таблицы нужное значение.')
        return None
    if pd is not None and isinstance(answer, pd.Series):
        if len(answer) == 1:
            print(f'🧩 Задание {task}: это столбец (Series) из одного значения. '
                  'Достань само значение: например, .iloc[0] или .values[0].')
        else:
            print(f'🧩 Задание {task}: ты передал столбец (Series) из {len(answer)} значений.\n'
                  '   Ответ должен быть одним числом или словом. Подумай, какую операцию ещё нужно сделать.')
        return None

    if RECORD:
        _state['recorded'][task] = {'h': [_hash(lesson, task, v) for v in _variants(answer)], 'plain': _norm(answer)}
        _save_record(lesson)
        print(f'📝 {task}: записан эталон ({_norm(answer)})')
        return None

    entry = _state['answers'].get(task)
    if entry is None:
        print(f'🤷 Для задания {task} нет автопроверки. Покажи решение учителю.')
        return None

    given = _hash(lesson, task, _norm(answer))
    ok = given in entry['h']
    if ok:
        first_time = task not in _state['solved']
        _state['solved'].add(task)
        _save_progress()
        if not quiet:
            print(f'✅ Задание {task}: верно!' + ('' if first_time else ' (уже было решено)'))
            print('   ' + _bar())
        return None

    n = _state['tries'].get(task, 0) + 1
    _state['tries'][task] = n
    hints = entry.get('hints', [])
    print(f'❌ Задание {task}: пока не то (попытка {n}). Твой ответ: {_norm(answer)}')
    if hints:
        print('   💡 Подсказка: ' + hints[min(n, len(hints)) - 1])
    if n >= 3:
        print('   🗣 Попробуй объяснить вслух, что делает каждая часть кода — часто ошибка видна сразу.')
    return None


def progress():
    """Показывает прогресс по текущему уроку."""
    print(_bar())


def _bar():
    total = len(_state['answers'])
    done = len(_state['solved'] & set(_state['answers']))
    if not total:
        return ''
    filled = round(10 * done / total)
    medal = ' 🏆 Урок пройден!' if done == total else ''
    return f'Прогресс урока: {"▓" * filled}{"░" * (10 - filled)} {done}/{total}{medal}'


def _load_progress():
    try:
        return json.loads(PROGRESS_FILE.read_text(encoding='utf-8'))
    except Exception:
        return {}


def _save_progress():
    if _state.get('teacher'):
        return
    data = _load_progress()
    data[_state['lesson']] = sorted(_state['solved'])
    try:
        PROGRESS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    except Exception:
        pass


def _save_record(lesson):
    out = Path(os.environ.get('DA_RECORD_DIR', ANSWERS_DIR))
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{lesson}.record.json').write_text(
        json.dumps(_state['recorded'], ensure_ascii=False, indent=1), encoding='utf-8')


# ----------------------------------------------------------------------------- «физика данных»
def _plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def _describe(x):
    if pd is not None and isinstance(x, pd.DataFrame):
        r, c = x.shape
        return (f'таблица (DataFrame): {r} {_plural(r, "строка", "строки", "строк")} × '
                f'{c} {_plural(c, "столбец", "столбца", "столбцов")}')
    if pd is not None and isinstance(x, pd.Series):
        name = f' «{x.name}»' if x.name is not None else ''
        n = len(x)
        return f'столбец (Series){name}: {n} {_plural(n, "значение", "значения", "значений")}, тип {x.dtype}'
    if np is not None and isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, bool):
        return f'логическое значение (bool): {x}'
    if isinstance(x, numbers.Integral):
        return f'целое число (int): {x}'
    if isinstance(x, numbers.Real):
        return f'дробное число (float): {x}'
    if isinstance(x, str):
        return f'текст (str): «{x}»'
    if isinstance(x, (list, tuple)):
        return f'список ({type(x).__name__}) из {len(x)} элементов'
    return f'{type(x).__name__}: {x!r}'[:200]


def what(x):
    """Говорит, что за объект перед тобой: таблица, столбец, число или текст."""
    print('🔎 Это ' + _describe(x))


def before_after(before, after):
    """Показывает, что физически произошло с данными: было → стало."""
    print('📦 Было:  ' + _describe(before))
    print('📦 Стало: ' + _describe(after))
    if pd is None:
        return
    if isinstance(before, pd.DataFrame) and isinstance(after, pd.DataFrame):
        rb, ra = len(before), len(after)
        if rb and ra != rb:
            print(f'   ↳ строк осталось {ra} из {rb} ({ra / rb:.0%})')
        added = [c for c in after.columns if c not in before.columns]
        removed = [c for c in before.columns if c not in after.columns]
        if added:
            print(f'   ↳ новые столбцы: {added}')
        if removed:
            print(f'   ↳ пропали столбцы: {removed}')
        if not added and not removed and ra == rb:
            na_b, na_a = int(before.isna().sum().sum()), int(after.isna().sum().sum())
            if na_b != na_a:
                print(f'   ↳ пустых ячеек (NaN) было {na_b}, стало {na_a}')
            else:
                print('   ↳ размер тот же — изменились сами значения (или ничего не изменилось!)')
    elif isinstance(before, pd.DataFrame) and isinstance(after, pd.Series):
        print('   ↳ из таблицы выбрали один столбец (или посчитали что-то по строкам)')
    elif isinstance(before, (pd.DataFrame, pd.Series)) and not isinstance(after, (pd.DataFrame, pd.Series)):
        print('   ↳ всё «схлопнулось» в одно значение — это агрегация (сумма, среднее, максимум…)')
