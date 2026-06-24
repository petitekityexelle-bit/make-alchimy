import os
import re

from paths import resource_path


class ItemDB:
    """Load item ids/icons from C_Item*.ini and names from Translate files."""

    def __init__(self, base_path=None):
        if base_path is None:
            base_path = resource_path('data', 'db')

        self.base_path = base_path
        self.by_id = {}
        self.by_name = {}

        self.load_c_items()
        self.load_translations()

        # DEBUG
        print("BASE PATH =", self.base_path)
        print("ITEMS LOADED =", len(self.by_id))
        print("NAMES LOADED =", len(self.by_name))

    def _read_text_permissive(self, path):
        try:
            with open(path, 'rb') as fh:
                raw = fh.read()
        except Exception:
            return None

        encodings_try = ['utf-8-sig', 'utf-8', 'cp1252', 'latin-1', 'gb18030', 'big5']

        def score_text(text: str) -> int:
            if not text:
                return -999999
            replace_count = text.count('\ufffd')
            lines = text.splitlines()
            rec_lines = 0
            for ln in lines[:500]:
                if re.match(r'^\s*\d+\|', ln):
                    rec_lines += 1
            return rec_lines * 1000 - replace_count

        best = None
        best_score = -10**9

        for enc in encodings_try:
            try:
                txt = raw.decode(enc, errors='replace')
            except Exception:
                continue
            sc = score_text(txt)
            if sc > best_score:
                best_score = sc
                best = txt

        if best is None:
            try:
                return raw.decode('utf-8', errors='replace')
            except Exception:
                try:
                    return raw.decode('latin-1', errors='replace')
                except Exception:
                    return None

        return best

    def load_c_items(self):
        files = ['C_Item.ini', 'C_ItemMall.ini']

        for fn in files:
            path = os.path.join(self.base_path, fn)

            if not os.path.isfile(path):
                print(f"❌ Missing: {path}")
                continue

            text = self._read_text_permissive(path)
            if text is None:
                continue

            for ln in text.splitlines():
                ln = ln.strip()

                if not ln or ln.startswith(';') or ln.startswith('#') or ln.startswith('['):
                    continue

                parts = ln.split('|')
                if not parts:
                    continue

                id_field = parts[0].strip()
                digits = ''.join(ch for ch in id_field if '0' <= ch <= '9')

                if not digits:
                    continue

                try:
                    iid = int(digits)
                except Exception:
                    continue

                icon = parts[1].strip() if len(parts) > 1 else ''

                if iid not in self.by_id:
                    self.by_id[iid] = {
                        'icon': icon,
                        'raw': ln,
                        'name': ''
                    }

    def load_translations(self):
        tbase = resource_path('data', 'Translate')

        # compatible T_ et I_
        files = [
            'T_Item.ini', 'T_ItemMall.ini',
            'I_Item.ini', 'I_ItemMall.ini'
        ]

        for fn in files:
            path = os.path.join(tbase, fn)

            if not os.path.isfile(path):
                print(f"❌ Missing: {path}")
                continue

            text = self._read_text_permissive(path)
            if text is None:
                continue

            for ln in text.splitlines():
                if not ln or ln.startswith(';') or ln.startswith('#'):
                    continue

                parts = ln.split('|')
                if not parts:
                    continue

                id_field = parts[0].strip()
                digits = ''.join(ch for ch in id_field if '0' <= ch <= '9')

                if not digits:
                    continue

                try:
                    iid = int(digits)
                except Exception:
                    continue

                name = parts[1].strip() if len(parts) > 1 else ''
                if not name:
                    continue

                key = name.lower()

                if iid in self.by_id:
                    self.by_id[iid]['name'] = name

                if key not in self.by_name:
                    self.by_name[key] = iid

    def find_by_name(self, q):
        qn = q.strip().lower()
        results = []

        if qn in self.by_name:
            iid = self.by_name[qn]
            rec = self.by_id.get(iid)
            if rec:
                results.append((iid, rec.get('name', ''), rec.get('icon', '')))

        for iid, rec in self.by_id.items():
            name = rec.get('name', '') or ''
            if qn in name.lower() and (iid, name, rec.get('icon', '')) not in results:
                results.append((iid, name, rec.get('icon', '')))

        results.sort(key=lambda x: x[1])
        return results

    def find_by_id(self, iid):
        return self.by_id.get(int(iid)) if iid is not None else None

    def dump_ids(self, ids):
        return {int(i): self.by_id.get(int(i)) for i in ids}
