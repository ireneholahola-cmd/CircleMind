"""CircleMind — Green Wave Coordination Calculator."""

import sys

from PyQt5.QtWidgets import QApplication

from src.modules.calculator.ui.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("CircleMind")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
