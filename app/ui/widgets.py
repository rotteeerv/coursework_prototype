from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QFormLayout, QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QMessageBox,
    QHBoxLayout, QGroupBox, QHeaderView, QFileDialog, QProgressBar, QTabWidget
)
from PySide6.QtCore import QDate, Qt
from PySide6.QtCharts import (
    QChart, QChartView, QPieSeries, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis
)
from app.services import repo
from . import styles

# ----------------- Базовий контейнер вкладок -----------------
class FinanceTabs(QTabWidget):
    def __init__(self):
        super().__init__()
        self.dashboard = Dashboard()
        self.transactions = Transactions()
        self.categories = Categories()
        self.budgets = Budgets()

        self.addTab(self.dashboard, "Дашборд")
        self.addTab(self.transactions, "Транзакції")
        self.addTab(self.categories, "Категорії")
        self.addTab(self.budgets, "Бюджети")

# ----------------- Дашборд -----------------
class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(styles.LIGHT)
        root = QVBoxLayout(self)

        filt_box = QGroupBox("Період")
        filt = QHBoxLayout(filt_box)
        self.month = QLineEdit(); self.month.setPlaceholderText("YYYY-MM")
        self.month.setText(QDate.currentDate().toString("yyyy-MM"))
        btn = QPushButton("Оновити"); btn.clicked.connect(self.refresh)
        filt.addWidget(QLabel("Місяць:")); filt.addWidget(self.month); filt.addStretch(1); filt.addWidget(btn)
        root.addWidget(filt_box)

        totals_box = QGroupBox("Підсумки")
        totals = QHBoxLayout(totals_box)
        self.lbl_income = QLabel("Дохід: 0.00")
        self.lbl_expense = QLabel("Витрати: 0.00")
        self.lbl_net = QLabel("Нетто: 0.00")
        for w in (self.lbl_income, self.lbl_expense, self.lbl_net):
            w.setStyleSheet("font-size: 16px;")
        totals.addWidget(self.lbl_income); totals.addWidget(self.lbl_expense); totals.addWidget(self.lbl_net); totals.addStretch(1)
        root.addWidget(totals_box)

        charts_box = QGroupBox("Візуалізація")
        charts = QHBoxLayout(charts_box)
        self.pie_view = QChartView()
        self.bar_view = QChartView()
        charts.addWidget(self.pie_view)
        charts.addWidget(self.bar_view)
        root.addWidget(charts_box)

        cat_box = QGroupBox("Витрати по категоріях")
        cat_layout = QVBoxLayout(cat_box)
        self.tbl = QTableWidget(0, 2)
        self.tbl.setHorizontalHeaderLabels(["Категорія", "Сума"])
        self.tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        cat_layout.addWidget(self.tbl)
        root.addWidget(cat_box)

        self.refresh()

    def refresh(self):
        m = self.month.text().strip()
        if not m:
            QMessageBox.warning(self, "Помилка", "Вкажіть місяць у форматі YYYY-MM."); return

        totals = repo.totals_for_month(m)
        self.lbl_income.setText(f"Дохід: {totals['income']:.2f}")
        self.lbl_expense.setText(f"Витрати: {totals['expense']:.2f}")
        self.lbl_net.setText(f"Нетто: {totals['net']:.2f}")

        rows = list(repo.expenses_by_category(m))
        self.tbl.setRowCount(0)
        for name, total in rows:
            r = self.tbl.rowCount(); self.tbl.insertRow(r)
            self.tbl.setItem(r, 0, QTableWidgetItem(name))
            self.tbl.setItem(r, 1, QTableWidgetItem(f"{total:.2f}"))

        pie = QPieSeries()
        for name, total in rows:
            if total > 0:
                pie.append(name, total)
        chart_p = QChart(); chart_p.addSeries(pie); chart_p.setTitle("Структура витрат")
        chart_p.legend().setVisible(True)
        self.pie_view.setChart(chart_p)

        set_inc = QBarSet("Дохід"); set_inc.append([totals["income"]])
        set_exp = QBarSet("Витрати"); set_exp.append([totals["expense"]])
        set_net = QBarSet("Нетто"); set_net.append([totals["net"]])
        series = QBarSeries(); series.append(set_inc); series.append(set_exp); series.append(set_net)
        chart_b = QChart(); chart_b.addSeries(series); chart_b.setTitle("Підсумки місяця")
        axis_x = QBarCategoryAxis(); axis_x.append([m])
        axis_y = QValueAxis(); axis_y.setLabelFormat("%.0f")
        chart_b.addAxis(axis_x, Qt.AlignBottom); series.attachAxis(axis_x)
        chart_b.addAxis(axis_y, Qt.AlignLeft);   series.attachAxis(axis_y)
        chart_b.legend().setVisible(True)
        self.bar_view.setChart(chart_b)

