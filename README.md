# Транслятор учебного конфигурационного языка в XML

Домашняя работа по дисциплине «Конфигурационное управление»,
вариант 21, группа ИКБО-42-25.

## Общее описание

Программа `config2xml` — инструмент командной строки, который читает
описание конфигурации на учебном конфигурационном языке из
стандартного ввода (stdin) и записывает результат в формате XML в
файл, путь к которому передан ключом `-o` или `--output`.

Возможности:

- однострочные и многострочные комментарии;
- дробные числа со знаком;
- строки в одинарных кавычках;
- вложенные словари `table(...)`;
- объявление констант `var имя = значение;`;
- подстановка констант `^{имя}` на этапе трансляции;
- обнаружение синтаксических и семантических ошибок с указанием
  строки и столбца;
- вывод XML с экранированием специальных символов.

Для синтаксического разбора используется специализированная
библиотека **PLY (Python Lex-Yacc)**: лексер и LALR(1)-парсер
строятся по правилам из `src/lexer.py` и `src/parser.py`.
Самописный разбор регулярными выражениями не применяется.

## Требования

- Python 3.10 или выше.
- PLY 3.11 (`pip install -r requirements.txt`).

## Структура проекта

```text
src/ast_nodes.py   узлы синтаксического дерева
src/errors.py      ошибка ConfigError с позицией в тексте
src/lexer.py       лексический анализатор на PLY lex
src/parser.py      синтаксический анализатор на PLY yacc
src/translator.py  вычисление констант и подстановка ссылок
src/xml_writer.py  сериализация значения в XML
src/main.py        командная строка, чтение stdin и запись файла
examples/          примеры конфигураций и ожидаемые XML-файлы
tests/             модульные и интеграционные тесты
run.sh             запуск транслятора
test.sh            запуск тестов
requirements.txt   зависимость проекта
```

## Синтаксис языка

Формальная грамматика:

```text
program      := declarations value
declarations := declaration*
declaration  := "var" NAME "=" value ";"
value        := NUMBER | STRING | reference | table
reference    := "^{" NAME "}"
table        := "table" "(" [ entry { "," entry } ] ")"
entry        := NAME "=>" value
```

Комментарии и пробелы могут находиться между любыми токенами.

| Конструкция | Синтаксис | Пример |
| :--- | :--- | :--- |
| Однострочный комментарий | от `"` до конца строки | `" комментарий` |
| Многострочный комментарий | `--[[ ... ]]` | `--[[ текст ]]` |
| Число | `[+-]?\d+\.\d+` | `42.0`, `-1.5`, `+3.14` |
| Строка | `'...'` | `'localhost'` |
| Имя | `[a-zA-Z][a-zA-Z0-9]*` | `hostName2` |
| Словарь | `table( имя => значение, ... )` | `table(a => 1.5)` |
| Константа | `var имя = значение;` | `var port = 8080.0;` |
| Ссылка на константу | `^{имя}` | `^{port}` |

Правила семантики:

- программа состоит из нуля или более объявлений констант и одного
  итогового значения; итоговое значение становится содержимым XML;
- константа должна быть объявлена **до** её использования в `^{имя}`;
- повторное объявление константы с тем же именем — ошибка;
- повторяющийся ключ в одном словаре `table(...)` — ошибка;
- строка не может содержать одинарную кавычку или перевод строки;
- числа записываются только с дробной частью: `1` и `1.` отклоняются;
- запятая после последней пары словаря не допускается;
- пустой словарь `table()` допустим.

## Описание функций и настроек

### Командная строка

```text
./run.sh -o <output.xml> < input.cfg
```

| Ключ | Длинная форма | Назначение |
| :--- | :--- | :--- |
| `-o` | `--output` | путь к выходному XML-файлу (обязательный) |

Входные данные всегда читаются из стандартного ввода. Ключ можно
указать только один раз. Неизвестные ключи, отсутствие значения или
отсутствие `-o` считаются ошибкой командной строки.

Коды возврата:

| Код | Когда |
| :--- | :--- |
| `0` | текст успешно преобразован, XML записан в файл |
| `1` | синтаксическая или семантическая ошибка, ошибка записи файла |
| `2` | неверные параметры командной строки |

