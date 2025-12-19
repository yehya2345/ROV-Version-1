# main_window.py
import sys
import os
import cv2
import numpy as np
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QListWidgetItem, QVBoxLayout,QMessageBox
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QDesktopServices
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtCore import Qt
from threads.camera_worker import CameraWorker
from threads.graph_worker import GraphWorker
from threads.table_orker import TableWorker
from threads.obj_det import objdetect       


class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.fig.add_subplot(111)
        
        super().__init__(self.fig)     


class MainWindow(QMainWindow):
    def __init__(self):
        
        super().__init__()
        uic.loadUi("cv/opos.ui", self)
        
        self.camera_worker = None
        self.camera_role_to_index ={
            "Front Camera":0,
            "Back Camera":1,
            "Side Camera":2
        }
        self.camera_combo.currentTextChanged.connect(self.change_camera)
        self.change_camera(self.camera_combo.currentText())

        self.x_data = []
        self.y_data = []

        # CAMERA
        self.camera_worker = CameraWorker()
        self.camera_worker.image_data.connect(self.update_camera_frame)
        self.camera_worker.file_saved.connect(self.add_file_to_list)
        self.camera_worker.start()

        self.freeze.clicked.connect(self.freeze_camera)
        self.screenshot.clicked.connect(self.capture_frame)
        self.record.clicked.connect(self.toggle_recording)

        # GRAPH
        self.canvas = MplCanvas(self, width=5, height=4, dpi=100)
        self.graph_layout = QVBoxLayout(self.tab_3)
        self.graph_layout.addWidget(self.canvas)

        self.graph_worker = GraphWorker()
        self.graph_worker.data_ready.connect(self.update_graph)
        self.graph_worker.start()

        # TABLE
        # self.tableWidget.setColumnCount(3)
        # self.tableWidget.setRowCount(3)
        # self.tableWidget.setHorizontalHeaderLabels(["Depth (m)", "Temperature (°C)", "Battery (%)"])
        # self.tableWidget.setVerticalHeaderLabels(["Sensor 1", "Sensor 2", "Sensor 3"])

        # self.table_worker = TableWorker()
        # self.table_worker.data_ready.connect(self.update_table)
        # self.table_worker.start()
        self.tableWidget.setColumnCount(3)
        self.tableWidget.setRowCount(5)
        for row in range(self.tableWidget.row_count()):
            species_item= QTableWidgetItem()
            species_item.setTextAlignment(Qt.AlignCenter)
            self.tableWidget.setItem(row , 0 , species_item)
            
            count_item= QTableWidgetItem()
            count_item.setTextAlignment(Qt.AlignCenter)
            self.tableWidget.setItem(row , 1, count_item)
            
            freq_item= QTableWidgetItem("")
            freq_item.setTextAlignment(Qt.AlignCenter)
            freq_item.setFlags(freq_item.flags() & ~Qt.ItemIsEditable)
            self.tableWidget.setItem(row , 2 , freq_item)
            
            self.calculatebtn.clicked.connect(self.calculate_freq)
            
            def calculate_freq():
                total_count =0
                row_count =[]
                
                
                for row in  range(self.tableWidget.rowcount()):
                    count_item= self.tableWidget.item(row,1)
                    count_text =count_item.text() if count_item else "0"
                    try:
                        count= float(count_text)
                        if count< 0:
                            raise ValueError
                        
                    except ValueError:
                        count =0
                        QMessageBox.warning(self , "invalid input",f"non-numeric value in {row+1}")
                        count_item.setText("0")
                        
                        row_count.append(count)
                        total_count +=count
                for row, count in enumerate(row_count):
                    freq_item = self.tableWidget.item(row,2)
                    freq = 0 if total_count ==0 else (count / total_count)*100
                    freq_item.setText(f"{freq:.2f}%")
                        


        # FILES
        self.load_existing_files()
        # self.loadodfiles()
        self.fileListWidget.itemDoubleClicked.connect(self.open_file)
        self.detect.clicked.connect(self.startod)
        self.detect_worker= None
    def change_camera(self,selected_text):
        cam_index =self.camera_worker_role_to_index.get(selected_text,0)
        
        
        if self.camera_worker:
            self.camera_worker.stop()
            self.camera_worker = None
            
            self.camera_worker=CameraWorker(camera_index=cam_index)
            self.camera_worker.image_data.connect(self.update_image)
            self.camera_worker.start()
            
    def update_image(self,qimg):
        self.CameraLabel.setPixmap(QPixmap.fromImage(qimg))
        self.CameraLabel.setScaledContents(True)
             
        