# ----------------- Категорії (CRUD) -----------------
class Categories(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(styles.LIGHT)
        root = QVBoxLayout(self)

        form_box = QGroupBox("Створити / оновити категорію")
        form = QFormLayout(form_box)
        self.cat_id_hidden = QLineEdit(); self.cat_id_hidden.setVisible(False)
        self.name = QLineEdit()
        self.type = QComboBox(); self.type.addItems(["income", "expense"])
        btn_add = QPushButton("Додати"); btn_add.clicked.connect(self.add_category)
        btn_update = QPushButton("Оновити вибрану"); btn_update.clicked.connect(self.update_selected)
        btn_delete = QPushButton("Видалити вибрану"); btn_delete.clicked.connect(self.delete_selected)
        actions = QHBoxLayout(); actions.addWidget(btn_add); actions.addWidget(btn_update); actions.addWidget(btn_delete); actions.addStretch(1)
        form.addRow(self.cat_id_hidden)
        form.addRow("Назва", self.name); form.addRow("Тип", self.type); form.addRow(actions)
        root.addWidget(form_box)

        seeds_btn = QPushButton("Додати базові категорії"); seeds_btn.clicked.connect(self.add_seeds)
        root.addWidget(seeds_btn)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["ID", "Назва", "Тип"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.cellClicked.connect(self._on_row_click)
        root.addWidget(self.table)
        self.refresh()

    def _selected_cat_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0: return None
        return int(self.table.item(row, 0).text())

    def _on_row_click(self, row: int, col: int):
        self.cat_id_hidden.setText(self.table.item(row, 0).text())
        self.name.setText(self.table.item(row, 1).text())
        t = self.table.item(row, 2).text()
        self.type.setCurrentIndex(0 if t == "income" else 1)

    def add_category(self):
        n = self.name.text().strip(); t = self.type.currentText()
        if not n:
            QMessageBox.warning(self, "Помилка", "Введіть назву категорії."); return
        repo.create_category(repo.CategoryIn(name=n, type=t))
        self.name.clear(); self.refresh()

    def update_selected(self):
        cid = self._selected_cat_id()
        if not cid:
            QMessageBox.information(self, "Інфо", "Виберіть рядок у таблиці."); return
        n = self.name.text().strip(); t = self.type.currentText()
        if not n:
            QMessageBox.warning(self, "Помилка", "Назва порожня."); return
        repo.update_category(cid, n, t); self.refresh()

    def delete_selected(self):
        cid = self._selected_cat_id()
        if not cid:
            QMessageBox.information(self, "Інфо", "Виберіть рядок у таблиці."); return
        repo.delete_category(cid); self.refresh()

    def add_seeds(self):
        for n, t in [("Зарплата","income"),("Подарунок","income"),("Їжа","expense"),
                     ("Транспорт","expense"),("Оренда","expense"),("Здоров'я","expense"),
                     ("Комунальні","expense"),("Розваги","expense")]:
            try: repo.create_category(repo.CategoryIn(name=n, type=t))
            except Exception: pass
        self.refresh()

    def refresh(self):
        cats = repo.list_categories()
        self.table.setRowCount(0)
        for c in cats:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(c.id)))
            self.table.setItem(r, 1, QTableWidgetItem(c.name))
            self.table.setItem(r, 2, QTableWidgetItem(c.type))

