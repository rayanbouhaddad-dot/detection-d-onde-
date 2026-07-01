import sys
import os
import glob
import csv
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QStatusBar, QProgressBar,
    QShortcut, QFrame, QSplitter
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QKeySequence, QColor, QPalette
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure


class WaveCanvas(FigureCanvas):
    def __init__(self, parent=None):
        self.fig = Figure(facecolor='#0f1117')
        self.ax  = self.fig.add_subplot(111)
        self._style_ax()
        super().__init__(self.fig)
        self.setParent(parent)
        self.p_line = None
        self.s_line = None
        self.p_time = None
        self.s_time = None
        self.t   = None
        self.amp = None
        self.mpl_connect('button_press_event', self.on_click)

    def _style_ax(self):
        self.ax.set_facecolor('#0f1117')
        self.ax.tick_params(colors='#aaaaaa')
        for spine in self.ax.spines.values():
            spine.set_edgecolor('#333333')
        self.ax.xaxis.label.set_color('#aaaaaa')
        self.ax.yaxis.label.set_color('#aaaaaa')
        self.fig.tight_layout(pad=2)

    def load(self, filepath, p_time=None, s_time=None):
        data = np.loadtxt(filepath, delimiter=',')
        self.t   = data[:, 0] * 1e6
        self.amp = data[:, 1]
        self.p_time = p_time
        self.s_time = s_time
        self._redraw()

    def _redraw(self):
        self.ax.cla()
        self._style_ax()
        if self.t is None:
            self.draw()
            return
        self.ax.plot(self.t, self.amp, color='#4a9eff', lw=0.8, alpha=0.9)
        self.ax.set_xlabel('Temps (µs)', color='#aaaaaa', fontsize=10)
        self.ax.set_ylabel('Amplitude (ADC)', color='#aaaaaa', fontsize=10)
        self.ax.grid(True, alpha=0.15, color='#444444')
        self.p_line = None
        self.s_line = None
        if self.p_time is not None:
            self.p_line = self.ax.axvline(self.p_time, color='#ff4d4d', lw=1.8, ls='--',
                                           label=f'P = {self.p_time:.3f} µs', zorder=5)
        if self.s_time is not None:
            self.s_line = self.ax.axvline(self.s_time, color='#4daaff', lw=1.8, ls='--',
                                           label=f'S = {self.s_time:.3f} µs', zorder=5)
        if self.p_time or self.s_time:
            legend = self.ax.legend(loc='upper right', fontsize=9,
                                     facecolor='#1e2130', edgecolor='#333333',
                                     labelcolor='white')
        self.fig.tight_layout(pad=2)
        self.draw()

    def on_click(self, event):
        if event.inaxes != self.ax or event.xdata is None:
            return
        if event.button == 1:
            self.p_time = event.xdata
        elif event.button == 3:
            self.s_time = event.xdata
        self._redraw()
        self.picks_changed.emit()

    def reset_picks(self):
        self.p_time = None
        self.s_time = None
        self._redraw()

    # Signal custom
    from PyQt5.QtCore import pyqtSignal
    picks_changed = __import__('PyQt5').QtCore.pyqtSignal()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('WavePicker — P & S Wave Picker')
        self.setMinimumSize(1100, 650)
        self.files  = []
        self.idx    = 0
        self.picks  = {}
        self._build_ui()
        self._apply_theme()

    def _apply_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #0f1117; color: #e0e0e0; }
            QPushButton {
                background-color: #1e2130; color: #e0e0e0;
                border: 1px solid #333; border-radius: 6px;
                padding: 8px 18px; font-size: 13px;
            }
            QPushButton:hover  { background-color: #2a2f45; border-color: #4a9eff; }
            QPushButton:pressed { background-color: #4a9eff; color: white; }
            QPushButton#btn_p  { border-left: 3px solid #ff4d4d; }
            QPushButton#btn_s  { border-left: 3px solid #4daaff; }
            QPushButton#btn_next { background-color: #1a3a5c; border-color: #4a9eff; }
            QPushButton#btn_next:hover { background-color: #4a9eff; color: white; }
            QLabel { color: #e0e0e0; }
            QLabel#lbl_file { font-size: 14px; font-weight: bold; color: #ffffff; }
            QLabel#lbl_info { font-size: 11px; color: #888888; }
            QLabel#lbl_p { color: #ff4d4d; font-weight: bold; font-size: 13px; }
            QLabel#lbl_s { color: #4daaff; font-weight: bold; font-size: 13px; }
            QProgressBar {
                background-color: #1e2130; border: 1px solid #333;
                border-radius: 4px; height: 6px;
            }
            QProgressBar::chunk { background-color: #4a9eff; border-radius: 4px; }
            QStatusBar { color: #888888; font-size: 11px; }
            QFrame#separator { background-color: #333333; }
        """)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # --- Top bar ---
        top = QWidget()
        top.setFixedHeight(56)
        top.setStyleSheet('background-color: #1e2130; border-bottom: 1px solid #333;')
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(16, 8, 16, 8)

        title = QLabel('WavePicker')
        title.setFont(QFont('Arial', 14, QFont.Bold))
        title.setStyleSheet('color: #4a9eff;')
        top_layout.addWidget(title)

        top_layout.addStretch()

        self.btn_open = QPushButton('📂  Ouvrir dossier')
        self.btn_open.clicked.connect(self.open_folder)
        top_layout.addWidget(self.btn_open)

        self.btn_save = QPushButton('💾  Sauvegarder CSV')
        self.btn_save.clicked.connect(self.save_csv)
        self.btn_save.setEnabled(False)
        top_layout.addWidget(self.btn_save)

        main_layout.addWidget(top)

        # --- Progress bar ---
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.setStyleSheet('QProgressBar { border: none; border-radius: 0; } '
                                     'QProgressBar::chunk { background: #4a9eff; }')
        main_layout.addWidget(self.progress)

        # --- Content area ---
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Left panel (controls)
        left = QWidget()
        left.setFixedWidth(220)
        left.setStyleSheet('background-color: #12151f; border-right: 1px solid #222;')
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 20, 16, 20)
        left_layout.setSpacing(12)

        self.lbl_file = QLabel('—')
        self.lbl_file.setObjectName('lbl_file')
        self.lbl_file.setWordWrap(True)
        left_layout.addWidget(self.lbl_file)

        self.lbl_count = QLabel('')
        self.lbl_count.setObjectName('lbl_info')
        left_layout.addWidget(self.lbl_count)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.HLine)
        sep1.setObjectName('separator')
        left_layout.addWidget(sep1)

        lbl_instruct = QLabel('Clic gauche → P\nClic droit → S')
        lbl_instruct.setObjectName('lbl_info')
        lbl_instruct.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(lbl_instruct)

        self.lbl_p = QLabel('P : —')
        self.lbl_p.setObjectName('lbl_p')
        self.lbl_p.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.lbl_p)

        self.lbl_s = QLabel('S : —')
        self.lbl_s.setObjectName('lbl_s')
        self.lbl_s.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.lbl_s)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setObjectName('separator')
        left_layout.addWidget(sep2)

        self.btn_reset = QPushButton('🗑  Reset picks')
        self.btn_reset.clicked.connect(self.reset_picks)
        self.btn_reset.setEnabled(False)
        left_layout.addWidget(self.btn_reset)

        left_layout.addStretch()

        self.btn_prev = QPushButton('← Précédent')
        self.btn_prev.clicked.connect(self.go_prev)
        self.btn_prev.setEnabled(False)
        left_layout.addWidget(self.btn_prev)

        self.btn_next = QPushButton('Suivant →')
        self.btn_next.setObjectName('btn_next')
        self.btn_next.clicked.connect(self.go_next)
        self.btn_next.setEnabled(False)
        left_layout.addWidget(self.btn_next)

        lbl_keys = QLabel('Entrée = suivant\nBackspace = précédent\nR = reset zoom')
        lbl_keys.setObjectName('lbl_info')
        lbl_keys.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(lbl_keys)

        content_layout.addWidget(left)

        # Right panel (canvas)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 8, 8, 4)
        right_layout.setSpacing(4)

        self.canvas = WaveCanvas(self)
        self.canvas.picks_changed.connect(self.update_pick_labels)
        right_layout.addWidget(self.canvas)

        toolbar = NavigationToolbar(self.canvas, self)
        toolbar.setStyleSheet('background: #12151f; color: #aaa;')
        right_layout.addWidget(toolbar)

        content_layout.addWidget(right)
        main_layout.addWidget(content)

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage('Ouvrez un dossier pour commencer.')

        # Keyboard shortcuts
        QShortcut(QKeySequence(Qt.Key_Return), self, self.go_next)
        QShortcut(QKeySequence(Qt.Key_Enter),  self, self.go_next)
        QShortcut(QKeySequence('n'),           self, self.go_next)
        QShortcut(QKeySequence(Qt.Key_Backspace), self, self.go_prev)

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, 'Ouvrir dossier')
        if not folder:
            return
        self.files = sorted(glob.glob(os.path.join(folder, '**', '*CH1.txt'), recursive=True))
        if not self.files:
            self.status.showMessage(f'Aucun fichier CH1.txt trouvé dans {folder}')
            return
        self.idx = 0
        self.picks = {}
        self.progress.setMaximum(len(self.files))
        self.btn_save.setEnabled(True)
        self.btn_next.setEnabled(True)
        self.btn_reset.setEnabled(True)
        self.status.showMessage(f'{len(self.files)} fichiers trouvés.')
        self._load_current()

    def _load_current(self):
        if self.idx < 0 or self.idx >= len(self.files):
            return
        f = self.files[self.idx]
        fname = os.path.basename(f)
        prev = self.picks.get(fname, {})
        self.canvas.load(f, p_time=prev.get('P'), s_time=prev.get('S'))
        self.lbl_file.setText(fname.replace('CH1.txt', ''))
        self.lbl_count.setText(f'{self.idx+1} / {len(self.files)}')
        self.progress.setValue(self.idx + 1)
        self.btn_prev.setEnabled(self.idx > 0)
        self.btn_next.setText('Suivant →' if self.idx < len(self.files)-1 else '✅ Terminer')
        self.update_pick_labels()
        self.status.showMessage(f'Clic gauche = P  |  Clic droit = S  |  Entrée = suivant')

    def update_pick_labels(self):
        p = self.canvas.p_time
        s = self.canvas.s_time
        self.lbl_p.setText(f'P : {p:.3f} µs' if p else 'P : —')
        self.lbl_s.setText(f'S : {s:.3f} µs' if s else 'S : —')

    def _save_current_picks(self):
        fname = os.path.basename(self.files[self.idx])
        self.picks[fname] = {
            'P': round(self.canvas.p_time, 3) if self.canvas.p_time else None,
            'S': round(self.canvas.s_time, 3) if self.canvas.s_time else None,
        }

    def go_next(self):
        if not self.files:
            return
        self._save_current_picks()
        if self.idx < len(self.files) - 1:
            self.idx += 1
            self._load_current()
        else:
            self.save_csv()

    def go_prev(self):
        if not self.files or self.idx == 0:
            return
        self._save_current_picks()
        self.idx -= 1
        self._load_current()

    def reset_picks(self):
        self.canvas.reset_picks()
        self.update_pick_labels()

    def save_csv(self):
        self._save_current_picks()
        path, _ = QFileDialog.getSaveFileName(self, 'Sauvegarder', 'picks_results.csv',
                                               'CSV files (*.csv)')
        if not path:
            return
        with open(path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Fichier', 'Onset P (µs)', 'Onset S (µs)'])
            for fname, picks in self.picks.items():
                writer.writerow([fname.replace('CH1.txt', ''),
                                  picks.get('P', ''), picks.get('S', '')])
        self.status.showMessage(f'Sauvegardé : {path}')


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
