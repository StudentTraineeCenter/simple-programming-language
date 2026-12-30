
# Cíle:

Vytvořit funkční lexer a parser pro vlastní jednoduchý programovací jazyk inspirovaný Karlem.

### Okno
  - Canvas s robotem
  - Jednoduchý textový editor
  - Ovládání:
    - Spustit
    - Zastavit
    - Nastavit rychlost přehrávání
    - Reset
  - Konzole

### Technické podmínky:
  - Python
  - Grafická knihovna - Qt (PySide6)


# Dokumentace jazyka:

Syntax jazyka je inspirována Pythonem, protože je jednoduchý a snadno čitelný.
Příkazy se oddělují novým řádkem a bloky kódu se definují dvojtečkou a odsazením. Jazyk je case-sensitive.

### Komentáře
  - Komentáře začínají znakem `#` a pokračují až do konce řádku.
  - Příklad: `forward() # Toto je komentář`
  - Nejsou podporovány víceřádkové komentáře.
  - Znaky `#` uvnitř textového řetězce jsou součástí řetězce, nikoli začátek komentáře.

### Konstanty
  - `true` - logická konstanta
  - `false` - logická konstanta

### Built-in příkazy
  - `print()` - Vypíše text do konzole. Všechny parametry se oddělují mezerou.
    - Příklad: `print("Hello", "world!") # → Hello world!`
    - Poznámka: Každý `print` vypíše text na samostatný řádek.
  - `forward()` - Posune robota rovně ve směru, kterým je otočen.
    - Pokud je před robotem zeď nebo okraj mapy, robot se neposune a vypíše varování do konzole.
    - Poznámka: Nebere žádné parametry.
  - `turn()` - Otočí robota o 90° po směru hodinových ručiček.
    - Poznámka: Stejně jako v jazyce Karel je definice otočení proti směru hodinových ručiček na uživateli.
  - `pickup()` - Zvedne kámen na políčku robota.
    - Pokud na políčku není kámen, robot vypíše varování do konzole.
  - `place()` - Položí kámen na políčko robota.
    - Pokud na políčku už je kámen, robot vypíše varování do konzole.
  - `is_wall()` - Vrátí true, pokud je před robotem zeď nebo okraj, jinak vrátí false.
  - `is_border()` - Vrátí true, pokud se před robotem nachází okraj mapy, jinak vrátí false.
  - `is_rock()` - Vrátí true, pokud je na políčku robota kámen, jinak vrátí false.

### Proměnné
  - Proměnné jsou staticky typované a musí být deklarovány před použitím.
  - Podmínky pro název proměnných:
    - Mohou obsahovat pouze písmena, číslice a podtržítka
    - Musí začínat písmenem nebo podtržítkem
    - Nesmí být klíčová slova jazyka
  - `_` je rezervovaný identifikátor speciální proměnné, nikoli běžné pojmenované proměnné.
  - Seznam rezervovaných klíčových slov je: `str`, `int`, `bool`, `if`, `else`, `elif`, `for`, `from`, `to`, `while`, `continue`, `break`.
  - Vestavěná jména příkazů a funkcí (`print`, `forward`, `turn`, `pickup`, `place`, `is_wall`, `is_border`, `is_rock`) nelze použít jako název proměnné ani funkce.
  - Při deklaraci proměnné není nutné ji inicializovat, pokud není inicializována, má defaultní hodnotu podle typu.
  - Deklarace má formát `typ jmeno` nebo `typ jmeno = vyraz`. Vícenásobná deklarace na jednom řádku není podporovaná.
  - Přiřazení do `_` je ignorované; čtení `_` je typová chyba.
  - Příklad:
    ```
    int pocet = 10
    print(pocet) # → 10
    pocet = 5
    print(pocet) # → 5
    ```
  - Datové typy:
    - `str` - textový řetězec
      - Poznámka: defaultní hodnota je prázdný řetězec `""`
    - `int` - celé číslo
      - Poznámka: defaultní hodnota je `0`
    - `bool` - `true`, `false`
      - Poznámka: defaultní hodnota je `false`