_    # CAMERA UPDATE
    def update_camera_frame(self, qimg):
        self.label.setPixmap(QPixmap.fromImage(qimg))

    def freeze_camera(self):
        self.camera_worker.toggle_freeze()
        self.freeze.setText("Unfreeze" if self.camera_worker.is_frozen else "Freeze")

    def capture_frame(self):
        self.camera_worker.capture_frame()

    def toggle_recording(self):
        filepath = self.camera_worker.toggle_recording()

        if self.camera_worker.is_recording:
            self.record.setText("Stop Recording")
            self.record.setStyleSheet("background:red;")
            if filepath:
                self.add_file_to_list(filepath)
        else:
            self.record.setText("Record")
            self.record.setStyleSheet("")
            
    def update_graph(self, x_value, y_value):
    # Add new data point
        self.x_data.append(x_value)
        self.y_data.append(y_value)
        
        # Keep only last 20 points for better visualization
        if len(self.x_data) > 20:
            self.x_data = self.x_data[-20:]
            self.y_data = self.y_data[-20:]
        
        # Clear previous plot
        self.canvas.ax.clear()
        
        # Plot the data
        self.canvas.ax.plot(self.x_data, self.y_data, marker='o', color='#61A4AD', linewidth=2)
        
        # Labels and title
        self.canvas.ax.set_xlabel("Time (s)")
        self.canvas.ax.set_ylabel("Value")
        self.canvas.ax.set_title("Live Sensor Data")
        
        # Grid style
        self.canvas.ax.grid(True, color='#0F4F5A', alpha=0.3)
        
        # Set background to match tab color
        self.canvas.ax.set_facecolor('#07575B')        # Axes background
        self.canvas.fig.patch.set_facecolor('#07575B') # Figure background
        
        # Text and tick colors
        self.canvas.ax.tick_params(colors='#d6e8ea')
        self.canvas.ax.xaxis.label.set_color('#d6e8ea')
        self.canvas.ax.yaxis.label.set_color('#d6e8ea')
        self.canvas.ax.title.set_color('#d6e8ea')
        
        # Spine colors
        self.canvas.ax.spines['bottom'].set_color('#1a343d')
        self.canvas.ax.spines['top'].set_color('#1a343d')
        self.canvas.ax.spines['left'].set_color('#1a343d')
        self.canvas.ax.spines['right'].set_color('#1a343d')
        
        # Redraw canvas
        self.canvas.draw()




    # FILES TAB
    def load_existing_files(self):
        self.fileListWidget.clear()

        if os.path.exists("captured_images"):
            for name in sorted(os.listdir("captured_images"), reverse=True):
                if name.lower().endswith(("jpg", "png", "jpeg")):
                    path = os.path.join("captured_images", name)
                    item = QListWidgetItem(f"📷 {name}")
                    item.setData(256, path)
                    self.fileListWidget.addItem(item)
                    item2 = QListWidgetItem(f"🎥 {name}")
                    item2.setData(Qt.UserRole, path)
                    self.odFileListWidget.addItem(item2)


        if os.path.exists("recorded_videos"):
            for name in sorted(os.listdir("recorded_videos"), reverse=True):
                if name.lower().endswith(("avi", "mp4", "mov")):
                    path = os.path.join("recorded_videos", name)
                    item = QListWidgetItem(f"🎥 {name}")
                    item.setData(256, path)
                    self.fileListWidget.addItem(item)
                    item2 = QListWidgetItem(f"🎥 {name}")
                    item2.setData(Qt.UserRole, path)
                    self.odFileListWidget.addItem(item2)
 
    # def load_existing_files(self):
    # self.fileListWidget.clear()
    # self.odFileListWidget.clear()

    # if os.path.exists("captured_images"):
    #     for name in sorted(os.listdir("captured_images"), reverse=True):
    #         if name.lower().endswith(("jpg", "png", "jpeg")):
    #             path = os.path.join("captured_images", name)

    #             item1 = QListWidgetItem(f"📷 {name}")
    #             item1.setData(Qt.UserRole, path)
    #             self.fileListWidget.addItem(item1)

    #             item2 = QListWidgetItem(f"📷 {name}")
    #             item2.setData(Qt.UserRole, path)
    #             self.odFileListWidget.addItem(item2)

    # if os.path.exists("recorded_videos"):
    #     for name in sorted(os.listdir("recorded_videos"), reverse=True):
    #         if name.lower().endswith(("avi", "mp4", "mov")):
    #             path = os.path.join("recorded_videos", name)

    #             item1 = QListWidgetItem(f"🎥 {name}")
    #             item1.setData(Qt.UserRole, path)
    #             self.fileListWidget.addItem(item1)

    #             item2 = QListWidgetItem(f"🎥 {name}")
    #             item2.setData(Qt.UserRole, path)
    #             self.odFileListWidget.addItem(item2)


    def add_file_to_list(self, filepath):
        name = os.path.basename(filepath)
        icon = "📷" if name.lower().endswith((".jpg", ".png", ".jpeg")) else "🎥"
        item = QListWidgetItem(f"{icon} {name}")
        item.setData(256, filepath)
        self.fileListWidget.insertItem(0, item)
        self.odFileListWidget.insertItem(0,item)
        

    def open_file(self, item):
        path = item.data(256)
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(path)))


    # GRAPH
    def update_graph(self, x, y):
        self.x_data.append(x)
        self.y_data.append(y)

        if len(self.x_data) > 20:
            self.x_data = self.x_data[-20:]
            self.y_data = self.y_data[-20:]

        self.canvas.ax.clear()
        self.canvas.ax.plot(self.x_data, self.y_data, marker="o", color="#00A8F3")
        self.canvas.draw()


    # # TABLE
    # def update_table(self, data):
    #     for row in range(3):
    #         for col in range(3):
    #             self.tableWidget.setItem(row, col, QTableWidgetItem(str(data[row][col])))



    # CLEAN EXIT
    def closeEvent(self, event):
        self.camera_worker.stop()
        self.graph_worker.stop()
        self.table_worker.stop()
        event.accept()
    # def loadodfiles(self):
    #     self.odFileListWidget.clear()
    #     folders =["recorded_videos", "captured_images"]
    #     for folder in folders:
    #         if os.path.exists(folder):
    #             for filename in sorted(os.listdir(folder),reverse=True):
    #                 filepath= os.path.join(folder,filename)
    #                 if folder =="recorded_videos" and filename.lower.endswith((".mp4",".avi",".mov")):
    #                     item =QListWidgetItem(f"🎥{filename}")
    #                     item.setData(256,filename)
    #                     self.odFileListWidget.addItem(item)
    #                 elif folder == "captured_images" and filename.lower.endswith((".jpeg",".png",".jpg")):
    #                     item =QListWidgetItem(f"📸{filename}")
    #                     item.setData(256,filename)
    #                     self.odFileListWidget.addItem(item)
                        
    def openfile(self,item):
        filepath= item.data(256)
        if os.path.exists(filepath):
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(filepath)))
                    
        
        
    def startod(self, event):
        selectediteam= self.odFileListWidget.selectedItems()
        if not selectediteam:
            return
        filepath= selectediteam[0].data(256)
        if self.detect_worker is not None:
            self.detect_worker.stop()
            self.detect_worker= None
            
            
        self.detect_worker=  objdetect(filepath)
        self.detect_worker.image_data.connect(
            lambda qimg:self.odDisplayLabel.setPixmap(
                QPixmap.fromImage(qimg).scaled(
                    self.odDisplayLabel.size(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                    

                    )
            )
        )
        self.detect_worker.start()
            
            
            
        
        
        
        


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())















































