#   ___ _   _ _____ _____ _     _     ___ ____      _     _   _  ____ _____
#  |_ _| \ | |_   _| ____| |   | |   |_ _/ ___|    / \   | | | |/ ___| ____|
#   | ||  \| | | | |  _| | |   | |    | | |  _    / _ \  | | | | |  _|  _|
#   | || |\  | | | | |___| |___| |___ | | |_| |  / ___ \ | |_| | |_| | |___
#  |___|_| \_| |_| |_____|_____|_____|___\____| /_/   \_\ \___/ \____|_____|
#
#                       CAN Bus Analyzer
# =================================================================
#
#  DEVELOPER : Avram Kovačević
#  PROJECT   : IntelliGauge
#  PURPOSE   : CAN Bus traffic analysis and signal
#              investigation for automotive applications
#  VERSION   : 1.0
#
#  A supporting development utility within the IntelliGauge
#  project, designed to analyze CAN communication logs,
#  identify message patterns and support signal decoding.
#
#  December 2026
# ==================================================================

import sys
import re

from collections import defaultdict
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QFileDialog,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QHeaderView,
    QSplitter,
)

from PySide6.QtCore import Qt


# ============================================================
# CAN LOG PARSER
# ============================================================

class CANParser:

    # Example:
    # ID: 0x208 STD DLC: 8 DATA: 19 50 2F 00 4C 32 00 32

    PATTERN = re.compile(
        r"(?:\[(?P<timestamp>\d+(?:\.\d+)?)\s*ms\]\s*)?"
        r"ID:\s*(?P<can_id>0x[0-9A-Fa-f]+)\s+"
        r"(?P<frame_type>STD|EXT)\s+"
        r"DLC:\s*(?P<dlc>\d+)\s+"
        r"DATA:\s*(?P<data>(?:[0-9A-Fa-f]{2}\s*)*)",
        re.IGNORECASE
    )

    @staticmethod
    def parse_file(file_path):

        messages = []
        errors = []

        with open(file_path, "r", encoding="utf-8-sig") as file:

            for line_number, line in enumerate(file, start=1):

                line = line.strip()

                if not line:
                    continue

                match = CANParser.PATTERN.fullmatch(line)

                if not match:
                    errors.append(line_number)
                    continue

                timestamp = match.group("timestamp")
                timestamp_ms = float(timestamp) if timestamp is not None else None

                can_id = int(match.group("can_id"), 16)
                frame_type = match.group("frame_type").upper()
                dlc = int(match.group("dlc"))

                data = bytes.fromhex(match.group("data"))

                # Validate CAN ID range and payload length before storing.
                max_can_id = 0x7FF if frame_type == "STD" else 0x1FFFFFFF

                if not 0 <= can_id <= max_can_id:
                    errors.append(line_number)
                    continue

                if dlc != len(data) or dlc > 8:
                    errors.append(line_number)
                    continue

                messages.append({
                    "id": can_id,
                    "type": frame_type,
                    "dlc": dlc,
                    "data": data,
                    "timestamp_ms": timestamp_ms,
                })

        return messages, errors


# ============================================================
# CALCULATE FREQUENCY
# ============================================================

def calculate_frequency(messages):
    """Calculate average message frequency in Hz from available timestamps."""
    timestamps = sorted(
        msg["timestamp_ms"]
        for msg in messages
        if msg.get("timestamp_ms") is not None
    )

    if len(timestamps) < 2:
        return None

    elapsed_ms = timestamps[-1] - timestamps[0]

    if elapsed_ms <= 0:
        return None

    return (len(timestamps) - 1) * 1000.0 / elapsed_ms


# ============================================================
# CAN ANALYZER
# ============================================================