### Operátory
  - Aritmetické operátory: `+`, `-`, `*`, `//`, `%`
    - Poznámka: Normální dělení (`/`) není podporováno, protože může vracet desetinné číslo
  - Porovnávací operátory: `>`, `<`, `>=`, `<=`, `==`, `!=`
  - Přiřazovací operátor: `=`
  - Logické operátory: `!`, `&&`, `||`
  - Pořadí precedence od nejvyšší po nejnižší: volání vestavěných funkcí a závorky, unární `-` a `!`, `*`, `//`, `%`, `+`, `-`, porovnání, `&&`, `||`, přiřazení.
  - Podporované typy:
    - Operátory `+`, `-`, `*`, `//` a `%` jsou podporované pouze pro typ `int`. Operátor `+` je navíc podporovaný pro dva řetězce typu `str`.
    - Operátory `<`, `>`, `<=`, `>=` jsou podporované pouze pro typ `int`.
    - Operátory `&&`, `||` a `!` jsou podporované pouze pro typ `bool`.
    - Operátory `==` a `!=` porovnávají hodnoty stejného typu. Automatické převody typů nejsou podporované.

### Podmínky
  - Deklarují se pomocí klíčových slov `if`, `elif` a `else`
  - Příklad:
    ```
    if is_wall():
      turn()
    elif is_rock():
      pickup()
    else:
      forward()
    ```
  - Blok `elif` nebo `else` musí být přímo navázán na předchozí blok `if` nebo `elif`.

### Cykly
  1. Smyčka od `a` do `b`:
      - Příklad:
      ```
      for i from 0 to 10:
        print(i) # → 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
      ```
      - Hodnoty `i` jsou typu `int`.
      - Výchozí hodnota počítadla je `0` při použití varianty bez `from`.
      - Horní mez `b` je vynechána, takže interval obsahuje hodnoty od `a` po `b - 1`.
      - Pokud `a >= b`, smyčka nebude provedena ani jednou.
      - Varianta bez `from` je ekvivalentní `for i from 0 to b`.
      - Parametr `from` je volitelný, při jeho vynechání se použije defaultní hodnota `0`.
      ```
      for i to 10:
        print(i) # → 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
      ```
  1. Smyčka while:
      - Příklad:
      ```
      for j while !is_wall():
        print(j) # → 0, 1, 2, ...
        forward()
      ```
      - Poznámka: často není potřeba přistupovat k čítači smyčky, proto je možné použít speciální proměnnou `_`, která nedrží hodnotu:
      ```
      for _ while !is_wall():
        forward()
        # `print(_)` vyhodí chybu, protože `_` nedrží hodnotu
      ```
      - Při smyčce `for j while podmínka` začne čítač `j` na hodnotě `0` a po každé iteraci se zvýší o `1`.
      - Čítač `j` je proměnná typu `int` dostupná pouze uvnitř těla smyčky.
      - Při smyčce `for _ while podmínka` je `_` rezervovaný identifikátor bez hodnoty; přiřazení i čtení jsou chyba.
  
  - Continue a break
    - `continue` - přeskočí aktuální iteraci smyčky a pokračuje na další
    - `break` - ukončí smyčku
    - Oba příkazy jsou povoleny pouze uvnitř těla smyčky. Použití mimo smyčku je syntaktická chyba.

### Odsazení a gramatika bloků
  - Příkazy se oddělují novým řádkem.
  - Bloky se po dvojtečce definují odsazením o 2 mezery.
  - Tabulátory jsou zakázány jako odsazení.
  - Každý příkaz uvnitř jednoho bloku musí mít stejnou úroveň odsazení.
  - Textové řetězce mohou používat escapování `\"`, `\\` a `\n`.

### Vlastní chybové hlášky
  - Pokud se v programu vyskytne chyba, vypíše se do konzole vlastní chybové hlášení, které obsahuje:
    - Číslo řádku
    - Přibližný sloupec
    - Popis chyby