При ошибке файл результата не создаётся (если ошибка возникла до
записи). Сообщения об ошибках печатаются в поток ошибок (stderr).

### Модули и функции

`src/errors.py`:

- `ConfigError(message, line=None, column=None)` — исключение с
  сообщением и необязательной позицией;
- `ConfigError.format()` — возвращает строку `line L, column C: ...`
  или только сообщение.

`src/ast_nodes.py`:

- `Number(text)` — числовой литерал в исходном написании;
- `String(value)` — строка без кавычек;
- `Reference(name, line, column)` — ссылка `^{имя}`;
- `Entry(key, value, line, column)` — пара ключ-значение словаря;
- `Table(entries, line, column)` — словарь;
- `Declaration(name, value, line, column)` — объявление константы;
- `Program(declarations, result)` — программа целиком.

`src/lexer.py`:

- `build_lexer()` — создаёт новый лексер PLY;
- `column_of(lexer, position)` — вычисляет столбец по позиции в тексте;
- `is_signed_number_start(text)` — отличает `-1` от одиночного `-`;
- правила `t_*` задают токены, пропускают комментарии, считают строки
  и формируют `ConfigError` при недопустимых символах.

`src/parser.py`:

- `parse(text)` — разбирает текст и возвращает `Program`;
- `p_*` — правила грамматики PLY, строящие узлы `ast_nodes`;
- `p_error(token)` — превращает синтаксическую ошибку в `ConfigError`
  с позицией; при неожиданном конце ввода сообщает
  `unexpected end of input`.

`src/translator.py`:

- `translate(program)` — вычисляет объявления и возвращает итоговое
  значение без ссылок;
- `declare(declaration, environment)` — проверяет уникальность имени и
  добавляет константу в окружение;
- `resolve(value, environment)` — рекурсивно подставляет значения
  вместо ссылок;
- `lookup(reference, environment)` — ищет константу, иначе ошибка
  `undefined constant`;
- `resolve_table(table, environment)` — разрешает вложенные словари;
- `check_unique_key(entry, seen)` — запрещает повтор ключей.

`src/xml_writer.py`:

- `serialize(value)` — возвращает XML-документ с декларацией и
  отступами;
- `to_element(value)` — превращает значение в элемент `number`,
  `string` или `table`.

`src/main.py`:

- `read_output_path(arguments)` — разбирает `-o`/`--output`;
- `write_output(path, text)` — записывает файл в UTF-8;
- `run(arguments)` — основной сценарий: аргументы, чтение stdin,
  разбор, трансляция, запись;
- `main()` — точка входа, читает `sys.argv`.

## Формат XML

Корневой элемент — `<configuration>`. Внутри него находится один
элемент значения:

| Значение | XML |
| :--- | :--- |
| число | `<number>3.14</number>` |
| строка | `<string>текст</string>` |
| словарь | `<table><entry key="имя">...</entry></table>` |
| пустой словарь | `<table />` |

Числа выводятся в том написании, в каком были записаны в исходнике
(например, `+250.0` сохраняет знак плюс). Строки и значения ключей
экранируются стандартным сериализатором `xml.etree.ElementTree`:
`<` превращается в `&lt;`, `&` — в `&amp;`.

Пример соответствия:

```text
var host = 'localhost';
var port = 8080.0;
table(host => ^{host}, port => ^{port})
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <table>
    <entry key="host">
      <string>localhost</string>
    </entry>
    <entry key="port">
      <number>8080.0</number>
    </entry>
  </table>
</configuration>
```

## Сборка и запуск тестов

Сборка не требуется: проект состоит из Python-модулей. Достаточно
установить зависимость (PLY уже может быть установлен в системе):

```bash
pip install -r requirements.txt
```

Запуск транслятора:

```bash
./run.sh -o out.xml < examples/web_service.cfg
```

Запуск тестов:

```bash
./test.sh
```

Тесты используют стандартный `unittest` и запускаются из корня
проекта с `PYTHONPATH=.`. В набор входят проверки лексера, парсера,
транслятора, XML-сериализатора, командной строки и двух примеров.

## Примеры использования

### Пример 1. Конфигурация веб-сервиса

Файл `examples/web_service.cfg`:

