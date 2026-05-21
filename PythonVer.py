import os
import sys
from datetime import datetime
from PySide6.QtWidgets import (QApplication, QMainWindow, QSplitter, QTreeWidget, QTreeWidgetItem,
                               QLabel, QVBoxLayout, QWidget, QPushButton, QHBoxLayout, QLineEdit,
                               QFileDialog, QMessageBox, QTextEdit, QSlider, QStatusBar)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QMediaMetaData
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtCore import QUrl, Qt, QTimer
from PySide6.QtGui import QPixmap, QFont

class MediaDisk(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Preview Player - Media Disk")
        self.resize(1520, 880)
        
        self.current_path = os.getcwd()
        
        # Media Player Setup
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        
        self.video_widget = None
        self.seek_slider = None
        self.timer = QTimer()
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.update_seek_slider)

        self.setup_ui()
        self.load_root()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Top Bar
        top = QHBoxLayout()
        title = QLabel("Preview Player")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        top.addWidget(title)

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search files...")
        self.search_bar.textChanged.connect(self.filter_tree)
        self.search_bar.setMinimumWidth(350)
        top.addWidget(self.search_bar)

        self.path_label = QLabel(self.current_path)
        self.path_label.setStyleSheet("color: #00ccff; font-size: 13px;")
        top.addWidget(self.path_label)

        btn_back = QPushButton("← Back")
        btn_back.clicked.connect(self.go_back)
        top.addWidget(btn_back)

        btn_change = QPushButton("Change Root")
        btn_change.clicked.connect(self.change_root_folder)
        top.addWidget(btn_change)

        main_layout.addLayout(top)

        # Splitter
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)

        # Tree
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Files & Folders")
        self.tree.setFont(QFont("Segoe UI", 10))
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.itemDoubleClicked.connect(self.on_double_click)
        self.tree.itemExpanded.connect(self.on_folder_expanded)
        splitter.addWidget(self.tree)

        # Preview Area
        self.preview_area = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_area)
        splitter.addWidget(self.preview_area)

        default = QLabel("Select a file to preview")
        default.setAlignment(Qt.AlignCenter)
        default.setFont(QFont("Segoe UI", 14))
        default.setStyleSheet("color: #888;")
        self.preview_layout.addWidget(default)

        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)

    # ==================== TREE & NAVIGATION ====================
    def load_root(self):
        self.tree.clear()
        root_item = QTreeWidgetItem(self.tree, ["This PC"])
        root_item.setData(0, Qt.UserRole, self.current_path)
        self.populate_folder(root_item, self.current_path)
        root_item.setExpanded(True)

    def populate_folder(self, parent_item, folder_path):
        try:
            while parent_item.childCount() > 0:
                parent_item.removeChild(parent_item.child(0))

            for name in sorted(os.listdir(folder_path), key=str.lower):
                full_path = os.path.join(folder_path, name)
                item = QTreeWidgetItem(parent_item, [name])
                item.setData(0, Qt.UserRole, full_path)

                if os.path.isdir(full_path):
                    item.setText(0, "📁 " + name)
                    QTreeWidgetItem(item, ["..."])
                else:
                    self.set_file_icon(item, name)
        except:
            pass

    def set_file_icon(self, item, name):
        ext = name.lower().split('.')[-1] if '.' in name else ''
        icons = {
            ('mp4','mkv','mov','avi','webm'): "🎬 ",
            ('mp3','wav','flac','ogg'): "🎵 ",
            ('png','jpg','jpeg','gif','webp','bmp'): "🖼 "
        }
        for exts, icon in icons.items():
            if ext in exts:
                item.setText(0, icon + name)
                return
        item.setText(0, "📄 " + name)

    def on_folder_expanded(self, item):
        if item.childCount() == 1 and item.child(0).text(0) == "...":
            path = item.data(0, Qt.UserRole)
            self.populate_folder(item, path)

    def filter_tree(self):
        self.statusBar.showMessage(f"Search: {self.search_bar.text()}")

    def on_double_click(self, item, column):
        path = item.data(0, Qt.UserRole)
        if os.path.isdir(path):
            self.current_path = path
            self.path_label.setText(self.current_path)
            self.load_root()

    def go_back(self):
        parent = os.path.dirname(self.current_path)
        if parent and parent != self.current_path:
            self.current_path = parent
            self.path_label.setText(self.current_path)
            self.load_root()

    def change_root_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Root Folder", self.current_path)
        if folder:
            self.current_path = folder
            self.path_label.setText(self.current_path)
            self.load_root()

    # ==================== PREVIEW ====================
    def on_item_clicked(self, item, column):
        path = item.data(0, Qt.UserRole)
        if not path or os.path.isdir(path):
            return

        self.clear_preview()
        filename = os.path.basename(path)
        ext = filename.lower().split('.')[-1] if '.' in filename else ''

        if ext in ['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp']:
            self.show_image(path, filename)
        elif ext in ['mp4', 'avi', 'mkv', 'mov', 'webm']:
            self.play_video(path, filename)
        elif ext in ['mp3', 'wav', 'flac', 'ogg']:
            self.play_audio(path, filename)
        elif ext in ['txt', 'py', 'md', 'json', 'html', 'css', 'js', 'log', 'csv']:
            self.show_text_editor(path, filename)
        else:
            self.show_file_info(path, filename)

    def clear_preview(self):
        self.media_player.stop()
        self.timer.stop()
        for i in reversed(range(self.preview_layout.count())):
            widget = self.preview_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()

    def play_video(self, path, filename):
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(520)
        self.preview_layout.addWidget(self.video_widget)

        self.media_player.setVideoOutput(self.video_widget)
        self.media_player.setSource(QUrl.fromLocalFile(path))
        self.media_player.play()

        self.add_media_controls(path, filename)

    def play_audio(self, path, filename):
        self.media_player.setSource(QUrl.fromLocalFile(path))
        self.media_player.play()
        self.add_media_controls(path, filename, is_audio=True)

    def add_media_controls(self, path, filename, is_audio=False):
        # Seek Slider
        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self.set_position)
        self.preview_layout.addWidget(self.seek_slider)

        # Volume
        vol_layout = QHBoxLayout()
        vol_layout.addWidget(QLabel("🔊 Volume"))
        volume_slider = QSlider(Qt.Horizontal)
        volume_slider.setMaximum(100)
        volume_slider.setValue(80)
        volume_slider.valueChanged.connect(lambda v: self.audio_output.setVolume(v / 100.0))
        vol_layout.addWidget(volume_slider)
        vol_widget = QWidget()
        vol_widget.setLayout(vol_layout)
        self.preview_layout.addWidget(vol_widget)

        # Buttons
        btn_layout = QHBoxLayout()
        for text, func in [("▶ Play", self.media_player.play),
                           ("⏸ Pause", self.media_player.pause),
                           ("⏹ Stop", self.media_player.stop)]:
            btn = QPushButton(text)
            btn.clicked.connect(func)
            btn_layout.addWidget(btn)

        btn_widget = QWidget()
        btn_widget.setLayout(btn_layout)
        self.preview_layout.addWidget(btn_widget)

        self.show_file_info(path, filename, add_to_layout=True)
        self.timer.start()

        # Connect duration changed for seek slider
        self.media_player.durationChanged.connect(self.duration_changed)

    def duration_changed(self, duration):
        if self.seek_slider:
            self.seek_slider.setRange(0, duration)

    def update_seek_slider(self):
        if self.seek_slider and self.media_player.duration() > 0:
            self.seek_slider.setValue(self.media_player.position())

    def set_position(self, position):
        self.media_player.setPosition(position)

    def show_image(self, path, filename):
        pixmap = QPixmap(path)
        pixmap = pixmap.scaled(1100, 680, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        label = QLabel()
        label.setPixmap(pixmap)
        label.setAlignment(Qt.AlignCenter)
        self.preview_layout.addWidget(label)
        self.show_file_info(path, filename, add_to_layout=True)

    def show_text_editor(self, path, filename):
        editor = QTextEdit()
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                editor.setPlainText(f.read())
        except:
            editor.setPlainText("Cannot read file.")
        self.preview_layout.addWidget(editor)
        self.show_file_info(path, filename, add_to_layout=True)

    def show_file_info(self, path, filename, add_to_layout=False):
        try:
            size = os.path.getsize(path) / (1024 * 1024)
            modified = datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M')
            info = f"Name: {filename}\nSize: {size:.2f} MB\nModified: {modified}"
            lbl = QLabel(info)
            lbl.setStyleSheet("color: #aaaaaa; font-size: 11px; padding: 8px;")
            if add_to_layout:
                self.preview_layout.addWidget(lbl)
        except:
            pass

    def closeEvent(self, event):
        self.media_player.stop()
        self.timer.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MediaDisk()
    window.show()
    sys.exit(app.exec())