# # main_window.py
# import sys
# import os
# from PyQt5 import uic
# from PyQt5.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QListWidgetItem, QVBoxLayout
# from PyQt5.QtGui import QPixmap
# from PyQt5.QtCore import QUrl
# from PyQt5.QtGui import QDesktopServices
# from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
# from matplotlib.figure import Figure

# from threads.camera_worker import CameraWorker
# from threads.graph_worker import GraphWorker
# from threads.table_orker import TableWorker   # ← تم التصحيح هنا


# # Matplotlib canvas for graph
# class MplCanvas(FigureCanvas):
#     def __init__(self, parent=None, width=5, height=4, dpi=100):
#         self.fig = Figure(figsize=(width, height), dpi=dpi)
#         self.ax = self.fig.add_subplot(111)
#         super().__init__(self.fig)


# class MainWindow(QMainWindow):
#     def __init__(self):
#         super().__init__()
#         uic.loadUi(r"cv/opos.ui", self)

#         # Graph data storage
#         self.x_data = []
#         self.y_data = []

#         # ========== CAMERA TAB ==========
#         self.camera_worker = CameraWorker()
#         self.camera_worker.image_data.connect(self.update_camera_frame)
#         self.camera_worker.file_saved.connect(self.add_file_to_list)
#         self.camera_worker.start()

#         # Buttons from UI
#         self.freeze.clicked.connect(self.freeze_camera)
#         self.screenshot.clicked.connect(self.capture_frame)
#         self.record.clicked.connect(self.toggle_recording)

#         self.is_recording = False

#         # ========== GRAPH TAB ==========
#         self.canvas = MplCanvas(self, width=5, height=4, dpi=100)

#         # Create layout for graph tab programmatically
#         self.graph_layout = QVBoxLayout(self.tab_3)
#         self.graph_layout.addWidget(self.canvas)

