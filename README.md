# Josef

Josef je jednoduchý programovací jazyk s grafickým prostředím inspirovaným Karel. Umožňuje psát zdrojový kód, spouštět ho krokově nebo automaticky a sledovat pohyb robota po dvourozměrné mapě. Protože mě nenapadlo lepší jméno, pojmenoval jsem tento projekt po Josefu Čapkovi - bratrovi Karla Čapka, jehož jméno nese jazyk, ze kterého jsem čerpal inspiraci.

Projekt vznikl jako absolventská práce pro [Studentské trenérské centrum](https://studentstc.cz/).

## Co aplikace obsahuje

- vlastní lexer, parser a interpreter,
- staticky typované proměnné a uživatelské funkce,
- podmínky, cykly, rekurzi a základní aritmetické operace,
- vestavěné příkazy pro pohyb robota, otáčení, zvedání a pokládání kamenů,
- textový editor programu,
- vizualizaci robota, zdí a kamenů na plánu,
- konzoli s výstupy programu a vlastními hlášenými chybami,
- ovládání běhu programu a nastavení rychlosti přehrávání,
- otevření zdrojových souborů s příponou `.jsf`.

## Ukázka programu

```text
int pocet = 0

for pocet to 4:
  forward()
  turn()

place()
print("Hotovo")
```

Vestavěné příkazy:

- `forward()` posune robota,
- `turn()` otočí robota o 90 stupňů po směru hodinových ručiček,
- `pickup()` zvedne kámen,
- `place()` položí kámen,
- `is_wall()` zjistí překážku před robotem,
- `is_border()` zjistí hranici mapy,
- `is_rock()` zjistí kámen na aktuálním políčku,
- `print(...)` vypíše hodnoty do konzole.

Podrobný popis syntaxe a typů je dostupný v [spec.md](spec.md).

## Spuštění

Projekt používá Python 3.13 a [PySide6](https://doc.qt.io/qtforpython-6/).

Předpokládaný postup přes uv:

```powershell
uv sync
uv run python main.py
```

Alternativně lze vytvořit virtuální prostředí a nainstalovat závislosti přes pip:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\activate
python -m pip install pyside6
python main.py
```

## Psaní programu

Zdrojový kód se zadává do levého textového editoru. Po stisku tlačítka přehrávání aplikace nejprve provede lexikální a syntaktickou kontrolu a poté začíná interpretovat příkazy.

- Spustit: `Ctrl+R`
- Pauza: `Ctrl+P`
- Zastavit: `Ctrl+D`
- Otevřít soubor: `Ctrl+O`

K běžným příkazům patří `print()`, `forward()`, `turn()`, `pickup()` a `place()`. Součástí aplikace je také mapa o velikosti 16 krát 10 políček.

## Ovládání editoru

Editor automaticky doplní odsazení po řádku končícím dvojtečkou, převádí tabulátory na dvě mezery a při mazání odsazení usnadňuje vrácení na správnou úroveň.

## Testování

Testy pokrývají lexer, parser, interpreter i základní chování plátna.

```powershell
uv run python -m unittest discover -s unit_tests -p "test*.py"
```

## Struktura projektu

```text
main.py          spouštění aplikace a propojení Qt rozhraní
lexer.py         rozpoznávání tokenů
parser.py        vytváření syntaktického stromu
interpreter.py   provádění programu a stav robota
syntax_tree.py   reprezentace příkazů a výrazů
error.py         vlastní třída chyb
ui/window.ui     návrh Qt rozhraní
assets/          obrázky robota, mapy a ovládacích tlačítek
unit_tests/      jednotkové testy
log/             výpisy tokenů a syntaktického stromu
```
