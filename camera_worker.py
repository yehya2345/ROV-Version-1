# camera_worker.py
import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage

class CameraWorker(QThread):
    image_data = pyqtSignal(QImage)

    def __init__(self, camera_index=0):
        super().__init__()
        self.camera_index = camera_index
        self.thread_active = True

    def run(self):
        cap = cv2.VideoCapture(self.camera_index)

        if not cap.isOpened():
            print("Error: Cannot open camera")
            return

        while self.thread_active:
            ret, frame = cap.read()
            if not ret:
                continue

            # ---------- Green crab detection logic ----------
            result = frame.copy()
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            lower_green = np.array([25, 30, 20])
            upper_green = np.array([95, 255, 255])
            mask = cv2.inRange(hsv, lower_green, upper_green)

            # Morphology
            kernel_small = np.ones((5,5), np.uint8)
            kernel_large = np.ones((7,7), np.uint8)
            mask_clean = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel_large, iterations=2)
            mask_clean = cv2.morphologyEx(mask_clean, cv2.MORPH_CLOSE, kernel_small, iterations=2)

            # Contours
            contours, _ = cv2.findContours(mask_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            min_area = 500
            max_area = 50000
            valid_crabs = [c for c in contours if min_area < cv2.contourArea(c) < max_area]

            # Draw bounding boxes and labels
            for i, c in enumerate(valid_crabs, 1):
                x, y, w, h = cv2.boundingRect(c)
                cv2.rectangle(result, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(result, f'Crab {i}', (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.drawContours(result, [c], -1, (255, 0, 0), 2)

            cv2.putText(result, f'Count: {len(valid_crabs)}', (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
            # ---------- End detection logic ----------

            # Convert to QImage and emit
                #Why? OpenCV uses BGR color order, but Qt expects RGB.
                # What it does: Swaps the color channels so colors display correctly in PyQt5.
                # Without this, red and blue would appear swapped.
            rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
                # h = height of the image (number of rows)

                # w = width of the image (number of columns)

                # ch = number of color channels (should be 3 for RGB)

                # We need these to tell QImage how big the image is and how it is stored in memory.
            h, w, ch = rgb.shape
            #Each row of the image in memory has w pixels × ch channels
            bytes_per_line = ch * w
            #QImage.Format_RGB888 → tells Qt the image is RGB with 8 bits per channel
            qimg = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
            # image_data is a PyQt signal.
            # What it does: Sends the qimg to the main GUI thread.
            self.image_data.emit(qimg)

        cap.release()

    def stop(self):
        self.thread_active = False
        self.quit()
        self.wait()