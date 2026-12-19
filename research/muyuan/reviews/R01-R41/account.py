"""Read original R33 workbook summaries and verify the two model ledgers."""
from pathlib import Path
import csv
import hashlib

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
FILE = HERE.parents[1] / 'R33' / 'results.xlsx'
SHA256 = '577d817677dece26577674924bc314425042367fbdcd4acf80a3c10a470115c9'


def check():
    if not __debug__:
        raise RuntimeError('Run without -O')
    assert hashlib.sha256(FILE.read_bytes()).hexdigest() == SHA256
    book = load_workbook(FILE, data_only=True, read_only=True)
    try:
        table = list(book['账户'].values)
        assert table[1] == tuple('窗口 佣滑倍数 模型 起始 截止 卖出 跳过 受限 费用 平均仓位 股数 现金 资产 等值股 收益 回撤'.split())
        records = table[2:]
        assert len(records) == len({r[:3] for r in records}) == 80
        assert all(abs(r[12] / 400000 - 1 - r[14]) < 1e-10 for r in records)
        rows = list(book['牧原流水'].values)[2:]
        for label, data, col in [('account', records, 2), ('ledger', rows, 1)]:
            def select(model):
                return [r[:col] + r[col+1:] for r in data if r[col] == model]
            e, et = select('E'), select('ET')
            assert e and e == et
            print(label, 'E and ET identical excluding model column:', len(e))
        for model in ('G', 'GX'):
            trades = [r for r in rows if r[:2] == ('近期', model)]
            assert [(r[2], r[3], r[6], r[8]) for r in trades] == [
                (None, '2026-07-31', 10200, 10200),
                ('2026-09-10', '2026-09-11', -5100, 5100),
                ('2026-09-10', '2026-09-28', 5300, 10400),
                ('2026-11-19', '2026-11-20', -5200, 5200),
                ('2026-11-19', '2026-12-01', 5400, 10600)]
        with (HERE / 'account.csv').open('w', newline='', encoding='utf8') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(table[1])
            for r in records:
                writer.writerow([f'{v:.12g}' if isinstance(v, float) else v for v in r])
        print('Verified 80 summary rows and both recent round trips.')
    finally:
        book.close()


if __name__ == '__main__':
    check()
