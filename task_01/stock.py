from collections import defaultdict
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
import csv

PATH_SOURCE = Path(__file__).parent
PATH_TRANS = PATH_SOURCE / 'invent_trans'
PATH_STOCK = PATH_SOURCE / 'stock'

START_DATE = date(2025, 5, 1)
END_DATE = date(2025, 7, 31)
ZERO = Decimal('0')


def format_number(value: Decimal) -> str:
    text = format(value, 'f')
    if '.' in text:
        text = text.rstrip('0').rstrip('.')
    if text in ('', '-'):
        return '0'
    return text


def load_opening_stock() -> dict[tuple[str, str], list[Decimal]]:
    stock: dict[tuple[str, str], list[Decimal]] = {}
    opening_path = PATH_STOCK / 'stock_2025_04_30.csv'
    with opening_path.open(encoding='utf-8', newline='') as fh:
        reader = csv.DictReader(fh, delimiter=';')
        for row in reader:
            key = (row['item_id'], row['location_id'])
            stock[key] = [Decimal(row['qty']), Decimal(row['cost_amount'])]
    return stock


def load_movements() -> dict[date, dict[tuple[str, str], list[Decimal]]]:
    movements: dict[date, dict[tuple[str, str], list[Decimal]]] = defaultdict(
        lambda: defaultdict(lambda: [ZERO, ZERO])
    )
    for path in sorted(PATH_TRANS.glob('invent_trans_*.csv')):
        with path.open(encoding='utf-8', newline='') as fh:
            reader = csv.DictReader(fh, delimiter=';')
            for row in reader:
                trans_date = datetime.strptime(row['trans_date'], '%Y-%m-%d').date()
                key = (row['item_id'], row['location_id'])
                bucket = movements[trans_date][key]
                bucket[0] += Decimal(row['qty'])
                bucket[1] += Decimal(row['cost_amount'])
    return movements


def write_daily_stock(
    path: Path,
    day: date,
    stock: dict[tuple[str, str], list[Decimal]],
) -> None:
    date_str = day.strftime('%Y-%m-%d')
    rows = []
    for (item_id, location_id), (qty, cost) in stock.items():
        if qty != ZERO or cost != ZERO:
            rows.append((item_id, location_id, qty, cost))
    rows.sort(key=lambda row: (row[0], row[1]))

    with path.open('w', encoding='utf-8', newline='') as fh:
        fh.write('"item_id";"location_id";"trans_date";"qty";"cost_amount"\n')
        for item_id, location_id, qty, cost in rows:
            fh.write(
                f'"{item_id}";"{location_id}";"{date_str}";'
                f'{format_number(qty)};{format_number(cost)}\n'
            )


def iter_days(start: date, end: date) -> Iterator[date]:
    current = start
    one_day = timedelta(days=1)
    while current <= end:
        yield current
        current += one_day


def main() -> None:
    stock = load_opening_stock()
    movements = load_movements()
    PATH_STOCK.mkdir(parents=True, exist_ok=True)

    for day in iter_days(START_DATE, END_DATE):
        for key, (delta_qty, delta_cost) in movements.get(day, {}).items():
            if key not in stock:
                stock[key] = [ZERO, ZERO]
            stock[key][0] += delta_qty
            stock[key][1] += delta_cost
        out_path = PATH_STOCK / f'stock_{day.strftime("%Y_%m_%d")}.csv'
        write_daily_stock(out_path, day, stock)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print('Oops... Something wrong!')