#         self.graph_worker = GraphWorker()
#         self.graph_worker.data_ready.connect(self.update_graph)
#         self.graph_worker.start()

#         # ========== TABLE TAB ==========
#         # Table Widget MUST exist in UI (you need to add it)
#         self.tableWidget.setColumnCount(3)
#         self.tableWidget.setRowCount(3)
#         self.tableWidget.setHorizontalHeaderLabels(["Depth (m)", "Temperature (°C)", "Battery (%)"])
#         self.tableWidget.setVerticalHeaderLabels(["Sensor 1", "Sensor 2", "Sensor 3"])
#         self.tableWidget.setColumnWidth(0, 150)
#         self.tableWidget.setColumnWidth(1, 150)
#         self.tableWidget.setColumnWidth(2, 150)

#         self.table_worker = TableWorker()
#         self.table_worker.data_ready.connect(self.update_table)
#         self.table_worker.start()

#         # ========== FILES TAB ==========
#         self.load_existing_files()
#         self.fileListWidget.itemDoubleClicked.connect(self.open_file)


#     # ========== CAMERA UPDATE ==========
#     def update_camera_frame(self, qimg):
#         self.label.setPixmap(QPixmap.fromImage(qimg))  # ← label هو اسم الـ QLabel الحقيقي


#     # ========== CAMERA CONTROLS ==========
#     def freeze_camera(self):
#         self.camera_worker.toggle_freeze()
#         if self.camera_worker.is_frozen:
#             self.freeze.setText("Unfreeze")
#         else:
#             self.freeze.setText("Freeze")

#     def capture_frame(self):
#         self.camera_worker.capture_frame()

#     def toggle_recording(self):
#         filepath = self.camera_worker.toggle_recording()

#         if self.camera_worker.is_recording:
#             self.record.setText("Stop Recording")
#             self.record.setStyleSheet("background-color: #c62828;")
#             if filepath:
#                 self.add_file_to_list(filepath)
#         else:
#             self.record.setText("Record")
#             self.record.setStyleSheet("")


#     # ========== FILES TAB ==========
#     def load_existing_files(self):
#         self.fileListWidget.clear()

#         # Images
#         image_folder = "captured_images"
#         if os.path.exists(image_folder):
#             for filename in sorted(os.listdir(image_folder), reverse=True):
#                 if filename.lower().endswith(('.jpg', '.png', '.jpeg')):
#                     filepath = os.path.join(image_folder, filename)
#                     item = QListWidgetItem(f"📷 {filename}")
#                     item.setData(256, filepath)
#                     self.fileListWidget.addItem(item)

#         # Videos
#         video_folder = "recorded_videos"
#         if os.path.exists(video_folder):
#             for filename in sorted(os.listdir(video_folder), reverse=True):
#                 if filename.lower().endswith(('.avi', '.mp4', '.mov')):
#                     filepath = os.path.join(video_folder, filename)
#                     item = QListWidgetItem(f"🎥 {filename}")
#                     item.setData(256, filepath)
#                     self.fileListWidget.addItem(item)

#     def add_file_to_list(self, filepath):
#         filename = os.path.basename(filepath)

#         icon = "📷" if filename.lower().endswith(('.jpg', '.png', '.jpeg')) else "🎥"

#         item = QListWidgetItem(f"{icon} {filename}")
#         item.setData(256, filepath)
#         self.fileListWidget.insertItem(0, item)

#     def open_file(self, item):
#         filepath = item.data(256)
#         if os.path.exists(filepath):
#             QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(filepath)))


#     # ========== GRAPH UPDATE ==========
#     def update_graph(self, x_value, y_value):
#         self.x_data.append(x_value)
#         self.y_data.append(y_value)

#         if len(self.x_data) > 20:
#             self.x_data = self.x_data[-20:]
#             self.y_data = self.y_data[-20:]

#         self.canvas.ax.clear()
#         self.canvas.ax.plot(self.x_data, self.y_data, marker='o', color='#2196F3')
#         self.canvas.ax.set_xlabel("Time (s)")
#         self.canvas.ax.set_ylabel("Value")
#         self.canvas.ax.set_title("Live Sensor Data")
#         self.canvas.ax.grid(True)
#         self.canvas.draw()


#     # ========== TABLE UPDATE ==========
#     def update_table(self, sensor_data):
#         for row in range(3):
#             for col in range(3):
#                 self.tableWidget.setItem(row, col, QTableWidgetItem(str(sensor_data[row][col])))


#     # ========== CLEANUP ==========
#     def closeEvent(self, event):
#         self.camera_worker.stop()
#         self.graph_worker.stop()
#         self.table_worker.stop()
#         event.accept()


# # Run
# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     window = MainWindow()
#     window.show()
#     sys.exit(app.exec_())