class CANAnalyzer(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("IntelliGauge CAN Analyzer")
        self.resize(1200, 750)

        self.messages = []
        self.can_groups = {}

        self.init_ui()
    
      

    # --------------------------------------------------------
    # USER INTERFACE
    # --------------------------------------------------------

    def init_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(10)

        # HEADER

        title = QLabel("IntelliGauge CAN Analyzer")

        title.setStyleSheet("""
            font-size: 25px;
            font-weight: bold;
            color: #00BFD8;
        """)

        subtitle = QLabel(
            "CAN Bus Analysis Environment  |  Created by Avram Kovačević"
        )
        subtitle.setStyleSheet("color: #888888;")

        project_note = QLabel(
            "A supporting utility developed as part of the IntelliGauge project."
        )
        project_note.setStyleSheet("color: #666666; font-size: 11px;")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)
        main_layout.addWidget(project_note)

        # TOOLBAR

        toolbar = QHBoxLayout()

        open_button = QPushButton("Open CAN Log")
        open_button.clicked.connect(self.open_log)

        self.file_label = QLabel("No file loaded")

        toolbar.addWidget(open_button)
        toolbar.addWidget(self.file_label)
        toolbar.addStretch()

        main_layout.addLayout(toolbar)

        # SUMMARY

        self.summary_label = QLabel(
            "Messages: 0 | CAN IDs: 0 | Timestamped: 0 | Invalid lines: 0"
        )

        self.summary_label.setStyleSheet("""
            background-color: #252525;
            padding: 10px;
            border-radius: 5px;
            color: white;
        """)

        main_layout.addWidget(self.summary_label)

        # SPLITTER

        splitter = QSplitter(Qt.Orientation.Vertical)

        # CAN ID TABLE

        self.id_table = QTableWidget()

        self.id_table.setColumnCount(7)

        self.id_table.setHorizontalHeaderLabels([
            "CAN ID",
            "Frame Type",
            "Messages",
            "DLC",
            "Changing Bytes",
            "Last Timestamp [ms]",
            "Frequency [Hz]"
        ])

        self.id_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.id_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.id_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.id_table.itemSelectionChanged.connect(
            self.show_selected_id
        )

        splitter.addWidget(self.id_table)

        # MESSAGE INSPECTOR

        self.detail_label = QLabel(
            "Select a CAN ID to inspect its messages"
        )

        self.detail_label.setStyleSheet(
            "font-weight: bold; padding: 5px;"
        )

        detail_widget = QWidget()

        detail_layout = QVBoxLayout(detail_widget)

        detail_layout.addWidget(self.detail_label)

        self.message_table = QTableWidget()

        self.message_table.setColumnCount(9)

        self.message_table.setHorizontalHeaderLabels([
            "Timestamp [ms]",
            "Byte 0",
            "Byte 1",
            "Byte 2",
            "Byte 3",
            "Byte 4",
            "Byte 5",
            "Byte 6",
            "Byte 7"
        ])

        self.message_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.message_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        detail_layout.addWidget(self.message_table)

        splitter.addWidget(detail_widget)

        splitter.setSizes([300, 350])

        main_layout.addWidget(splitter)

        self.statusBar().showMessage("Ready")


    # --------------------------------------------------------
    # OPEN LOG
    # --------------------------------------------------------

    def open_log(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open CAN Log",
            "",
            "CAN Log Files (*.log *.txt);;All Files (*.*)"
        )

        if not file_path:
            return

        try:

            messages, errors = CANParser.parse_file(file_path)

            if not messages:

                QMessageBox.warning(
                    self,
                    "CAN Analyzer",
                    "No valid CAN messages found."
                )

                return

            self.messages = messages

            self.file_label.setText(Path(file_path).name)

            self.analyze_messages()

            self.summary_label.setText(
                f"Messages: {len(messages)} | "
                f"CAN IDs: {len(self.can_groups)} | "
                f"Timestamped: {sum(m['timestamp_ms'] is not None for m in messages)} | "
                f"Invalid lines: {len(errors)}"
            )

            self.statusBar().showMessage(
                f"Loaded: {Path(file_path).name}"
            )

            if errors:

                QMessageBox.warning(
                    self,
                    "Import Warning",
                    f"Loaded {len(messages)} messages.\n"
                    f"Skipped {len(errors)} invalid lines.\n\n"
                    f"First invalid line: {errors[0]}"
                )

        except Exception as error:

            QMessageBox.critical(
                self,
                "Import Error",
                str(error)
            )


    # --------------------------------------------------------
    # ANALYZE MESSAGES
    # --------------------------------------------------------

    def analyze_messages(self):

        self.can_groups = defaultdict(list)

        for message in self.messages:

            key = (message["id"], message["type"])

            self.can_groups[key].append(message)

        self.id_table.setRowCount(0)

        sorted_groups = sorted(
            self.can_groups.items(),
            key=lambda item: item[0][0]
        )

        for (can_id, frame_type), messages in sorted_groups:

            count = len(messages)

            dlc_values = sorted(set(
                message["dlc"] for message in messages
            ))

            dlc_text = ", ".join(map(str, dlc_values))

            # Detect changing bytes

            max_dlc = max(
                message["dlc"] for message in messages
            )

            changing_bytes = 0

            for byte_index in range(max_dlc):

                values = {
                    message["data"][byte_index]
                    for message in messages
                    if byte_index < message["dlc"]
                }

                if len(values) > 1:
                    changing_bytes += 1

            # Add row

            row = self.id_table.rowCount()

            self.id_table.insertRow(row)

            
            timestamps = [
                msg["timestamp_ms"]
                for msg in messages
                if msg["timestamp_ms"] is not None
            ]

            last_timestamp = (
                f"{max(timestamps):.0f}" if timestamps else "N/A"
            )

            frequency = calculate_frequency(messages)
            frequency_text = (
                f"{frequency:.2f}" if frequency is not None else "N/A"
            )

            values = [
                f"0x{can_id:X}",
                frame_type,
                str(count),
                dlc_text,
                str(changing_bytes),
                last_timestamp,
                frequency_text,
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.id_table.setItem(row, column, item)

    
        self.id_table.resizeRowsToContents()

    # --------------------------------------------------------
    # SHOW SELECTED CAN ID
    # --------------------------------------------------------

    def show_selected_id(self):

        selected = self.id_table.selectedItems()

        if not selected:
            return

        row = selected[0].row()

        can_id_text = self.id_table.item(row, 0).text()
        frame_type = self.id_table.item(row, 1).text()

        can_id = int(can_id_text, 16)

        key = (can_id, frame_type)

        messages = self.can_groups[key]

        self.detail_label.setText(
            f"CAN ID: {can_id_text} | "
            f"Messages: {len(messages)} | "
            f"Frame: {frame_type}"
        )

        self.message_table.setRowCount(0)

        for index, message in enumerate(messages):

            row = self.message_table.rowCount()

            self.message_table.insertRow(row)

            timestamp = message["timestamp_ms"]
            timestamp_text = (
                f"{timestamp:.0f}" if timestamp is not None else "N/A"
            )

            values = [timestamp_text]

            values.extend(
                f"{byte:02X}"
                for byte in message["data"]
            )

            # Fill unused byte columns

            while len(values) < 9:
                values.append("—")

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.message_table.setItem(row, column, item)

        self.message_table.resizeRowsToContents()




# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = CANAnalyzer()
    window.show()

    sys.exit(app.exec())