# ----------------- Транзакції (CRUD, БЕЗ фільтра дат) -----------------
class Transactions(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(styles.LIGHT)
        root = QVBoxLayout(self)

        form_box = QGroupBox("Нова / редагування транзакції")
        form = QFormLayout(form_box)
        self.tx_id_hidden = QLineEdit(); self.tx_id_hidden.setVisible(False)
        self.date = QDateEdit(); self.date.setDate(QDate.currentDate()); self.date.setCalendarPopup(True)
        self.amount = QDoubleSpinBox(); self.amount.setMinimum(-1e12); self.amount.setMaximum(1e12); self.amount.setDecimals(2); self.amount.setValue(100.00)
        self.amount.setToolTip("Плюс — дохід, мінус — витрата. Нуль заборонено.")
        self.desc = QLineEdit()
        self.category = QComboBox()
        btn_add = QPushButton("Додати"); btn_add.clicked.connect(self.add_tx)
        btn_update = QPushButton("Оновити вибрану"); btn_update.clicked.connect(self.edit_selected)
        btn_delete = QPushButton("Видалити вибрану"); btn_delete.clicked.connect(self.delete_selected)
        actions = QHBoxLayout(); actions.addWidget(btn_add); actions.addWidget(btn_update); actions.addWidget(btn_delete); actions.addStretch(1)
        form.addRow(self.tx_id_hidden)
        form.addRow("Дата", self.date)
        form.addRow("Сума (+дохід / -витрата)", self.amount)
        form.addRow("Опис", self.desc)
        form.addRow("Категорія", self.category)
        form.addRow(actions)
        root.addWidget(form_box)

        # Панель дій: только пошук + кнопки імпорт/експорт
        panel = QHBoxLayout()
        self.q = QLineEdit(); self.q.setPlaceholderText("Пошук в описі…")
        btn_filter = QPushButton("Оновити"); btn_filter.clicked.connect(self.refresh)
        btn_export = QPushButton("Експорт CSV"); btn_export.clicked.connect(self.do_export)
        btn_import = QPushButton("Імпорт CSV"); btn_import.clicked.connect(self.do_import)
        panel.addWidget(self.q); panel.addWidget(btn_filter)
        panel.addStretch(1); panel.addWidget(btn_export); panel.addWidget(btn_import)
        root.addLayout(panel)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["ID", "Дата", "Сума", "Опис", "Категорія"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.cellClicked.connect(self._on_row_click)
        root.addWidget(self.table)

        self.refresh()

    def _reload_categories(self):
        self.category.clear()
        for c in repo.list_categories():
            self.category.addItem(f"{c.name} ({c.type})", c.id)

    def _selected_tx_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0: return None
        return int(self.table.item(row, 0).text())

    def _on_row_click(self, row: int, col: int):
        self.tx_id_hidden.setText(self.table.item(row, 0).text())
        self.date.setDate(QDate.fromString(self.table.item(row, 1).text(), "yyyy-MM-dd"))
        self.amount.setValue(float(self.table.item(row, 2).text()))
        self.desc.setText(self.table.item(row, 3).text())

    def add_tx(self):
        self._reload_categories()
        amt = float(self.amount.value())
        if abs(amt) < 1e-9:
            QMessageBox.warning(self, "Помилка валідації", "Сума не може бути 0.00"); return
        cat_id = self.category.currentData()
        if cat_id is None:
            QMessageBox.warning(self, "Помилка", "Створіть і виберіть категорію."); return
        dt = self.date.date().toPython()
        desc = self.desc.text().strip()
        repo.create_transaction(repo.TransactionIn(date=dt, amount=amt, description=desc, category_id=cat_id))
        self.desc.clear(); self.amount.setValue(100.00)
        self.refresh()

    def edit_selected(self):
        tx_id = self._selected_tx_id()
        if not tx_id:
            QMessageBox.information(self, "Інфо", "Виберіть рядок у таблиці."); return
        cat_id = self.category.currentData()
        if cat_id is None:
            QMessageBox.warning(self, "Помилка", "Оберіть категорію."); return
        repo.update_transaction(
            tx_id,
            date_=self.date.date().toPython(),
            amount=float(self.amount.value()),
            description=self.desc.text().strip(),
            category_id=cat_id
        )
        self.refresh()

    def delete_selected(self):
        tx_id = self._selected_tx_id()
        if not tx_id:
            QMessageBox.information(self, "Інфо", "Виберіть рядок у таблиці."); return
        repo.delete_transaction(tx_id)
        self.refresh()

    def do_export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Зберегти CSV", "transactions.csv", "CSV (*.csv)")
        if not path: return
        n = repo.export_transactions_csv(path)
        QMessageBox.information(self, "Експорт", f"Експортовано рядків: {n}")

    def do_import(self):
        path, _ = QFileDialog.getOpenFileName(self, "Обрати CSV", "", "CSV (*.csv)")
        if not path: return
        n = repo.import_transactions_csv(path)
        QMessageBox.information(self, "Імпорт", f"Імпортовано рядків: {n}")
        self.refresh()

    def refresh(self):
        self._reload_categories()
        q = self.q.text().strip() or None
        txs = repo.list_transactions(q=q)
        self.table.setRowCount(0)
        for t in txs[:500]:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(t.id)))
            self.table.setItem(r, 1, QTableWidgetItem(str(t.date)))
            self.table.setItem(r, 2, QTableWidgetItem(f"{t.amount:.2f}"))
            self.table.setItem(r, 3, QTableWidgetItem(t.description or ""))
            self.table.setItem(r, 4, QTableWidgetItem(t.category.name if t.category else str(t.category_id)))

