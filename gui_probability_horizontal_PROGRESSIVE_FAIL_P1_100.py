import sys
import json
import os
import shutil
import subprocess
import time
from io import BytesIO
# optional Pillow import for .dds support at runtime
try:
    from PIL import Image
    PIL_AVAILABLE = True
except Exception:
    Image = None
    PIL_AVAILABLE = False
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGridLayout, QSpinBox, QLineEdit, QFileDialog, QMessageBox, QComboBox, QInputDialog,
    QFrame, QSizePolicy, QCompleter, QToolButton, QMenu
)
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QImage, QAction, QActionGroup
from PySide6.QtCore import Qt, QSize, QTimer, QStringListModel, QEvent, QObject


from model import DayModel
from itemdb import ItemDB


class AlchemyApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        # carregar ícone do aplicativo se existir (Icon1.ico na raiz do projeto)
        try:
            icon_path = os.path.join(self.base_dir, 'Icon1.ico')
            if os.path.isfile(icon_path):
                try:
                    app_icon = QIcon(icon_path)
                    self.app.setWindowIcon(app_icon)
                except Exception:
                    pass
        except Exception:
            pass
        # carregar stylesheet se existir
        try:
            with open(os.path.join(self.base_dir, 'style.qss'), 'r', encoding='utf-8') as f:
                self.app.setStyleSheet(f.read())
        except Exception:
            pass

        self.window = QWidget()
        self.window.setWindowTitle("Arkadia Alq Tool - DEV BY: FULECO")
        # garantir que a janela também tenha o ícone (fallback se app icon não for aplicado)
        try:
            icon_path = os.path.join(self.base_dir, 'Icon1.ico')
            if os.path.isfile(icon_path):
                try:
                    self.window.setWindowIcon(QIcon(icon_path))
                except Exception:
                    pass
        except Exception:
            pass
        # resize smartly based on available screen space and center window
        try:
            screen = self.app.primaryScreen()
            if screen is not None:
                avail = screen.availableGeometry()
                # make the window noticeably smaller / less scaled by default
                # use a smaller percentage of the screen so it doesn't feel huge
                w = min(800, int(avail.width() * 0.55))
                h = min(640, int(avail.height() * 0.65))
                self.window.resize(w, h)
                # center
                x = avail.x() + (avail.width() - w) // 2
                y = avail.y() + (avail.height() - h) // 2
                self.window.move(x, y)
            else:
                self.window.resize(1200, 800)
        except Exception:
            # fallback
            try:
                self.window.resize(1200, 800)
            except Exception:
                pass

        self.model = DayModel()

        # simple in-memory icon cache: icon_code -> QPixmap
        self.icon_cache = {}

        # placeholder pixmap (smaller) for missing icons
        ph = QPixmap(32, 32)
        ph.fill(QColor('#223033'))
        try:
            painter = QPainter(ph)
            painter.setPen(QColor('white'))
            f = QFont()
            f.setBold(True)
            f.setPointSize(12)
            painter.setFont(f)
            painter.drawText(ph.rect(), Qt.AlignCenter, '?')
            painter.end()
        except Exception:
            pass
        self.placeholder_pixmap = ph
        main_layout = QHBoxLayout(self.window)

        # small QObject to forward resize events (AlchemyApp is not a QObject)
        class WindowResizeFilter(QObject):
            def __init__(self, callback, parent=None):
                super().__init__(parent)
                self._cb = callback
            def eventFilter(self, obj, event):
                if event.type() == QEvent.Resize:
                    try:
                        self._cb(event.size())
                    except Exception:
                        pass
                return False

        self._resize_filter = WindowResizeFilter(self._on_window_resized, self.window)
        self.window.installEventFilter(self._resize_filter)

        # Left: grid of slots
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(6, 6, 6, 6)
        left_layout.setSpacing(6)
        header = QLabel("Arkadia Alquimia")
        header.setObjectName('title')
        header.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        # slightly smaller title font
        try:
            hf = header.font()
            hf.setPointSize(max(10, hf.pointSize() - 2))
            header.setFont(hf)
        except Exception:
            pass
        left_layout.addWidget(header)

        top_controls = QHBoxLayout()
        top_controls.addWidget(QLabel("Jour:"))
        self.day_combo = QComboBox()
        days = ['Spécial', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
        for i, name in enumerate(days):
            self.day_combo.addItem(f"Jour {i} - {name}", i)
        self.day_combo.currentIndexChanged.connect(self.load_day)
        top_controls.addWidget(self.day_combo)
        left_layout.addLayout(top_controls)

        # Tipo de Alquimia (moved here): botão suspenso com menu de seleção múltipla
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel('Tipo:'))
        # usar QToolButton para mostrar um menu suspenso (floating)
        self.alq_button = QToolButton()
        self.alq_button.setText('Alq-M')
        # marcar como 'combo' para poder aplicar estilo similar ao QComboBox via QSS
        try:
            self.alq_button.setProperty('combo', True)
        except Exception:
            pass
        # ajustar largura e altura para alinhar com o QComboBox do Jour
        try:
            self.alq_button.setMinimumWidth(180)
            self.alq_button.setFixedHeight(30)
        except Exception:
            pass
        self.alq_button.setText('Alq-M')
        self.alq_button.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(self.window)
        # criar ações exclusivas (seleção única) dentro de um QActionGroup
        self.alq_actions = {}
        group = QActionGroup(self.window)
        group.setExclusive(True)
        for label in ('Alq-N', 'Alq-M', 'Alq-S'):
            act = QAction(label, self.window)
            act.setCheckable(True)
            if label == 'Alq-M':
                act.setChecked(True)
            group.addAction(act)
            menu.addAction(act)
            self.alq_actions[label] = act
            try:
                act.toggled.connect(lambda checked, self=self: self._update_alq_button_text())
            except Exception:
                pass
        self.alq_button.setMenu(menu)
        type_row.addWidget(self.alq_button)
        left_layout.addLayout(type_row)

        gen_left_row = QHBoxLayout()
        # botão "Gerar Arquivos" já existe no painel superior — evitar duplicação
        # criar apenas botões auxiliares aqui
        self.btn_generate_crazy = QPushButton('Gerar Alquimias')
        try:
            self.btn_generate_crazy.clicked.connect(self.generate_random_alquimias)
        except Exception:
            pass
        self.btn_copy = QPushButton('Copiar Alquimia')
        try:
            self.btn_copy.clicked.connect(self.copy_alquimia_to_days)
        except Exception:
            pass
        gen_left_row.addStretch()
        gen_left_row.addWidget(self.btn_generate_crazy)
        gen_left_row.addWidget(self.btn_copy)
        left_layout.addLayout(gen_left_row)

        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(6)
        self.grid.setVerticalSpacing(6)
        self.slot_buttons = []
        for r in range(5):
            for c in range(8):
                btn = QPushButton("?")
                # make slots flexible so they resize with the window
                btn.setMinimumSize(64, 48)
                btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
                # marcar como slot para estilo
                btn.setProperty('slot', True)
                btn.setIcon(QIcon())
                # initial icon size; will be adjusted on resize
                btn.setIconSize(QSize(28, 28))
                # pass the button instance to the handler to avoid sender() issues
                btn.clicked.connect(lambda checked, b=btn: self.edit_slot(b))
                self.grid.addWidget(btn, r, c)
                self.slot_buttons.append(btn)
        # currently selected slot button (for visual highlight)
        self.selected_button = None
        # make grid columns/rows stretch so buttons resize with the window
        for c in range(8):
            try:
                self.grid.setColumnStretch(c, 1)
            except Exception:
                pass
        for r in range(5):
            try:
                self.grid.setRowStretch(r, 1)
            except Exception:
                pass
        left_layout.addLayout(self.grid)

        # add a visible separator between left and right
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setLineWidth(1)
        separator.setFixedWidth(10)

        # balance panels 1:1 so left doesn't hog width
        main_layout.addWidget(left, 1)
        main_layout.addWidget(separator)

        # Right: editor
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(10, 10, 10, 10)
        right_layout.setSpacing(8)
        right_layout.addWidget(QLabel("Editor de Slot"))

        # Item ID field with search button
        # preview for selected item icon
        self.icon_preview = QLabel()
        self.icon_preview.setFixedSize(48, 48)
        try:
            self.icon_preview.setPixmap(self.placeholder_pixmap.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except Exception:
            pass

        self.item_id = QLineEdit()
        btn_find = QPushButton('Rechercher un item')
        btn_find.clicked.connect(lambda: self.search_item(force_search=True))
        # init item DB
        self.item_db = ItemDB()
        # build a lightweight search index (id, lower-name) to speed filtering
        try:
            self._search_index = []
            for iid, rec in self.item_db.by_id.items():
                name = rec.get('name','') or ''
                if name:
                    try:
                        lname = name.lower()
                    except Exception:
                        lname = name
                    self._search_index.append((iid, lname))
        except Exception:
            self._search_index = []

        # create a completer with a dynamic model and debounce updates to avoid UI stalls
        try:
            self.completer = QCompleter(self.window)
            self.completer.setCaseSensitivity(Qt.CaseInsensitive)
            self.completer.setCompletionMode(QCompleter.PopupCompletion)
            self._completer_timer = QTimer(self.window)
            self._completer_timer.setSingleShot(True)
            self._completer_timer.timeout.connect(self._update_completer_model)
            self._pending_completer_text = ''
            # attach completer but we will swap its model dynamically
            self.item_id.setCompleter(self.completer)
            self.completer.activated.connect(self._on_completer_activated)
            # debounce typing to avoid heavy repeated filtering
            self.item_id.textEdited.connect(self._on_item_text_edited)
        except Exception:
            self.completer = None
        id_row = QHBoxLayout()
        id_row.setSpacing(8)
        id_row.addWidget(self.icon_preview)
        # aumentar o tamanho do input apenas (largura fixa) sem redimensionar a janela
        try:
            # allow the input to expand/shrink with available space
            self.item_id.setMinimumWidth(200)
            self.item_id.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        except Exception:
            pass
        id_row.addWidget(self.item_id, 1)
        # colocar botão de procurar
        btn_column = QVBoxLayout()
        btn_column.setSpacing(6)
        btn_find.setFixedWidth(120)
        btn_column.addWidget(btn_find)
        btn_column.addStretch()
        id_row.addLayout(btn_column)
        # Label para mostrar o nome do item de forma mais visual
        self.item_name_label = QLabel("")
        self.item_name_label.setObjectName('itemName')
        try:
            nf = self.item_name_label.font()
            nf.setPointSize(max(9, nf.pointSize()))
            nf.setBold(True)
            self.item_name_label.setFont(nf)
        except Exception:
            pass
        right_layout.addWidget(self.item_name_label)
        right_layout.addWidget(QLabel("Item ID:"))
        right_layout.addLayout(id_row)

        

        self.qty = QSpinBox()
        self.qty.setMinimum(1)
        self.qty.setMaximum(9999)
        self.luck = QSpinBox()
        self.luck.setMinimum(0)
        self.luck.setMaximum(100)
        try:
            self.luck.valueChanged.connect(self.update_probability_display)
        except Exception:
            pass
    # novos campos por-slot
        # Número de replays
        self.num_replay = QSpinBox()
        self.num_replay.setMinimum(0)
        self.num_replay.setMaximum(9999)
        # Bulletin (0/1)
        self.bulletin = QSpinBox()
        self.bulletin.setMinimum(0)
        self.bulletin.setMaximum(1)
        # Highlight como checkbox quando disponível
        try:
            from PySide6.QtWidgets import QCheckBox
            self.highlight = QCheckBox('Highlight')
        except Exception:
            # fallback visual simples
            self.highlight = QPushButton('Highlight')
        # Probabilities extras
        try:
            from PySide6.QtWidgets import QDoubleSpinBox
            self.p_plus1 = QDoubleSpinBox()
            self.p_plus1.setRange(0.0, 100.0)
            self.p_plus1.setDecimals(3)
            self.p_plus2 = QDoubleSpinBox()
            self.p_plus2.setRange(0.0, 100.0)
            self.p_plus2.setDecimals(3)
            self.p_plus3 = QDoubleSpinBox()
            self.p_plus3.setRange(0.0, 100.0)
            self.p_plus3.setDecimals(3)
        except Exception:
            # painful fallback to simple spinboxes if QDoubleSpinBox missing
            self.p_plus1 = QSpinBox(); self.p_plus1.setRange(0,100)
            self.p_plus2 = QSpinBox(); self.p_plus2.setRange(0,100)
            self.p_plus3 = QSpinBox(); self.p_plus3.setRange(0,100)
        self.save_btn = QPushButton("Sauvegarder le slot")
        self.save_btn.clicked.connect(self.save_slot)

        # place quantidade, luck and extra fields
        qty_luck_row = QHBoxLayout()
        qty_luck_row.setSpacing(8)
        qty_luck_row.addWidget(QLabel("Quantidade:"))
        qty_luck_row.addWidget(self.qty)
        qty_luck_row.addSpacing(12)
        qty_luck_row.addWidget(QLabel("Luck Rate:"))
        qty_luck_row.addWidget(self.luck)
        qty_luck_row.addSpacing(12)
        qty_luck_row.addWidget(QLabel("Replay:"))
        qty_luck_row.addWidget(self.num_replay)
        qty_luck_row.addStretch()

        right_layout.addLayout(qty_luck_row)

        extras_row = QHBoxLayout()
        extras_row.setSpacing(8)
        extras_row.addWidget(QLabel('Bulletin:'))
        extras_row.addWidget(self.bulletin)
        extras_row.addSpacing(12)
        extras_row.addWidget(self.highlight)
        extras_row.addStretch()
        right_layout.addLayout(extras_row)

        p_row = QHBoxLayout()
        p_row.setSpacing(8)
        p_row.addWidget(QLabel('P+1:'))
        p_row.addWidget(self.p_plus1)
        p_row.addSpacing(6)
        p_row.addWidget(QLabel('P+2:'))
        p_row.addWidget(self.p_plus2)
        p_row.addSpacing(6)
        p_row.addWidget(QLabel('P+3:'))
        p_row.addWidget(self.p_plus3)
        p_row.addStretch()
        right_layout.addLayout(p_row)

        # Résumé des probabilités du jour sélectionné
        prob_box = QFrame()
        prob_box.setObjectName('probabilitySummary')
        prob_layout = QVBoxLayout(prob_box)
        prob_layout.setContentsMargins(8, 8, 8, 8)
        prob_layout.setSpacing(4)

        self.total_prob_label = QLabel("Total utilisé : 0 %")
        self.remaining_prob_label = QLabel("Restant : 100 %")
        self.prob_status_label = QLabel("⚠️ Total inférieur à 100 % (cases vides possibles)")

        try:
            for lbl in (self.total_prob_label, self.remaining_prob_label, self.prob_status_label):
                f = lbl.font()
                f.setBold(True)
                lbl.setFont(f)
        except Exception:
            pass

        prob_layout.addWidget(self.total_prob_label)
        prob_layout.addWidget(self.remaining_prob_label)
        prob_layout.addWidget(self.prob_status_label)
        right_layout.addWidget(prob_box)


        # salvar e remover em uma mesma linha
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addWidget(self.save_btn)
        self.remove_btn = QPushButton("Supprimer l’item")
        try:
            self.remove_btn.clicked.connect(self.remove_item_from_slot)
        except Exception:
            pass
        btn_row.addWidget(self.remove_btn)
        btn_row.addStretch()
        right_layout.addLayout(btn_row)

        # file buttons
        file_row = QHBoxLayout()
        btn_save_all = QPushButton("Sauvegarder brouillon")
        btn_save_all.clicked.connect(self.save_all)
        btn_load = QPushButton("Ouvrir brouillon")
        btn_load.clicked.connect(self.open_file)
        btn_export_sql = QPushButton("Exporter SQL")
        btn_export_sql.clicked.connect(self.export_sql)

        btn_import_csv = QPushButton("Importer CSV")
        btn_import_csv.clicked.connect(self.import_csv)

        file_row.addWidget(btn_save_all)
        file_row.addWidget(btn_load)
        file_row.addWidget(btn_export_sql)
        file_row.addWidget(btn_import_csv)
        # push the file buttons to the bottom
        right_layout.addStretch()
        right_layout.addLayout(file_row)

        # add right panel with equal weight
        main_layout.addWidget(right, 1)
        main_layout.setContentsMargins(8, 8, 8, 8)

        self.selected_index = 0
        self.load_day(0)
        # pre-selecionar o primeiro slot ao abrir o programa
        try:
            if self.slot_buttons:
                self.edit_slot(self.slot_buttons[0])
        except Exception:
            pass

    def run(self):
        self.window.show()
        sys.exit(self.app.exec())

    def eventFilter(self, obj, event):
        # adjust icon sizes when the main window is resized
        if obj is self.window and event.type() == QEvent.Resize:
            self._on_window_resized(event.size())
        return super().eventFilter(obj, event)

    def _on_window_resized(self, size: QSize):
        try:
            # choose icon size relative to slot height (approx)
            # compute target icon size as ~40% of slot height but clamp
            # find any slot button to measure
            if not self.slot_buttons:
                return
            # get available height per slot row roughly
            total_h = size.height()
            # aim for icon height proportional to total_h; fine tune constant
            icon_h = max(16, min(64, int(total_h * 0.06)))
            for btn in self.slot_buttons:
                try:
                    btn.setIconSize(QSize(icon_h, icon_h))
                except Exception:
                    pass
            # also update preview
            try:
                ph_w = max(24, int(icon_h * 1.5))
                ph_h = ph_w
                self.icon_preview.setFixedSize(ph_w, ph_h)
                # ensure pixmap scales
                pm = self.icon_preview.pixmap()
                if pm:
                    try:
                        self.icon_preview.setPixmap(pm.scaled(self.icon_preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    except Exception:
                        pass
            except Exception:
                pass
        except Exception:
            pass

    def _update_alq_button_text(self):
        try:
            checked = [label for label, act in getattr(self, 'alq_actions', {}).items() if act.isChecked()]
            if not checked:
                txt = 'Nenhum'
            elif len(checked) == 1:
                txt = checked[0]
            else:
                txt = ','.join(checked)
            try:
                self.alq_button.setText(txt)
            except Exception:
                pass
        except Exception:
            pass

    def generate_alquimias(self):
        """Gera os arquivos conforme o tipo selecionado pelo usuário.

        Regras:
        - Alq-N e Alq-M geram arquivos para a tabela `lottery` (mesmo formato), cada uma com seu lottery_id (34279 para Normal, 40362 para Mágica).
        - Alq-S gera arquivo para `high_lottery` (lottery_id 40362).
        - Os arquivos vão para pasta `ALQUIMIAS` no diretório atual do executável.
        - Nomes: Table_lottery<timestamp>.sql ou Table_high_lottery<timestamp>.sql
        """
        try:
            base = self.base_dir
            outdir = os.path.join(base, 'ALQUIMIAS')
            os.makedirs(outdir, exist_ok=True)
            # timestamp: ddmmyyHHMM
            ts = time.strftime('%d%m%y%H%M')
            wrote = []
            # identificar o tipo selecionado (apenas um) e gerar o arquivo correspondente
            sel = self.get_selected_alq_type()
            if not sel:
                QMessageBox.information(self.window, 'Nenhum tipo selecionado', 'Marque ao menos um tipo de Alquimia para gerar arquivos.')
                return
            if sel == 'Alq-N':
                fname = f'Table_lottery{ts}_N.sql'
                path = os.path.join(outdir, fname)
                sql = self.model.export_sql_for_lottery(34279)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(sql)
                wrote.append(path)
            elif sel == 'Alq-M':
                fname = f'Table_lottery{ts}_M.sql'
                path = os.path.join(outdir, fname)
                sql = self.model.export_sql_for_lottery(40362)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(sql)
                wrote.append(path)
            elif sel == 'Alq-S':
                fname = f'Table_high_lottery{ts}_S.sql'
                path = os.path.join(outdir, fname)
                sql = self.model.export_sql_for_high_lottery(40362)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(sql)
                wrote.append(path)

            if not wrote:
                QMessageBox.information(self.window, 'Nenhum tipo selecionado', 'Marque ao menos um tipo de Alquimia para gerar arquivos.')
                return
            QMessageBox.information(self.window, 'Arquivos gerados', 'Arquivos salvos:\n' + '\n'.join(wrote))
        except Exception as e:
            QMessageBox.critical(self.window, 'Erro', f'Falha ao gerar arquivos: {e}')

    def get_selected_alq_type(self):
        """Retorna a string do tipo selecionado: 'Alq-N', 'Alq-M' ou 'Alq-S'."""
        try:
            for label, act in getattr(self, 'alq_actions', {}).items():
                if act.isChecked():
                    return label
        except Exception:
            pass
        return None

    def has_icon_for_token(self, icon_token):
        """Verifica rapidamente se existe algum arquivo de ícone para o token fornecido."""
        if not icon_token:
            return False
        # gerar variantes como load_icon_for_code faz, mas sem decodificar arquivos
        variants = [icon_token]
        import re, os
        m = re.search(r"(\d+)$", icon_token)
        if m:
            digits = m.group(1)
            if digits not in variants:
                variants.append(digits)
            nz = digits.lstrip('0')
            if nz and nz not in variants:
                variants.append(nz)
        low = icon_token.lower()
        high = icon_token.upper()
        if low not in variants:
            variants.append(low)
        if high not in variants:
            variants.append(high)
        base_paths = [os.path.join(self.base_dir, 'UI', 'itemicon'), os.path.join(self.base_dir, 'assets', 'icons'), self.base_dir]
        exts = ['.dds', '.png', '.jpg', '.ico']
        for v in variants:
            for base in base_paths:
                for e in exts:
                    p = os.path.join(base, f"{v}{e}")
                    if os.path.isfile(p):
                        return True
        return False

    def copy_alquimia_to_days(self):
        """Copia a configuração completa do dia selecionado para outros dias.

        O usuário pode informar dias separados por vírgula (ex: 1,2,3) ou 'all' para todos os dias.
        """
        try:
            src_idx = self.day_combo.currentIndex()
            text, ok = QInputDialog.getText(self.window, 'Copiar Alquimia', 'Dias destino (ex: 1,2,3) ou "all":')
            if not ok or not text:
                return
            text = text.strip().lower()
            targets = []
            if text == 'all':
                targets = [i for i in range(8) if i != src_idx]
            else:
                parts = [p.strip() for p in text.split(',') if p.strip()]
                for p in parts:
                    try:
                        v = int(p)
                        if 0 <= v < 8 and v != src_idx:
                            targets.append(v)
                    except Exception:
                        # ignorar entradas inválidas
                        pass
            if not targets:
                QMessageBox.information(self.window, 'Nenhum destino', 'Nenhum Jour destino válido fornecido.')
                return
            # copiar profundamente os slots
            src = self.model.get_day(src_idx)
            for t in targets:
                # deep copy - simples serialização é suficiente
                import copy
                self.model.data[t] = copy.deepcopy(src)
            QMessageBox.information(self.window, 'Copiado', f'Alquimia do dia {src_idx} copiada para: {targets}')
            # se desejar, podemos recarregar o Jour atual da interface
        except Exception as e:
            QMessageBox.critical(self.window, 'Erro', f'Falha ao copiar alquimia: {e}')

    
    def generate_random_alquimias(self):
        """
        Génération intelligente style GF :
        - Palier 1 = 100% garanti
        - Paliers 2-5 = FAIL possible
        - Items rares = faibles taux
        """

        try:
            import random

            ids = []

            for iid, rec in self.item_db.by_id.items():

                try:
                    sid = str(iid)
                except Exception:
                    continue

                if not sid.isdigit():
                    continue

                if not rec or not rec.get('name'):
                    continue

                name = rec.get('name', '').lower()

                # IGNORE ITEMS TEMPORAIRES
                temporary_keywords = [
                    '7 jour',
                    '15 jour',
                    '30 jour',
                    'limited',
                    'temp',
                    'trial'
                ]

                if any(k in name for k in temporary_keywords):
                    continue

                icon_token = rec.get('icon', '')

                if not icon_token:
                    continue

                if not self.has_icon_for_token(icon_token):
                    continue

                ids.append((int(sid), rec.get('name', '').lower()))

            if not ids:
                QMessageBox.information(
                    self.window,
                    'Sem itens',
                    'Nenhum item válido.'
                )
                return

            day = self.model.get_day(self.day_combo.currentIndex())

            rows = 5
            cols = 8

            rare_keywords = [
                'mount',
                'dragon',
                'costume',
                'argile',
                'alchemy',
                'mdc',
                'ailes',
                'wing',
                'pet',
                'legend',
                'rare'
            ]

            for row in range(rows):

                # PALIER 1 = 100%
                if row == 0:

                    fixed_rate = 100.0 / cols

                    for col in range(cols):

                        idx = row * cols + col
                        slot = day[idx]

                        item_id, name = random.choice(ids)

                        slot['id'] = str(item_id)
                        slot['luck'] = fixed_rate

                # PALIER 2-5
                else:

                    total_used = 0

                    # Plus le palier monte,
                    # plus le FAIL augmente

                    palier_max = {
                        1: 80,  # P2
                        2: 60,  # P3
                        3: 40,  # P4
                        4: 25   # P5
                    }

                    target_total = palier_max.get(row, 25)

                    remaining = target_total

                    for col in range(cols):

                        idx = row * cols + col
                        slot = day[idx]

                        item_id, name = random.choice(ids)

                        slot['id'] = str(item_id)

                        is_rare = any(
                            keyword in name
                            for keyword in rare_keywords
                        )

                        # Dernière case
                        if col == cols - 1:
                            rate = max(0.1, round(remaining, 1))

                        else:

                            if is_rare:
                                rate = round(
                                    random.uniform(0.1, 2.0),
                                    1
                                )
                            else:
                                rate = round(
                                    random.uniform(1.0, 12.0),
                                    1
                                )

                            if rate > remaining:
                                rate = remaining

                        remaining -= rate
                        total_used += rate

                        slot['luck'] = round(rate, 1)

                    print(
                        f'Palier {row+1} total = {total_used}% '
                        f'-> FAIL = {100-total_used}%'
                    )

            self.load_day(self.day_combo.currentIndex())

            try:
                self.update_probability_display()
            except Exception:
                pass

            QMessageBox.information(
                self.window,
                'Alquimias générées',
                'Système GF avec FAIL réel appliqué.'
            )

        except Exception as e:

            QMessageBox.critical(
                self.window,
                'Erro',
                f'Falha : {e}'
            )

    def update_probability_display(self):
        """Affiche les probabilités par palier horizontal.

        La grille est en 5 lignes x 8 colonnes :
        - ligne 1 = palier 1
        - ligne 2 = palier 2
        - etc.

        Chaque ligne doit totaliser 100 % indépendamment.
        """
        try:
            if not hasattr(self, 'total_prob_label'):
                return

            day = self.model.get_day(getattr(self, 'selected_day', self.day_combo.currentIndex()))

            rows = 5
            cols = 8
            selected_index = getattr(self, 'selected_index', 0)
            selected_row = selected_index // cols

            row_totals = []

            for row in range(rows):
                total = 0

                for col in range(cols):
                    i = row * cols + col
                    slot = day[i]

                    try:
                        value = float(slot.get('luck', 0) or 0)
                    except Exception:
                        value = 0

                    try:
                        if i == selected_index and hasattr(self, 'luck'):
                            value = float(self.luck.value())
                    except Exception:
                        pass

                    total += value

                row_totals.append(total)

            current_total = row_totals[selected_row]
            remaining = 100 - current_total

            all_valid = all(abs(total - 100) < 0.001 for total in row_totals)
            over_rows = [i + 1 for i, total in enumerate(row_totals) if total > 100.001]
            under_rows = [i + 1 for i, total in enumerate(row_totals) if total < 99.999]

            def fmt_percent(v):
                try:
                    return str(int(v)) if float(v).is_integer() else str(round(float(v), 1))
                except Exception:
                    return str(v)

            details = " | ".join([f"P{i + 1}: {fmt_percent(total)}%" for i, total in enumerate(row_totals)])

            self.total_prob_label.setText(
                f"Palier {selected_row + 1} utilisé : {fmt_percent(current_total)} %"
            )
            self.remaining_prob_label.setText(
                f"Restant palier {selected_row + 1} : {fmt_percent(remaining)} %"
            )

            if all_valid:
                self.prob_status_label.setText(f"✅ Tous les paliers horizontaux sont valides : {details}")
                self.prob_status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
                self.remaining_prob_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
            elif over_rows:
                self.prob_status_label.setText(f"❌ Palier(s) qui dépassent 100 % : {over_rows} — {details}")
                self.prob_status_label.setStyleSheet("color: red; font-weight: bold;")
                self.remaining_prob_label.setStyleSheet("color: red; font-weight: bold;")
            else:
                self.prob_status_label.setText(f"⚠️ Palier(s) incomplets : {under_rows} — {details}")
                self.prob_status_label.setStyleSheet("color: orange; font-weight: bold;")
                self.remaining_prob_label.setStyleSheet("color: orange; font-weight: bold;")

        except Exception:
            pass


    def load_day(self, idx):
        self.selected_day = idx
        slots = self.model.get_day(idx)
        for i, s in enumerate(slots):
            item_id = s.get('id','')
            # debug: show mapping from item_id -> icon token
            try:
                if item_id:
                    rec_debug = self.item_db.find_by_id(int(item_id)) if str(item_id).isdigit() else None
                    if rec_debug:
                        print(f'[DEBUG] slot {i}: item_id={item_id} -> icon_token={rec_debug.get("icon")}', flush=True)
            except Exception:
                pass
            text = f"{item_id or '?'}\nq:{s.get('qty',0)}\nl:{s.get('luck',0)}"
            # set icon if available
            icon_obj = None
            try:
                if item_id:
                    rec = self.item_db.find_by_id(int(item_id)) if str(item_id).isdigit() else None
                    if rec:
                        icon_code = rec.get('icon')
                        if icon_code:
                            icon_obj = self.load_icon_for_code(icon_code)
            except Exception:
                icon_obj = None
            if icon_obj:
                self.slot_buttons[i].setIcon(icon_obj)
            else:
                # show placeholder icon to improve appearance
                try:
                    self.slot_buttons[i].setIcon(QIcon(self.placeholder_pixmap))
                except Exception:
                    self.slot_buttons[i].setIcon(QIcon())
            self.slot_buttons[i].setText(text)

        try:
            self.update_probability_display()
        except Exception:
            pass

    def edit_slot(self, button=None):
        # button may be provided by the lambda connection; otherwise try sender()
        src = button if button is not None else self.app.sender()
        if src is None:
            # nothing to do
            return
        try:
            idx = self.slot_buttons.index(src)
        except ValueError:
            return
        self.selected_index = idx
        slot = self.model.get_day(self.selected_day)[idx]
        iid = slot.get('id', '')
        self.item_id.setText(str(iid))
        # preencher label nome do item
        try:
            rec = None
            if str(iid).isdigit():
                rec = self.item_db.find_by_id(int(iid))
            if rec:
                self.item_name_label.setText(rec.get('name',''))
            else:
                self.item_name_label.setText("")
        except Exception:
            self.item_name_label.setText("")
        self.qty.setValue(slot.get('qty', 1))
        self.luck.setValue(slot.get('luck', 0))
        try:
            self.update_probability_display()
        except Exception:
            pass
        # preencher campos extras se presentes
        # jackpot é sempre 0 (não exposto na UI)
        try:
            self.num_replay.setValue(int(slot.get('num_replay', 0) or 0))
        except Exception:
            try:
                self.num_replay.setValue(0)
            except Exception:
                pass
        try:
            self.bulletin.setValue(int(slot.get('bulletin', 0) or 0))
        except Exception:
            try:
                self.bulletin.setValue(0)
            except Exception:
                pass
        try:
            if hasattr(self.highlight, 'setChecked'):
                self.highlight.setChecked(bool(slot.get('highlight', 0)))
        except Exception:
            pass
        try:
            self.p_plus1.setValue(float(slot.get('probability_plus1', 0.0) or 0.0))
            self.p_plus2.setValue(float(slot.get('probability_plus2', 0.0) or 0.0))
            self.p_plus3.setValue(float(slot.get('probability_plus3', 0.0) or 0.0))
        except Exception:
            pass
        # atualizar preview do ícone baseado no id do slot
        try:
            self.update_preview_by_item_id(slot.get('id', ''))
        except Exception:
            pass
        # update selected visual
        try:
            btn = self.slot_buttons[idx]
            if self.selected_button is not None and self.selected_button is not btn:
                self.selected_button.setProperty('selected', False)
                try:
                    self.selected_button.style().unpolish(self.selected_button)
                    self.selected_button.style().polish(self.selected_button)
                except Exception:
                    pass
                self.selected_button.update()
            btn.setProperty('selected', True)
            try:
                btn.style().unpolish(btn)
                btn.style().polish(btn)
            except Exception:
                pass
            btn.update()
            self.selected_button = btn
        except Exception:
            pass

    def save_slot(self):
        # store only numeric ID (if user pasted '40362 - Name', extract 40362)
        raw = self.item_id.text().strip()
        iid = ''
        try:
            import re
            m = re.search(r"(\d+)", raw)
            if m:
                iid = str(int(m.group(1)))
            else:
                # fallback: try direct int conversion
                iid = str(int(raw)) if raw and raw.isdigit() else raw
        except Exception:
            iid = raw
        day = self.model.get_day(self.selected_day)
        # Validação: impedir salvar um item sem ícone associado
        try:
            # só validar quando for um id numérico
            if str(iid).isdigit():
                rec = self.item_db.find_by_id(int(iid))
                if not rec:
                    QMessageBox.warning(self.window, 'Item inválido', 'Item não encontrado no banco de dados.')
                    return
                icon_token = rec.get('icon', '')
                if not icon_token:
                    QMessageBox.warning(self.window, 'Ícone ausente', 'Este item não possui ícone e não pode ser colocado.')
                    return
                # tentar carregamento rápido do ícone (confirma existência)
                try:
                    icon_ok = self.load_icon_for_code(icon_token)
                except Exception:
                    icon_ok = None
                if not icon_ok:
                    QMessageBox.warning(self.window, 'Ícone não encontrado', 'Ícone correspondente não foi encontrado no disco (UI/itemicon).')
                    return
        except Exception:
            # se algo falhar na validação, cancelar para segurança
            QMessageBox.warning(self.window, 'Validação falhou', 'Não foi possível validar o item; operação cancelada.')
            return
        # Validation horizontale : un palier = une ligne de 8 cases.
        # On empêche le palier courant de dépasser 100 %.
        try:
            cols = 8
            row = self.selected_index // cols
            start = row * cols
            end = start + cols
            new_luck = int(self.luck.value())
            row_total_without_current = 0

            for i in range(start, end):
                if i == self.selected_index:
                    continue
                try:
                    row_total_without_current += int(day[i].get('luck', 0) or 0)
                except Exception:
                    pass

            new_row_total = row_total_without_current + new_luck

            if new_row_total > 100:
                QMessageBox.warning(
                    self.window,
                    'Probabilité invalide',
                    f'Le palier {row + 1} dépasse 100 %.\n'
                    f'Total actuel sans cette case : {row_total_without_current} %.\n'
                    f'Valeur maximum possible pour cette case : {100 - row_total_without_current} %.'
                )
                return
        except Exception:
            pass

        # determine highlight value (support QCheckBox fallback)
        highlight_val = 0
        try:
            if hasattr(self.highlight, 'isChecked'):
                highlight_val = 1 if self.highlight.isChecked() else 0
            else:
                # QPushButton fallback: check text state
                highlight_val = 1 if getattr(self.highlight, 'text', lambda: '')() == '1' else 0
        except Exception:
            highlight_val = 0
        day[self.selected_index] = {
            'id': iid,
            'qty': self.qty.value(),
            'luck': self.luck.value(),
            'jackpot': 0,
            'num_replay': int(self.num_replay.value()),
            'bulletin': int(self.bulletin.value()),
            'highlight': int(highlight_val),
            'probability_plus1': float(self.p_plus1.value()),
            'probability_plus2': float(self.p_plus2.value()),
            'probability_plus3': float(self.p_plus3.value()),
        }
        self.load_day(self.selected_day)
        try:
            self.update_probability_display()
        except Exception:
            pass
        try:
            # atualizar preview com o novo valor salvo
            self.update_preview_by_item_id(iid)
        except Exception:
            pass

    def remove_item_from_slot(self):
        """Remove (reseta) o slot selecionado após confirmação do usuário."""
        try:
            idx = getattr(self, 'selected_index', None)
            if idx is None:
                return
            # confirmar
            resp = QMessageBox.question(self.window, 'Supprimer l’item', f'Deseja realmente remover o item do slot {idx}?', QMessageBox.Yes | QMessageBox.No)
            if resp != QMessageBox.Yes:
                return
            # resetar para valores padrão do modelo
            default_slot = {
                'id': '',
                'qty': 1,
                'luck': 0,
                'jackpot': 0,
                'num_replay': 0,
                'bulletin': 0,
                'highlight': 0,
                'probability_plus1': 0.0,
                'probability_plus2': 0.0,
                'probability_plus3': 0.0,
            }
            day = self.model.get_day(self.selected_day)
            day[self.selected_index] = default_slot
            # recarregar a interface para refletir a mudança
            self.load_day(self.selected_day)
            try:
                self.update_probability_display()
            except Exception:
                pass
            # limpar editor se este slot estiver ativo
            try:
                self.item_id.setText('')
                self.item_name_label.setText('')
                self.qty.setValue(1)
                self.luck.setValue(0)
                self.num_replay.setValue(0)
                self.bulletin.setValue(0)
                if hasattr(self.highlight, 'setChecked'):
                    self.highlight.setChecked(False)
                self.p_plus1.setValue(0.0)
                self.p_plus2.setValue(0.0)
                self.p_plus3.setValue(0.0)
                self._set_preview_pixmap(None)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self.window, 'Erro', f'Falha ao Supprimer l’item: {e}')

    def load_icon_for_code(self, icon_code):
        """Tenta carregar um QIcon a partir de vários caminhos de assets com base no código do ícone."""
        if not icon_code:
            return None
        # cache check
        if icon_code in self.icon_cache:
            pix = self.icon_cache[icon_code]
            try:
                return QIcon(pix)
            except Exception:
                pass

        # possíveis pastas onde o usuário pode colocar os ícones
        # Preferir a pasta do jogo: UI\itemicon (inclui .dds)
        # gerar variações do token do ícone (ex: I00427, 00427, 427)
        variants = [icon_code]
        # strip leading non-digits (ex: I00427 -> 00427)
        import re
        m = re.search(r"(\d+)$", icon_code)
        if m:
            digits = m.group(1)
            if digits not in variants:
                variants.append(digits)
            # strip leading zeros
            nz = digits.lstrip('0')
            if nz and nz not in variants:
                variants.append(nz)
        # also try lowercase/uppercase
        low = icon_code.lower()
        high = icon_code.upper()
        if low not in variants:
            variants.append(low)
        if high not in variants:
            variants.append(high)

        candidates = []
        for v in variants:
            candidates.extend([
                os.path.join(self.base_dir, 'UI', 'itemicon', f'{v}.dds'),
                os.path.join(self.base_dir, 'UI', 'itemicon', f'{v}.png'),
                os.path.join(self.base_dir, 'UI', 'itemicon', f'{v}.jpg'),
                os.path.join(self.base_dir, 'UI', 'itemicon', f'{v}.ico'),
                os.path.join(self.base_dir, 'assets', 'icons', f'{v}.dds'),
                os.path.join(self.base_dir, 'assets', 'icons', f'{v}.png'),
                os.path.join(self.base_dir, 'assets', 'icons', f'{v}.jpg'),
                os.path.join(self.base_dir, 'assets', 'icons', f'{v}.ico'),
                os.path.join(self.base_dir, 'assets', f'{v}.png'),
                os.path.join(self.base_dir, f'{v}.png'),
            ])

        for p in candidates:
            if not os.path.isfile(p):
                print(f'[DEBUG] candidate not found: {p}', flush=True)
                continue
            _, ext = os.path.splitext(p)
            ext = ext.lower()
            # handle .dds via Pillow if available
            if ext == '.dds':
                # try pure-python DDS loader first (will not modify files on disk)
                try:
                    rgba, w, h = self._load_dds_rgba(p)
                    if rgba is not None:
                        # create QImage from raw RGBA bytes
                        fmt = QImage.Format_RGBA8888 if hasattr(QImage, 'Format_RGBA8888') else QImage.Format_ARGB32
                        img = QImage(bytes(rgba), w, h, QImage.Format_RGBA8888)
                        if not img.isNull():
                            pix = QPixmap.fromImage(img)
                            self.icon_cache[icon_code] = pix
                            print(f'[DEBUG] loaded .dds via internal decoder: {p}', flush=True)
                            return QIcon(pix)
                except Exception as e:
                    print(f'[DEBUG] internal DDS loader failed for {p}: {e}', flush=True)
                # as a last resort, try pillow if available (in-memory) or texconv fallback
                if PIL_AVAILABLE:
                    try:
                        with Image.open(p) as im:
                            im = im.convert('RGBA')
                            buf = BytesIO()
                            im.save(buf, format='PNG')
                            data = buf.getvalue()
                            pix = QPixmap()
                            if pix.loadFromData(data, 'PNG'):
                                print(f'[DEBUG] loaded .dds via PIL (fallback): {p}', flush=True)
                                self.icon_cache[icon_code] = pix
                                return QIcon(pix)
                    except Exception as e:
                        print(f'[DEBUG] PIL failed to load .dds: {e}', flush=True)
                # try texconv if present (does not overwrite original files)
                texconv_path = shutil.which('texconv.exe') or shutil.which('texconv')
                if texconv_path:
                    try:
                        cache_dir = os.path.join(self.base_dir, 'UI', 'itemicon', '.cache_png')
                        os.makedirs(cache_dir, exist_ok=True)
                        cmd = [texconv_path, '-ft', 'PNG', '-o', cache_dir, p]
                        proc = subprocess.run(cmd, capture_output=True)
                        if proc.returncode == 0:
                            base = os.path.splitext(os.path.basename(p))[0]
                            conv = os.path.join(cache_dir, base + '.png')
                            if os.path.isfile(conv):
                                pix = QPixmap(conv)
                                if not pix.isNull():
                                    print(f'[DEBUG] converted .dds with texconv: {conv}', flush=True)
                                    self.icon_cache[icon_code] = pix
                                    return QIcon(pix)
                    except Exception as e:
                        print(f'[DEBUG] texconv conversion failed: {e}', flush=True)
                continue
            else:
                try:
                    pix = QPixmap(p)
                    if not pix.isNull():
                        print(f'[DEBUG] loaded image: {p}', flush=True)
                        self.icon_cache[icon_code] = pix
                        return QIcon(pix)
                except Exception:
                    print(f'[DEBUG] exception loading image with QPixmap: {p}', flush=True)
                    continue
        # if we get here, no icon was loadable
        return None

    # ---- DDS decoder (supports DXT1, DXT3, DXT5) ----
    def _load_dds_rgba(self, path):
        """Return (rgba_bytes, width, height) or (None,0,0) on failure."""
        import struct
        try:
            with open(path, 'rb') as f:
                magic = f.read(4)
                if magic != b'DDS ':
                    return (None, 0, 0)
                header = f.read(124)
                if len(header) != 124:
                    return (None, 0, 0)
                # unpack header
                dwSize, dwFlags, dwHeight, dwWidth, dwPitchOrLinearSize, dwDepth, dwMipMapCount = struct.unpack_from('<7I', header, 0)
                # pixel format is at offset 76 (relative to header start)
                ddspf = header[76:76+32]
                # ddspf layout: dwSize(4), dwFlags(4), dwFourCC(4), dwRGBBitCount(4), dwRBitMask(4), dwGBitMask(4), dwBBitMask(4), dwABitMask(4)
                try:
                    pf_size, pf_flags, pf_fourcc_bytes, pf_rgbbitcount, pf_rmask, pf_gmask, pf_bmask, pf_amask = struct.unpack_from('<II4sI4I', ddspf, 0)
                    try:
                        fourcc_s = pf_fourcc_bytes.decode('ascii').rstrip('\x00')
                    except Exception:
                        fourcc_s = ''
                except Exception:
                    # robust fallback: try to unpack as integers and convert the third as fourcc int
                    try:
                        vals = struct.unpack_from('<8I', ddspf.ljust(32, b'\x00'), 0)
                        pf_size = vals[0]
                        pf_flags = vals[1]
                        pf_fourcc_int = vals[2]
                        pf_rgbbitcount = vals[3]
                        pf_rmask = vals[4]
                        pf_gmask = vals[5]
                        pf_bmask = vals[6]
                        pf_amask = vals[7]
                        try:
                            fourcc_s = struct.pack('<I', pf_fourcc_int).decode('ascii').rstrip('\x00')
                        except Exception:
                            fourcc_s = ''
                    except Exception:
                        fourcc_s = ''
                width = dwWidth
                height = dwHeight
                # compressed formats
                if fourcc_s.strip() in ('DXT1','DXT3','DXT5'):
                    data = f.read()
                    if fourcc_s.strip() == 'DXT1':
                        rgba = self._decompress_dxt1(width, height, data)
                        return (rgba, width, height) if rgba is not None else (None,0,0)
                    elif fourcc_s.strip() == 'DXT3':
                        rgba = self._decompress_dxt3(width, height, data)
                        return (rgba, width, height) if rgba is not None else (None,0,0)
                    elif fourcc_s.strip() == 'DXT5':
                        rgba = self._decompress_dxt5(width, height, data)
                        return (rgba, width, height) if rgba is not None else (None,0,0)
                else:
                    # unsupported fourcc
                    return (None,0,0)
        except Exception as e:
            print(f'[DEBUG] _load_dds_rgba exception: {e}', flush=True)
            return (None,0,0)

    def _rgb565_to_rgb8(self, v):
        # v: 16-bit 5-6-5
        r = (v >> 11) & 0x1F
        g = (v >> 5) & 0x3F
        b = v & 0x1F
        r = (r << 3) | (r >> 2)
        g = (g << 2) | (g >> 4)
        b = (b << 3) | (b >> 2)
        return r, g, b

    def _decompress_dxt1(self, w, h, data):
        import struct
        out = bytearray(w * h * 4)
        src_offset = 0
        def clamp(x, a, b):
            return a if x < a else (b if x > b else x)
        for y_block in range(0, h, 4):
            for x_block in range(0, w, 4):
                if src_offset + 8 > len(data):
                    return None
                c0, c1 = struct.unpack_from('<HH', data, src_offset)
                src_offset += 4
                bits = struct.unpack_from('<I', data, src_offset)[0]
                src_offset += 4
                r0,g0,b0 = self._rgb565_to_rgb8(c0)
                r1,g1,b1 = self._rgb565_to_rgb8(c1)
                colors = [(r0,g0,b0,255),(r1,g1,b1,255)]
                if c0 > c1:
                    # 4-color block
                    colors.append(((2*r0 + r1)//3, (2*g0 + g1)//3, (2*b0 + b1)//3, 255))
                    colors.append(((r0 + 2*r1)//3, (g0 + 2*g1)//3, (b0 + 2*b1)//3, 255))
                else:
                    # 3-color + transparent
                    colors.append(((r0 + r1)//2, (g0 + g1)//2, (b0 + b1)//2, 255))
                    colors.append((0,0,0,0))
                for row in range(4):
                    for col in range(4):
                        pixel_index = (bits >> (2 * (4*row + col))) & 0x03
                        color = colors[pixel_index]
                        px = (y_block + row) * w + (x_block + col)
                        if (x_block + col) < w and (y_block + row) < h:
                            i = px * 4
                            out[i:i+4] = bytes((color[0], color[1], color[2], color[3]))
        return bytes(out)

    def _decompress_dxt3(self, w, h, data):
        import struct
        out = bytearray(w * h * 4)
        src_offset = 0
        for y_block in range(0, h, 4):
            for x_block in range(0, w, 4):
                if src_offset + 16 > len(data):
                    return None
                # alpha: 8 bytes, 4 bits per pixel (row-major)
                a0 = struct.unpack_from('<Q', data, src_offset)[0]
                src_offset += 8
                # color as DXT1
                c0, c1 = struct.unpack_from('<HH', data, src_offset)
                src_offset += 4
                bits = struct.unpack_from('<I', data, src_offset)[0]
                src_offset += 4
                r0,g0,b0 = self._rgb565_to_rgb8(c0)
                r1,g1,b1 = self._rgb565_to_rgb8(c1)
                colors = [(r0,g0,b0),(r1,g1,b1)]
                colors.append(((2*r0 + r1)//3, (2*g0 + g1)//3, (2*b0 + b1)//3))
                colors.append(((r0 + 2*r1)//3, (g0 + 2*g1)//3, (b0 + 2*b1)//3))
                for row in range(4):
                    for col in range(4):
                        alpha4 = (a0 >> (4 * (4*row + col))) & 0xF
                        alpha = (alpha4 << 4) | alpha4
                        pixel_index = (bits >> (2 * (4*row + col))) & 0x03
                        color = colors[pixel_index]
                        px = (y_block + row) * w + (x_block + col)
                        if (x_block + col) < w and (y_block + row) < h:
                            i = px * 4
                            out[i:i+4] = bytes((color[0], color[1], color[2], alpha))
        return bytes(out)

    def _decompress_dxt5(self, w, h, data):
        import struct
        out = bytearray(w * h * 4)
        src_offset = 0
        for y_block in range(0, h, 4):
            for x_block in range(0, w, 4):
                if src_offset + 16 > len(data):
                    return None
                a0 = data[src_offset]
                a1 = data[src_offset+1]
                a_bits = data[src_offset+2:src_offset+8]
                src_offset += 8
                # build 48-bit value for alpha indices
                a_bit_val = 0
                for i in range(6):
                    a_bit_val |= (a_bits[i] << (8*i))
                # read color block
                c0, c1 = struct.unpack_from('<HH', data, src_offset)
                src_offset += 4
                bits = struct.unpack_from('<I', data, src_offset)[0]
                src_offset += 4
                r0,g0,b0 = self._rgb565_to_rgb8(c0)
                r1,g1,b1 = self._rgb565_to_rgb8(c1)
                colors = [(r0,g0,b0,255),(r1,g1,b1,255)]
                if c0 > c1:
                    colors.append(((2*r0 + r1)//3, (2*g0 + g1)//3, (2*b0 + b1)//3, 255))
                    colors.append(((r0 + 2*r1)//3, (g0 + 2*g1)//3, (b0 + 2*b1)//3, 255))
                else:
                    colors.append(((r0 + r1)//2, (g0 + g1)//2, (b0 + b1)//2, 255))
                    colors.append((0,0,0,0))
                # alpha palette
                alpha_vals = [a0, a1]
                if a0 > a1:
                    for i in range(1,6):
                        alpha_vals.append((( (6 - i) * a0 + i * a1) // 6))
                else:
                    for i in range(1,4):
                        alpha_vals.append((( (4 - i) * a0 + i * a1) // 4))
                    alpha_vals += [0,255]
                # decode pixels
                for row in range(4):
                    for col in range(4):
                        idx = 3 * (4*row + col)
                        alpha_index = (a_bit_val >> idx) & 0x07
                        alpha = alpha_vals[alpha_index]
                        pixel_index = (bits >> (2 * (4*row + col))) & 0x03
                        color = colors[pixel_index]
                        px = (y_block + row) * w + (x_block + col)
                        if (x_block + col) < w and (y_block + row) < h:
                            i = px * 4
                            out[i:i+4] = bytes((color[0], color[1], color[2], alpha))
        return bytes(out)

    def search_item(self, force_search=False):
        """Unifica busca e sugestão.
        - if force_search=True: prompt for a search term (like find_item_dialog)
        - else: if item_id has text, suggest based on it; if empty, prompt for text and search
        """
        term = self.item_id.text().strip()
        if force_search or not term:
            # prompt for search term
            term, ok = QInputDialog.getText(self.window, 'Rechercher un item', 'Nome ou ID do item:')
            if not ok or not term:
                return
        # build results
        results = []
        if term.strip().isdigit():
            rec = self.item_db.find_by_id(int(term.strip()))
            if rec:
                results.append((int(term.strip()), rec.get('name', ''), rec.get('icon', '')))
        results.extend(self.item_db.find_by_name(term))
        # fuzzy digits match (like previous suggest)
        digits = ''.join(ch for ch in term if ch.isdigit())
        if digits:
            for iid, rec in self.item_db.by_id.items():
                if digits in str(iid):
                    tup = (iid, rec.get('name',''), rec.get('icon',''))
                    if tup not in results:
                        results.append(tup)
        if not results:
            QMessageBox.information(self.window, 'Nenhum resultado', 'Nenhum item encontrado para: ' + term)
            return
        items = [f"{iid} - {name}" for iid, name, icon in results]
        if len(items) == 1:
            chosen = items[0]
        else:
            chosen, ok = QInputDialog.getItem(self.window, 'Resultados', 'Escolha:', items, 0, False)
            if not ok:
                return
        iid = int(chosen.split('-')[0].strip())
        rec = self.item_db.find_by_id(iid)
        if rec:
            self.item_id.setText(str(iid))
            # atualizar preview imediatamente para refletir a seleção
            try:
                self.update_preview_by_item_id(iid)
            except Exception:
                pass
            try:
                self.item_name_label.setText(rec.get('name',''))
            except Exception:
                pass
            QMessageBox.information(self.window, 'Item Selecionado', f"{iid} - {rec.get('name','')}")

    def _on_completer_activated(self, text):
        # text like '40362 - Item Name' -> extract id
        try:
            iid = int(text.split('-')[0].strip())
        except Exception:
            return
        rec = self.item_db.find_by_id(iid)
        if rec:
            self.item_id.setText(str(iid))
            try:
                self.item_name_label.setText(rec.get('name',''))
            except Exception:
                pass
            # update preview icon if exists
            try:
                icon_token = rec.get('icon')
                print("ICONE CHERCHEE =", icon_token)
                pix = self.load_icon_for_code(icon_token) if icon_token else None
                if pix:
                    # pix may be QIcon or QPixmap
                    if isinstance(pix, QIcon):
                        pm = pix.pixmap(64,64)
                    else:
                        pm = pix
                    try:
                        self.icon_preview.setPixmap(pm.scaled(64,64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    except Exception:
                        self.icon_preview.setPixmap(pm)
            except Exception:
                pass

    def _set_preview_pixmap(self, icon_obj):
        """Define o pixmap de preview a partir de QIcon ou QPixmap."""
        try:
            if not hasattr(self, 'icon_preview'):
                return
            pm = None
            if icon_obj is None:
                # restore placeholder
                try:
                    self.icon_preview.setPixmap(self.placeholder_pixmap.scaled(self.icon_preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
                except Exception:
                    pass
                return
            # icon_obj may be QIcon or QPixmap
            try:
                from PySide6.QtGui import QIcon, QPixmap
                if isinstance(icon_obj, QIcon):
                    # request a decent size
                    size = self.icon_preview.size()
                    pm = icon_obj.pixmap(size.width(), size.height())
                else:
                    pm = icon_obj
            except Exception:
                pm = None
            if pm:
                try:
                    self.icon_preview.setPixmap(pm.scaled(self.icon_preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
                except Exception:
                    try:
                        self.icon_preview.setPixmap(pm)
                    except Exception:
                        pass
        except Exception:
            pass

    def update_preview_by_item_id(self, item_id):
        """Carrega e atualiza o preview com base no item_id (int or str)."""
        try:
            if not item_id:
                self._set_preview_pixmap(None)
                return
            iid = int(item_id) if str(item_id).isdigit() else None
            if iid is None:
                # maybe raw string with digits
                import re
                m = re.search(r"(\d+)", str(item_id))
                if m:
                    iid = int(m.group(1))
            if iid is None:
                self._set_preview_pixmap(None)
                return
            rec = None
            try:
                rec = self.item_db.find_by_id(iid)
            except Exception:
                rec = None
            if not rec:
                self._set_preview_pixmap(None)
                return
            icon_token = rec.get('icon')
            if not icon_token:
                self._set_preview_pixmap(None)
                return
            icon_obj = self.load_icon_for_code(icon_token)
            if icon_obj:
                self._set_preview_pixmap(icon_obj)
            else:
                self._set_preview_pixmap(None)
        except Exception:
            pass

    def _on_item_text_edited(self, text):
        # trigger completion in near-real-time but debounce to avoid UI stalls
        try:
            if not text or len(text.strip()) < 1:
                return
            self._pending_completer_text = text
            # shorter debounce for snappier feedback
            self._completer_timer.start(75)
        except Exception:
            pass

    def _update_completer_model(self):
        try:
            q = (self._pending_completer_text or '').strip().lower()
            if not q:
                return
            results = []
            # prefer name matches, limit results to keep popup responsive
            limit = 100
            for iid, lname in self._search_index:
                if q in lname or q in str(iid):
                    # restore original-cased name from by_id
                    name = self.item_db.by_id.get(iid, {}).get('name', '')
                    results.append(f"{iid} - {name}")
                    if len(results) >= limit:
                        break
            model = QStringListModel(results, self.window)
            self.completer.setModel(model)
            if results:
                try:
                    self.completer.complete()
                except Exception:
                    pass
        except Exception:
            pass

    def save_all(self):
        path, _ = QFileDialog.getSaveFileName(self.window, "Salvar JSON", filter="JSON Files (*.json)")
        if not path:
            return
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.model.data, f, ensure_ascii=False, indent=2)
        QMessageBox.information(self.window, "Salvo", "Arquivo salvo com sucesso")

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self.window, "Abrir JSON", filter="JSON Files (*.json)")
        if not path:
            return
        with open(path, 'r', encoding='utf-8') as f:
            self.model.data = json.load(f)
        self.load_day(self.day_combo.currentIndex())
        try:
            self.update_probability_display()
        except Exception:
            pass
        QMessageBox.information(self.window, "Aberto", "Arquivo carregado")

    def export_sql(self):
        # escolher formato primeiro
        fmt, ok = QInputDialog.getItem(self.window, 'Formato', 'Escolha o formato de exportação:', ['SQL', 'CSV'], 0, False)
        if not ok:
            return
        sel = self.get_selected_alq_type()
        # Se não houver seleção, pedir lottery_id manualmente como fallback (comportamento antigo)
        if not sel:
            lottery_text, ok = QInputDialog.getText(self.window, 'Lottery ID', 'Digite lottery_id (ex: 40362):')
            if not ok:
                return
            try:
                lottery_id = int(lottery_text)
            except Exception:
                QMessageBox.warning(self.window, 'Erro', 'Lottery ID inválido')
                return
            if fmt == 'SQL':
                path, _ = QFileDialog.getSaveFileName(self.window, "Exporter SQL", filter="SQL Files (*.sql)")
                if not path:
                    return
                sql = self.model.export_sql_for_lottery(lottery_id)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(sql)
                QMessageBox.information(self.window, "Exportado", "SQL salvo com sucesso")
            else:
                path, _ = QFileDialog.getSaveFileName(self.window, "Exporter CSV", filter="CSV Files (*.csv)")
                if not path:
                    return
                csv = self.model.export_csv_for_lottery(lottery_id)
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(csv)
                QMessageBox.information(self.window, "Exportado", "CSV salvo com sucesso")
            return

        # comportamento quando há seleção de tipo
        if sel == 'Alq-N' or sel == 'Alq-M':
            lottery_id = 34279 if sel == 'Alq-N' else 40362
            if fmt == 'SQL':
                fname = f'Table_lottery{time.strftime("%d%m%y%H%M")}_{"N" if sel=="Alq-N" else "M"}.sql'
                path, _ = QFileDialog.getSaveFileName(self.window, 'Exporter SQL', fname, 'SQL Files (*.sql)')
                if not path:
                    return
                sql = self.model.export_sql_for_lottery(lottery_id)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(sql)
                QMessageBox.information(self.window, 'Exportado', f'SQL ({sel}) salvo com sucesso')
            else:
                fname = f'Table_lottery{time.strftime("%d%m%y%H%M")}_{"N" if sel=="Alq-N" else "M"}.csv'
                path, _ = QFileDialog.getSaveFileName(self.window, 'Exporter CSV', fname, 'CSV Files (*.csv)')
                if not path:
                    return
                csv = self.model.export_csv_for_lottery(lottery_id)
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(csv)
                QMessageBox.information(self.window, 'Exportado', f'CSV ({sel}) salvo com sucesso')
            return

        if sel == 'Alq-S':
            lottery_id = 40362
            if fmt == 'SQL':
                fname = f'Table_high_lottery{time.strftime("%d%m%y%H%M")}_S.sql'
                path, _ = QFileDialog.getSaveFileName(self.window, 'Exporter SQL', fname, 'SQL Files (*.sql)')
                if not path:
                    return
                sql = self.model.export_sql_for_high_lottery(lottery_id)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(sql)
                QMessageBox.information(self.window, 'Exportado', 'SQL (Alq-S) salvo com sucesso')
            else:
                fname = f'Table_high_lottery{time.strftime("%d%m%y%H%M")}_S.csv'
                path, _ = QFileDialog.getSaveFileName(self.window, 'Exporter CSV', fname, 'CSV Files (*.csv)')
                if not path:
                    return
                csv = self.model.export_csv_for_high_lottery(lottery_id)
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(csv)
                QMessageBox.information(self.window, 'Exportado', 'CSV (Alq-S) salvo com sucesso')
            return
        
        

    def import_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self.window,
            "Importer CSV",
            filter="CSV Files (*.csv)"
        )

        if not path:
            return

        try:
            import csv

            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                slots = self.model.get_day(self.day_combo.currentIndex())

                for i, row in enumerate(reader):
                    if i >= len(slots):
                        break

                    slots[i] = {
                        'id': row.get('item_id', ''),
                        'qty': int(row.get('item_amount', 1)),
                        'luck': int(float(row.get('probability', 0))),
                        'jackpot': 0,
                        'num_replay': int(row.get('num_replay', 0)),
                        'bulletin': int(row.get('bulletin', 0)),
                        'highlight': int(row.get('highlight', 0)),
                        'probability_plus1': float(row.get('probability_plus1', 0)),
                        'probability_plus2': float(row.get('probability_plus2', 0)),
                        'probability_plus3': float(row.get('probability_plus3', 0)),
                    }

            self.load_day(self.day_combo.currentIndex())
            try:
                self.update_probability_display()
            except Exception:
                pass

            QMessageBox.information(
                self.window,
                "Import CSV",
                "CSV importé avec succès"
            )

        except Exception as e:
            QMessageBox.critical(
                self.window,
                "Erreur",
                f"Erreur import CSV : {e}"
            )

if __name__ == "__main__":
    app = AlchemyApp()
    app.run()