import json

class DayModel:
    def __init__(self):
        # default data: 8 days x 40 slots (dia 0 = Especial, dias 1..7 = segunda..domingo)
        self.data = []
        for d in range(8):
            day = []
            for i in range(40):
                day.append({
                    'id': '',
                    'qty': 1,
                    'luck': 0,
                    # additional fields used by export
                    'jackpot': 0,
                    'num_replay': 0,
                    'bulletin': 0,
                    'highlight': 0,
                    'probability_plus1': 0.0,
                    'probability_plus2': 0.0,
                    'probability_plus3': 0.0,
                })
            self.data.append(day)

    def get_day(self, idx):
        return self.data[idx]

    def export_sql(self):
        # Deprecated: use export_sql_for_lottery(lottery_id)
        return self.export_sql_for_lottery(0)

    def export_sql_for_lottery(self, lottery_id):
        """Gera INSERTs compatíveis com a estrutura da tabela `lottery` fornecida pelo usuário.

        Colunas geradas: lottery_id, item_index, week, round, item_id, item_amount, probability, jackpot, num_replay, bulletin, highlight, probability_plus1, probability_plus2, probability_plus3
        lottery_id: inteiro (ex: 40362 ou 34279)
        """
        lines = []
        for week_idx, day in enumerate(self.data):
            # week_idx now covers 0..7 where 0 = Especial, 1..7 = segunda..domingo
            for slot_idx, slot in enumerate(day):
                # calcular round e item_index
                round_ = slot_idx // 8 + 1
                item_index = slot_idx % 8 + 1
                item_id = slot.get('id')
                if item_id in (None, ''):
                    continue
                item_amount = slot.get('qty', 1) or 1
                probability = float(slot.get('luck', 0) or 0)
                # Jackpot sempre 0 conforme requisito
                jackpot = 0
                num_replay = int(slot.get('num_replay', 0) or 0)
                bulletin = int(slot.get('bulletin', 0) or 0)
                highlight = 0
                p1 = p2 = p3 = 0.0
                # escape item_id if string
                idv = str(item_id).replace("'", "''")
                lines.append(
                    f"INSERT INTO lottery (lottery_id, item_index, week, round, item_id, item_amount, probability, jackpot, num_replay, bulletin, highlight, probability_plus1, probability_plus2, probability_plus3) VALUES ({int(lottery_id)}, {item_index}, {int(week_idx)}, {int(round_)}, '{idv}', {int(item_amount)}, {probability}, {jackpot}, {num_replay}, {bulletin}, {highlight}, {p1}, {p2}, {p3});"
                )
        return '\n'.join(lines)

    def export_csv_for_lottery(self, lottery_id):
        """Gera CSV com colunas compatíveis com a tabela `lottery`.

        Cabeçalho: lottery_id,item_index,week,round,item_id,item_amount,probability,jackpot,num_replay,bulletin,highlight,probability_plus1,probability_plus2,probability_plus3
        """
        rows = []
        for week_idx, day in enumerate(self.data):
            for slot_idx, slot in enumerate(day):
                round_ = slot_idx // 8 + 1
                item_index = slot_idx % 8 + 1
                item_id = slot.get('id')
                if item_id in (None, ''):
                    continue
                item_amount = slot.get('qty', 1) or 1
                probability = float(slot.get('luck', 0) or 0)
                # Jackpot sempre 0 conforme requisito
                jackpot = 0
                num_replay = int(slot.get('num_replay', 0) or 0)
                bulletin = int(slot.get('bulletin', 0) or 0)
                highlight = 0
                p1 = p2 = p3 = 0.0
                # escape item_id for CSV by doubling quotes
                item_id_escaped = str(item_id).replace('"', '""')
                rows.append(','.join([
                    str(int(lottery_id)),
                    str(item_index),
                    str(int(week_idx)),
                    str(int(round_)),
                    f'"{item_id_escaped}"',
                    str(int(item_amount)),
                    str(probability),
                    str(jackpot),
                    str(num_replay),
                    str(bulletin),
                    str(highlight),
                    str(p1),
                    str(p2),
                    str(p3),
                ]))
        header = 'lottery_id,item_index,week,round,item_id,item_amount,probability,jackpot,num_replay,bulletin,highlight,probability_plus1,probability_plus2,probability_plus3'
        return header + '\n' + '\n'.join(rows)

    def export_sql_for_high_lottery(self, lottery_id):
        """Gera INSERTs para a tabela `high_lottery` usando a mesma estrutura que `lottery`.

        Usa a mesma lógica de iteração por semanas/slots que `export_sql_for_lottery`.
        """
        lines = []
        for week_idx, day in enumerate(self.data):
            for slot_idx, slot in enumerate(day):
                round_ = slot_idx // 8 + 1
                item_index = slot_idx % 8 + 1
                item_id = slot.get('id')
                if item_id in (None, ''):
                    continue
                item_amount = slot.get('qty', 1) or 1
                probability = float(slot.get('luck', 0) or 0)
                # Jackpot sempre 0 conforme requisito
                jackpot = 0
                num_replay = int(slot.get('num_replay', 0) or 0)
                bulletin = int(slot.get('bulletin', 0) or 0)
                highlight = 0
                p1 = p2 = p3 = 0.0
                idv = str(item_id).replace("'", "''")
                lines.append(
                    f"INSERT INTO high_lottery (lottery_id, item_index, week, round, item_id, item_amount, probability, jackpot, num_replay, bulletin, highlight, probability_plus1, probability_plus2, probability_plus3) VALUES ({int(lottery_id)}, {item_index}, {int(week_idx)}, {int(round_)}, '{idv}', {int(item_amount)}, {probability}, {jackpot}, {num_replay}, {bulletin}, {highlight}, {p1}, {p2}, {p3});"
                )
        return '\n'.join(lines)

    def export_csv_for_high_lottery(self, lottery_id):
        rows = []
        for week_idx, day in enumerate(self.data):
            for slot_idx, slot in enumerate(day):
                round_ = slot_idx // 8 + 1
                item_index = slot_idx % 8 + 1
                item_id = slot.get('id')
                if item_id in (None, ''):
                    continue
                item_amount = slot.get('qty', 1) or 1
                probability = float(slot.get('luck', 0) or 0)
                # Jackpot sempre 0 conforme requisito
                jackpot = 0
                num_replay = int(slot.get('num_replay', 0) or 0)
                bulletin = int(slot.get('bulletin', 0) or 0)
                highlight = 0
                p1 = p2 = p3 = 0.0
                item_id_escaped = str(item_id).replace('"', '""')
                rows.append(','.join([
                    str(int(lottery_id)),
                    str(item_index),
                    str(int(week_idx)),
                    str(int(round_)),
                    f'"{item_id_escaped}"',
                    str(int(item_amount)),
                    str(probability),
                    str(jackpot),
                    str(num_replay),
                    str(bulletin),
                    str(highlight),
                    str(p1),
                    str(p2),
                    str(p3),
                ]))
        header = 'lottery_id,item_index,week,round,item_id,item_amount,probability,jackpot,num_replay,bulletin,highlight,probability_plus1,probability_plus2,probability_plus3'
        return header + '\n' + '\n'.join(rows)