```text
" Конфигурация веб-сервиса каталога товаров
var host = '0.0.0.0';
var port = 8080.0;
var poolSize = 8.0;
--[[
  Параметры сервера и базы данных.
  Константы подставляются на этапе трансляции.
]]
table(
  service => table(
    name => 'catalog',
    host => ^{host},
    port => ^{port},
    tls => 'off'
  ),
  database => table(
    dsn => 'postgresql://catalog@localhost:5432/catalog',
    poolSize => ^{poolSize},
    retries => +3.0,
    portOffset => -1.0
  )
)
```

Запуск и фрагмент результата:

```bash
$ ./run.sh -o /tmp/web.xml < examples/web_service.cfg
$ head -20 /tmp/web.xml
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <table>
    <entry key="service">
      <table>
        <entry key="name">
          <string>catalog</string>
        </entry>
        <entry key="host">
          <string>0.0.0.0</string>
        </entry>
        <entry key="port">
          <number>8080.0</number>
        </entry>
        <entry key="tls">
          <string>off</string>
        </entry>
      </table>
    </entry>
```

Полный ожидаемый результат лежит в `examples/web_service.xml`.

### Пример 2. Конфигурация роботизированной ячейки

Файл `examples/robot_cell.cfg` использует другую предметную область:

```text
" Конфигурация роботизированной ячейки
--[[
  Ячейка укладки деталей на конвейер.
  Точки маршрута заданы в миллиметрах.
]]
var safeHeight = +250.0;
var conveyorSpeed = 0.5;
var tool = 'gripper';
table(
  cell => table(
    tool => ^{tool},
    safeHeight => ^{safeHeight},
    conveyor => table(
      speed => ^{conveyorSpeed},
      direction => -1.0
    ),
    routes => table(
      pick => table(x => 120.0, y => -45.5, z => 80.0),
      place => table(x => 420.0, y => 115.0, z => 80.0)
    )
  )
)
```

Запуск:

```bash
$ ./run.sh -o /tmp/robot.xml < examples/robot_cell.cfg
```

Ожидаемый XML — в `examples/robot_cell.xml`.

### Примеры ошибок

Не указан выходной файл:

```bash
$ ./run.sh < examples/web_service.cfg
error: missing required option: -o/--output
usage: run.sh -o <output.xml> < input.cfg
```

Пропущена запятая между парами словаря:

```bash
$ printf 'table(\n  a => 1.5\n  b => 2.5\n)\n' | ./run.sh -o out.xml
error: line 3, column 3: unexpected token 'b'
```

Ссылка на необъявленную константу:

```bash
$ printf 'var x = ^{ghost};\n^{x}\n' | ./run.sh -o out.xml
error: line 1, column 11: undefined constant 'ghost'
```

Повторяющийся ключ:

```bash
$ printf 'table(a => 1.5, a => 2.5)' | ./run.sh -o out.xml
error: line 1, column 17: duplicate key 'a' in table
```

Незакрытый многострочный комментарий:

```bash
$ printf -- '--[[ open' | ./run.sh -o out.xml
error: line 1, column 1: unterminated block comment
```

Неверная запись числа:

```bash
$ printf '1;' | ./run.sh -o out.xml
error: line 1, column 1: invalid number literal
```

Не удалось записать выходной файл:

```bash
$ printf '1.5' | ./run.sh -o /no/such/dir/out.xml
error: cannot write output: [Errno 2] No such file or directory: \
'/no/such/dir/out.xml'
```

## Принятые решения и ограничения

- Константы вычисляются последовательно: ссылка `^{имя}` ищет
  константу только среди объявленных выше. Циклов ссылок не возникает.
- Ссылка на словарь подставляет всё дерево словаря; после подстановки
  XML содержит только итоговое значение, без самих объявлений `var`.
- Строки не поддерживают escapes: по синтаксису варианта строка —
  это текст в одинарных кавычках, поэтому одинарная кавычка внутри
  неё недопустима.
- Числа не вычисляются арифметически: в варианте 21 нет операций,
  только литералы и ссылки на константы. Написание числа сохраняется
  в XML как в исходном тексте.
- XML-схема (`configuration`, `table`, `entry`, `number`, `string`)
  выбрана в проекте и описана выше; вариант задаёт только требование
  вывести XML, не фиксируя конкретную схему.