# ----------------- Бюджети (CRUD + прогрес) -----------------
class Budgets(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(styles.LIGHT)
        root = QVBoxLayout(self)

        form_box = QGroupBox("Бюджет на місяць")
        form = QFormLayout(form_box)
        self.b_id_hidden = QLineEdit(); self.b_id_hidden.setVisible(False)
        self.month = QLineEdit(); self.month.setPlaceholderText("YYYY-MM")
        self.limit = QDoubleSpinBox(); self.limit.setMaximum(1e12); self.limit.setDecimals(2)
        self.category = QComboBox()
        btn_save = QPushButton("Додати/оновити за ключем (місяць+категорія)"); btn_save.clicked.connect(self.save_budget)
        btn_upd_sel = QPushButton("Оновити вибраний"); btn_upd_sel.clicked.connect(self.update_selected)
        btn_del_sel = QPushButton("Видалити вибраний"); btn_del_sel.clicked.connect(self.delete_selected)
        row_btns = QHBoxLayout(); row_btns.addWidget(btn_save); row_btns.addWidget(btn_upd_sel); row_btns.addWidget(btn_del_sel); row_btns.addStretch(1)

        form.addRow(self.b_id_hidden)
        form.addRow("Місяць", self.month)
        form.addRow("Ліміт", self.limit)
        form.addRow("Категорія", self.category)
        form.addRow(row_btns)
        root.addWidget(form_box)

        self.tbl = QTableWidget(0, 6)
        self.tbl.setHorizontalHeaderLabels(["ID", "Місяць", "Категорія", "Ліміт", "Використано", "Прогрес"])
        self.tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tbl.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.tbl.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.tbl.cellClicked.connect(self._on_row_click)
        root.addWidget(self.tbl)

        self._reload_categories()
        self.refresh()

    def _reload_categories(self):
        self.category.clear()
        for c in repo.list_categories():
            if c.type == "expense":
                self.category.addItem(f"{c.name} ({c.type})", c.id)

    def _selected_budget_id(self) -> int | None:
        row = self.tbl.currentRow()
        if row < 0: return None
        return int(self.tbl.item(row, 0).text())

    def _on_row_click(self, row: int, col: int):
        self.b_id_hidden.setText(self.tbl.item(row, 0).text())
        self.month.setText(self.tbl.item(row, 1).text())
        self.limit.setValue(float(self.tbl.item(row, 3).text()))

    def save_budget(self):
        cat_id = self.category.currentData()
        if not cat_id:
            QMessageBox.warning(self, "Помилка", "Створіть і виберіть категорію."); return
        month = self.month.text().strip()
        if not month:
            QMessageBox.warning(self, "Помилка", "Вкажіть місяць у форматі YYYY-MM."); return
        repo.upsert_budget(repo.BudgetIn(category_id=cat_id, month=month, limit_amount=float(self.limit.value())))
        QMessageBox.information(self, "Готово", "Бюджет збережено/оновлено.")
        self.refresh()

    def update_selected(self):
        b_id = self._selected_budget_id()
        if not b_id:
            QMessageBox.information(self, "Інфо", "Виберіть рядок у таблиці."); return
        cat_id = self.category.currentData()
        if not cat_id:
            QMessageBox.warning(self, "Помилка", "Оберіть категорію."); return
        month = self.month.text().strip()
        if not month:
            QMessageBox.warning(self, "Помилка", "Вкажіть місяць."); return
        repo.update_budget(b_id, category_id=cat_id, month=month, limit_amount=float(self.limit.value()))
        self.refresh()

    def delete_selected(self):
        b_id = self._selected_budget_id()
        if not b_id:
            QMessageBox.information(self, "Інфо", "Виберіть рядок у таблиці."); return
        repo.delete_budget(b_id)
        self.refresh()

    def refresh(self):
        self._reload_categories()
        budgets = repo.list_budgets()
        self.tbl.setRowCount(0)
        for b in budgets:
            used = repo.expense_used_for_category_month(b.category_id, b.month)
            r = self.tbl.rowCount(); self.tbl.insertRow(r)
            self.tbl.setItem(r, 0, QTableWidgetItem(str(b.id)))
            self.tbl.setItem(r, 1, QTableWidgetItem(b.month))
            self.tbl.setItem(r, 2, QTableWidgetItem(b.category.name if b.category else str(b.category_id)))
            self.tbl.setItem(r, 3, QTableWidgetItem(f"{b.limit_amount:.2f}"))
            self.tbl.setItem(r, 4, QTableWidgetItem(f"{used:.2f}"))
            w = QProgressBar()
            pct = 0 if b.limit_amount <= 0 else min(100, int(used / b.limit_amount * 100))
            w.setValue(pct); w.setFormat(f"{pct}%")
            self.tbl.setCellWidget(r, 5, w)
