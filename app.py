import sys
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QComboBox, QPushButton, QLabel,
                             QMessageBox, QTabWidget,  QFileDialog)
from PyQt6.QtCore import Qt
import mplcursors
class MplCanvas(FigureCanvas):

    def __init__(self, parent=None, width=8, height=5, dpi=100):
        plt.style.use('seaborn-v0_8-whitegrid')
        self.fig, self.ax = plt.subplots(figsize=(width, height), dpi=dpi)
        self.fig.patch.set_facecolor('#ffffff')
        super().__init__(self.fig)


class GraduateApp(QMainWindow):
    def __init__(self, data_path):
        super().__init__()
        self.setWindowTitle("Мониторинг эффективности образования в РФ")
        self.setGeometry(100, 100, 1400, 850)
        self.rus_cursor = None
        self.reg_cursor = None
        self.setStyleSheet("""
            QMainWindow {
                background-color: #FFFFFF;
            }
            QTabWidget::panel {
                border: none;
                background-color: #FFFFFF;
            }
            QTabBar::tab {
                background-color: #E0E0E0;
                color: #333333;
                padding: 10px 20px;
                font-weight: bold;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1E293B;
                color: #FFFFFF;
            }
            QComboBox {
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 6px 10px;
                background-color: #FFFFFF;
                color: #334155;
                font-size: 13px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QLabel {
                color: #334155;
                font-size: 13px;
            }
        """)
        try:
            self.df = pd.read_csv(data_path, sep=';', encoding='utf-8')
            self.df = self.df.dropna(subset=['object_name', 'education_level', 'specialty_section', 'university', 'year'])
            if self.df['percent_employed'].max() <= 1.0:
                self.df['percent_employed'] = self.df['percent_employed'] * 100
            if 'percent_combine_work_and_study' in self.df.columns and self.df[
                'percent_combine_work_and_study'].max() <= 1.0:
                self.df['percent_combine_work_and_study'] = self.df['percent_combine_work_and_study'] * 100

            self.df['count_graduate'] = pd.to_numeric(self.df['count_graduate'], errors='coerce').fillna(0)
            self.df['average_age'] = pd.to_numeric(self.df['average_age'], errors='coerce')
        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки", f"Не удалось прочитать файл:\n{str(e)}")
            sys.exit()

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.all_specialties = sorted(self.df['specialty_section'].unique().tolist())
        self.all_regions = sorted(self.df['object_name'].unique().tolist())
        self.all_edu_levels = sorted(self.df['education_level'].unique().tolist())
        self.all_years = sorted([str(int(y)) for y in self.df['year'].unique() if pd.notna(y)], reverse=True)
        self.metrics_list = [
            "По средней фактической зарплате",
            "По медианной фактической зарплате",
            "По средней нормированной зарплате (с учетом цен)",
            "По медианной нормированной зарплате (с учетом цен)",
            "По уровню трудоустройства (%)"
        ]
        self.charts_list = ["ТОП-20 ВУЗов/ССУЗов", "ТОП-20 специальностей"]

        self.init_russia_tab()
        self.init_regions_tab()

    def create_sidebar_widget(self, title_text, year_combo, spec_combo, edu_combo, metric_combo, chart_combo, btn_plot, btn_save,
                              region_combo=None):
        widget = QWidget()
        widget.setFixedWidth(320)
        widget.setStyleSheet("""
            QWidget {
                background-color: #0F172A;
                border-top-right-radius: 0px;
                border-bottom-right-radius: 0px;
            }
            QLabel {
                color: #94A3B8;
                font-size: 12px;
                font-weight: bold;
            }
            QComboBox {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 6px;
            }
        """)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel(title_text)
        title.setStyleSheet("color: #FFFFFF; font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)

        if region_combo:
            layout.addWidget(QLabel("ВЫБЕРИТЕ РЕГИОН:"))
            layout.addWidget(region_combo)

        layout.addWidget(QLabel("ГОД ВЫПУСКА:"))
        layout.addWidget(year_combo)

        layout.addWidget(QLabel("НАПРАВЛЕНИЕ ПОДГОТОВКИ:"))
        layout.addWidget(spec_combo)

        layout.addWidget(QLabel("УРОВЕНЬ ОБРАЗОВАНИЯ:"))
        layout.addWidget(edu_combo)

        layout.addWidget(QLabel("КРИТЕРИЙ ОЦЕНКИ:"))
        layout.addWidget(metric_combo)

        layout.addWidget(QLabel("ТИП АНАЛИЗА (ГРАФИК):"))
        layout.addWidget(chart_combo)

        layout.addSpacing(15)
        layout.addWidget(btn_plot)

        layout.addSpacing(5)
        layout.addWidget(btn_save)

        layout.addStretch()
        return widget

    def create_stats_widget(self):
        lbl = QLabel()
        lbl.setStyleSheet("""
            background-color: #F8FAFC; 
            border: 1px solid #E2E8F0; 
            border-radius: 8px; 
            padding: 16px; 
            font-size: 13px; 
            color: #334155;
        """)
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return lbl

    def init_russia_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        self.rus_year_combo = QComboBox()
        self.rus_year_combo.addItems(["Все года"] + self.all_years)

        self.rus_spec_combo = QComboBox()
        self.rus_spec_combo.addItems(["Все направления"] + self.all_specialties)

        self.rus_edu_combo = QComboBox()
        self.rus_edu_combo.addItems(["Все уровни"] + self.all_edu_levels)

        self.rus_metric_combo = QComboBox()
        self.rus_metric_combo.addItems(self.metrics_list)

        self.rus_chart_combo = QComboBox()
        self.rus_chart_combo.addItems(self.charts_list)

        btn_plot = QPushButton("Построить график")
        btn_plot.setStyleSheet("""
            QPushButton {
                background-color: #10B981; color: white; font-weight: bold; 
                padding: 12px; border-radius: 6px; border: none; font-size: 13px;
            }
            QPushButton:hover { background-color: #059669; }
        """)
        btn_plot.clicked.connect(lambda: self.update_plot(is_russia=True))
        btn_save = QPushButton("Сохранить график")
        btn_save.setStyleSheet("""
                   QPushButton {
                       background-color: #475569; color: white; font-weight: bold; 
                       padding: 10px; border-radius: 6px; border: none; font-size: 12px;
                   }
                   QPushButton:hover { background-color: #334155; }
               """)
        btn_save.clicked.connect(lambda: self.save_plot_image(self.rus_canvas))

        sidebar = self.create_sidebar_widget(
            "Вся Россия", self.rus_year_combo, self.rus_spec_combo,
            self.rus_edu_combo, self.rus_metric_combo, self.rus_chart_combo, btn_plot, btn_save
        )

        sidebar = self.create_sidebar_widget("Вся Россия", self.rus_year_combo, self.rus_spec_combo, self.rus_edu_combo,
                                             self.rus_metric_combo, self.rus_chart_combo, btn_plot, btn_save)

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 20, 20, 20)
        self.rus_stats_lbl = self.create_stats_widget()
        content_layout.addWidget(self.rus_stats_lbl)

        self.rus_canvas = MplCanvas(self, width=9, height=5, dpi=100)
        content_layout.addWidget(self.rus_canvas)

        layout.addWidget(sidebar)
        layout.addLayout(content_layout, stretch=3)
        self.tabs.addTab(widget, "Аналитика по РФ")

        self.update_plot(is_russia=True)

    def init_regions_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        self.reg_region_combo = QComboBox()
        self.reg_region_combo.addItems(self.all_regions)
        self.reg_year_combo = QComboBox()
        self.reg_year_combo.addItems(["Все года"] + self.all_years)

        self.reg_spec_combo = QComboBox()
        self.reg_edu_combo = QComboBox()

        self.reg_metric_combo = QComboBox()
        self.reg_metric_combo.addItems(self.metrics_list)

        self.reg_chart_combo = QComboBox()
        self.reg_chart_combo.addItems(self.charts_list)

        btn_plot = QPushButton("Построить график")
        btn_plot.setStyleSheet("""
            QPushButton {
                background-color: #3B82F6; color: white; font-weight: bold; 
                padding: 12px; border-radius: 6px; border: none; font-size: 13px;
            }
            QPushButton:hover { background-color: #2563EB; }
        """)
        btn_plot.clicked.connect(lambda: self.update_plot(is_russia=False))
        btn_save = QPushButton("Сохранить график")
        btn_save.setStyleSheet(
            """QPushButton {background-color: #475569; color: white; font-weight: bold;padding: 10px; border-radius: 6px; border: none; font-size: 12px;}QPushButton:hover { background-color: #334155; }""")
        btn_save.clicked.connect(lambda: self.save_plot_image(self.reg_canvas))
        sidebar = self.create_sidebar_widget("Регионы РФ", self.reg_year_combo, self.reg_spec_combo, self.reg_edu_combo,
                                             self.reg_metric_combo, self.reg_chart_combo, btn_plot, btn_save,
                                             self.reg_region_combo)
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 20, 20, 20)
        self.reg_stats_lbl = self.create_stats_widget()
        content_layout.addWidget(self.reg_stats_lbl)

        self.reg_canvas = MplCanvas(self, width=9, height=5, dpi=100)
        content_layout.addWidget(self.reg_canvas)

        layout.addWidget(sidebar)
        layout.addLayout(content_layout, stretch=3)
        self.tabs.addTab(widget, "Региональный анализ")

        self.reg_region_combo.currentTextChanged.connect(self.update_regional_filters)
        self.update_regional_filters(self.reg_region_combo.currentText())

    def update_regional_filters(self, selected_region):
        if not selected_region:
            return
        region_df = self.df[self.df['object_name'] == selected_region]
        available_edu = sorted(region_df['education_level'].unique().tolist())
        available_specs = sorted(region_df['specialty_section'].unique().tolist())

        self.reg_edu_combo.blockSignals(True)
        self.reg_spec_combo.blockSignals(True)

        prev_edu = self.reg_edu_combo.currentText()
        prev_spec = self.reg_spec_combo.currentText()

        self.reg_edu_combo.clear()
        self.reg_edu_combo.addItems(["Все уровни"] + available_edu)
        if prev_edu in ["Все уровни"] + available_edu:
            self.reg_edu_combo.setCurrentText(prev_edu)

        self.reg_spec_combo.clear()
        self.reg_spec_combo.addItems(["Все направления"] + available_specs)
        if prev_spec in ["Все направления"] + available_specs:
            self.reg_spec_combo.setCurrentText(prev_spec)

        self.reg_edu_combo.blockSignals(False)
        self.reg_spec_combo.blockSignals(False)

    def calculate_and_display_stats(self, filtered_df, label_widget, selected_year):
        if filtered_df.empty:
            label_widget.setText("<b style='color:#EF4444;'>Сводная статистика:</b> Нет данных для расчета.")
            return

        total_graduates = int(filtered_df['count_graduate'].sum())
        salary_col = 'average_salary_fact_avg'
        avg_salary = filtered_df[filtered_df['average_salary_fact_avg'] > 0]['average_salary_fact_avg'].mean()
        avg_emp = filtered_df['percent_employed'].mean()
        avg_age = filtered_df['average_age'].dropna().mean()

        combine_work = None
        if 'percent_combine_work_and_study' in filtered_df.columns:
            combine_work = filtered_df['percent_combine_work_and_study'].dropna().mean()

        stats_html = "<span style='font-size: 11px; font-weight: bold; color: #1E293B;'>📊 СВОДНЫЕ ПОКАЗАТЕЛИ: </span>"
        stats_html += f"👥 Выпускников: <b style='color:#3B82F6;'>{total_graduates:,} чел.</b> | "

        if pd.notna(avg_salary):
            stats_html += f"💰 Зарплата (ср. факт): <b style='color:#10B981;'>{avg_salary:,.0f} руб.</b> | "
        if pd.notna(avg_emp):
            stats_html += f"💼 Трудоустройство: <b style='color:#F59E0B;'>{avg_emp:.1f}%</b> | "
        if pd.notna(avg_age):
            stats_html += f"⏳ Возраст: <b>{avg_age:.1f} лет</b>"
        if combine_work is not None and pd.notna(combine_work):
            stats_html += f" (совмещали: <b>{combine_work:.1f}%</b>)"

        label_widget.setText(stats_html)
        label_widget.setStyleSheet("""
            background-color: #F8FAFC; 
            border: 1px solid #E2E8F0; 
            border-radius: 6px; 
            padding: 4px 12px; 
            font-size: 11px; 
            color: #334155;
        """)
        label_widget.setMaximumHeight(40)
    def save_plot_image(self, canvas_widget):
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить график как изображение",
            "top_rating_chart.png",
            "Изображение PNG (*.png);;Документ PDF (*.pdf)"
        )
        if file_path:
            try:
                canvas_widget.fig.savefig(file_path, dpi=300, bbox_inches='tight')
                QMessageBox.information(self, "Успех", f"График успешно сохранен:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка сохранения", f"Не удалось сохранить файл:\n{str(e)}")

    def update_plot(self, is_russia=True):
        if is_russia:
            canvas = self.rus_canvas
            stats_lbl = self.rus_stats_lbl
            selected_region = "Все регионы"
            selected_year = self.rus_year_combo.currentText()
            selected_spec = self.rus_spec_combo.currentText()
            selected_edu = self.rus_edu_combo.currentText()
            selected_metric = self.rus_metric_combo.currentText()
            selected_chart = self.rus_chart_combo.currentText()
            if self.rus_cursor is not None:
                try:
                    self.rus_cursor.remove()
                except Exception:
                    pass
                self.rus_cursor = None
        else:
            canvas = self.reg_canvas
            stats_lbl = self.reg_stats_lbl
            selected_region = self.reg_region_combo.currentText()
            selected_year = self.reg_year_combo.currentText()
            selected_spec = self.reg_spec_combo.currentText()
            selected_edu = self.reg_edu_combo.currentText()
            selected_metric = self.reg_metric_combo.currentText()
            selected_chart = self.reg_chart_combo.currentText()
            if self.reg_cursor is not None:
                try:
                    self.reg_cursor.remove()
                except Exception:
                    pass
                self.reg_cursor = None

        is_salary_metric = "зарплате" in selected_metric

        if is_salary_metric:
            if "медианной фактической" in selected_metric:
                target_col = 'average_salary_fact_med'
                label_x = "Медианная фактическая зарплата (руб.)"
            elif "средней нормированной" in selected_metric:
                target_col = 'average_salary_norm_avg'
                label_x = "Средняя нормированная зарплата (руб.)"
            elif "медианной нормированной" in selected_metric:
                target_col = 'average_salary_norm_med'
                label_x = "Медианная нормированная зарплата (руб.)"
            else:
                target_col = 'average_salary_fact_avg'
                label_x = "Средняя фактическая зарплата (руб.)"

            chart_color = '#3B82F6'
            self.df[target_col] = pd.to_numeric(self.df[target_col], errors='coerce').fillna(0)
            filtered_df = self.df[self.df[target_col] > 0].copy()
        else:
            target_col = 'percent_employed'
            label_x = "Уровень трудоустройства (%)"
            chart_color = '#F59E0B'
            filtered_df = self.df.dropna(subset=['percent_employed']).copy()

        if selected_year != "Все года":
            filtered_df = filtered_df[filtered_df['year'] == int(selected_year)]

        if not is_russia:
            filtered_df = filtered_df[filtered_df['object_name'] == selected_region]

        if selected_spec != "Все направления":
            filtered_df = filtered_df[filtered_df['specialty_section'] == selected_spec]

        if selected_edu != "Все уровни":
            filtered_df = filtered_df[filtered_df['education_level'] == selected_edu]

        self.calculate_and_display_stats(filtered_df, stats_lbl, selected_year)
        canvas.ax.clear()

        if filtered_df.empty:
            canvas.ax.text(0.5, 0.5, "Нет данных для графиков", ha='center', va='center', fontsize=12, color='red')
            canvas.draw()
            return

        def truncate_label(text, max_chars=45):
            if len(text) > max_chars:
                return text[:max_chars - 3] + "..."
            return text

        if "ВУЗов" in selected_chart or "учебных заведений" in selected_chart:
            top_vuz = filtered_df.groupby('university')[target_col].mean().reset_index()
            top_vuz = top_vuz.sort_values(by=target_col, ascending=False).head(20)

            full_names = top_vuz['university'].tolist()
            y_labels = [truncate_label(name) for name in full_names]

            bars = canvas.ax.barh(y_labels, top_vuz[target_col], color=chart_color, height=0.55, edgecolor='none')
            title_text = f"ТОП-20 учебных заведений ({selected_year})\nНаправление: {selected_spec} | Регион: {selected_region}"
            canvas.ax.set_title(title_text, fontsize=11, fontweight='bold', color='#1E293B', pad=10)
            canvas.ax.tick_params(axis='y', labelsize=8.5, colors='#475569')  # Шрифт стал крупнее и читаемее
        else:
            top_data = filtered_df.groupby('specialty_section')[target_col].mean().reset_index()
            if selected_spec != "Все направления":
                top_data = filtered_df.groupby('specialty')[target_col].mean().reset_index()
                y_col = 'specialty'
                title_text = f"Профили направления: {selected_spec} ({selected_year})\nРегион: {selected_region}"
            else:
                y_col = 'specialty_section'
                title_text = f"ТОП-20 направлений подготовки ({selected_year})\nРегион: {selected_region}"

            top_data = top_data.sort_values(by=target_col, ascending=False).head(20)
            full_names = top_data[y_col].tolist()
            y_labels = [truncate_label(name) for name in full_names]

            bars = canvas.ax.barh(y_labels, top_data[target_col], color='#EC4899', height=0.55)
            canvas.ax.set_title(title_text, fontsize=11, fontweight='bold', color='#1E293B', pad=12)
            canvas.ax.tick_params(axis='y', labelsize=8.5, colors='#475569')

        canvas.ax.invert_yaxis()
        canvas.ax.set_xlabel(label_x, fontsize=10, color='#475569', labelpad=8)
        canvas.ax.tick_params(axis='x', labelsize=9, colors='#475569')
        canvas.ax.grid(axis='x', linestyle=':', alpha=0.6, color='#CBD5E1')
        canvas.ax.grid(axis='y', visible=False)

        for spine in ['top', 'right', 'left']:
            canvas.ax.spines[spine].set_visible(False)
        canvas.ax.spines['bottom'].set_color('#CBD5E1')

        canvas.fig.subplots_adjust(left=0.35, right=0.96, top=0.90, bottom=0.10)
        cursor = mplcursors.cursor(bars, hover=mplcursors.HoverMode.Transient)

        @cursor.connect("add")
        def on_add(sel):
            clean_label = full_names[sel.index]

            val = sel.target[0]

            if "salary" in target_col:
                tooltip_text = f"{clean_label}\nЗП: {val:,.0f} руб."
            else:
                tooltip_text = f"{clean_label}\nТрудоустройство: {val:.1f}%"

            sel.annotation.set_text(tooltip_text)
            sel.annotation.get_bbox_patch().set(fc="#1E293B", alpha=0.95, boxstyle="round,pad=0.5", ec="none")
            sel.annotation.set_color("#FFFFFF")
            sel.annotation.set_fontsize(9)

        @cursor.connect("remove")
        def on_remove(sel):
            sel.annotation.set_visible(False)
            canvas.draw_idle()

        if is_russia:
            self.rus_cursor = cursor
        else:
            self.reg_cursor = cursor

        canvas.draw()



if __name__ == "__main__":
    DATA_PATH = "data_graduates_university_specialty_124_v20250709.csv"
    app = QApplication(sys.argv)
    window = GraduateApp(DATA_PATH)
    window.show()
    sys.exit(app.exec())
