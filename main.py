import sys
import logging
from typing import Optional, Union
import ccxt
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel
from PySide6.QtCore import Qt, QTimer, Slot, QObject, Signal
from PySide6.QtGui import QFont, QDoubleValidator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ExchangeRateUpdater(QObject):
    rate_updated = Signal(float)
    error_occurred = Signal(str)
    
    def __init__(self, update_interval: int = 3000) -> None:
        super().__init__()
        self.exchange = ccxt.bithumb()
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_rate)
        self.timer.start(update_interval)
        self.consecutive_errors = 0
        self.max_consecutive_errors = 5

    def get_exchange_rate(self) -> Optional[float]:
        try:
            ticker = self.exchange.fetch_ticker('USDT/KRW')
            rate = ticker.get('last')
            if rate and rate > 0:
                self.consecutive_errors = 0
                return float(rate)
            return None
        except ccxt.NetworkError as e:
            logger.warning(f"Network error fetching exchange rate: {e}")
            self.consecutive_errors += 1
            self.handle_error("Network connection error")
        except ccxt.ExchangeError as e:
            logger.error(f"Exchange error: {e}")
            self.consecutive_errors += 1
            self.handle_error("Exchange service error")
        except Exception as e:
            logger.error(f"Unexpected error fetching exchange rate: {e}")
            self.consecutive_errors += 1
            self.handle_error("Unexpected error occurred")
        return None
    
    def handle_error(self, message: str) -> None:
        if self.consecutive_errors >= self.max_consecutive_errors:
            self.timer.stop()
            self.error_occurred.emit(f"{message}. Stopping updates after {self.consecutive_errors} consecutive errors.")
        else:
            self.error_occurred.emit(message)

    @Slot()
    def update_rate(self) -> None:
        rate = self.get_exchange_rate()
        if rate:
            self.rate_updated.emit(rate)
    
    def restart_updates(self) -> None:
        self.consecutive_errors = 0
        if not self.timer.isActive():
            self.timer.start()

class StylizedLineEdit(QLineEdit):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setStyleSheet("""
            QLineEdit {
                background-color: #f0f0f0;
                color: #333333;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 1px solid #4a90e2;
            }
            QLineEdit:disabled {
                background-color: #e0e0e0;
                color: #888888;
            }
        """)

    def mouseDoubleClickEvent(self, event) -> None:
        self.clear()
        super().mouseDoubleClickEvent(event)

class CurrencyConverter(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.exchange_rate: Optional[float] = None
        self.is_programmatic_update = False
        self.initUI()
        self.setup_updater()

    def initUI(self) -> None:
        self.setWindowTitle('테더')
        self.setFixedSize(200, 120)
        self.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                color: #333333;
            }
            QLabel {
                font-size: 14px;
            }
        """)

        layout = QVBoxLayout()

        usd_layout = QHBoxLayout()
        self.usd_input = StylizedLineEdit()
        validator = QDoubleValidator(0.0, float('inf'), 2)
        validator.setNotation(QDoubleValidator.StandardNotation)
        self.usd_input.setValidator(validator)
        self.usd_input.textChanged.connect(self.on_usd_changed)
        self.usd_input.setEnabled(False)
        usd_label = QLabel('USDT:')
        usd_label.setFixedWidth(40)
        usd_layout.addWidget(usd_label)
        usd_layout.addWidget(self.usd_input)

        krw_layout = QHBoxLayout()
        self.krw_input = StylizedLineEdit()
        krw_validator = QDoubleValidator(0.0, float('inf'), 0)
        krw_validator.setNotation(QDoubleValidator.StandardNotation)
        self.krw_input.setValidator(krw_validator)
        self.krw_input.textChanged.connect(self.on_krw_changed)
        self.krw_input.setEnabled(False)
        krw_label = QLabel('KRW:')
        krw_label.setFixedWidth(40)
        krw_layout.addWidget(krw_label)
        krw_layout.addWidget(self.krw_input)

        layout.addLayout(usd_layout)
        layout.addLayout(krw_layout)

        self.rate_label = QLabel('로딩 중...')
        self.rate_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.rate_label)

        self.setLayout(layout)

        font = QFont("Arial", 10)
        self.setFont(font)
    
    def setup_updater(self) -> None:
        self.updater = ExchangeRateUpdater(update_interval=3000)
        self.updater.rate_updated.connect(self.update_exchange_rate)
        self.updater.error_occurred.connect(self.handle_update_error)

    @Slot(float)
    def update_exchange_rate(self, rate: float) -> None:
        self.exchange_rate = rate
        self.rate_label.setText(f'1 USDT = {int(rate):,} KRW')
        self.rate_label.setStyleSheet("color: #2e7d32;")
        
        if not self.usd_input.isEnabled():
            self.usd_input.setEnabled(True)
            self.krw_input.setEnabled(True)
        
        if self.usd_input.text() and not self.krw_input.hasFocus():
            self.is_programmatic_update = True
            self.on_usd_changed()
            self.is_programmatic_update = False
    
    @Slot(str)
    def handle_update_error(self, error_message: str) -> None:
        self.rate_label.setText(f'Error: {error_message}')
        self.rate_label.setStyleSheet("color: #d32f2f;")
        logger.error(f"Update error: {error_message}")

    @Slot()
    def on_usd_changed(self) -> None:
        if (self.usd_input.hasFocus() or self.is_programmatic_update) and self.exchange_rate:
            try:
                text = self.usd_input.text().strip().replace(',', '')
                if not text:
                    self.krw_input.clear()
                    return
                    
                usd_value = float(text)
                if usd_value < 0:
                    return
                    
                krw_value = usd_value * self.exchange_rate
                self.is_programmatic_update = True
                self.krw_input.setText(self.format_currency(krw_value, 'KRW'))
                self.is_programmatic_update = False
            except (ValueError, OverflowError) as e:
                logger.debug(f"Invalid USD input: {e}")
                if not self.is_programmatic_update:
                    self.krw_input.clear()

    @Slot()
    def on_krw_changed(self) -> None:
        if self.krw_input.hasFocus() and not self.is_programmatic_update and self.exchange_rate:
            try:
                text = self.krw_input.text().strip().replace(',', '')
                if not text:
                    self.usd_input.clear()
                    return
                    
                input_value = float(text)
                if input_value < 0:
                    return
                    
                krw_value = input_value * 10000
                usd_value = krw_value / self.exchange_rate
                
                self.is_programmatic_update = True
                self.usd_input.setText(self.format_currency(usd_value, 'USDT'))
                self.is_programmatic_update = False
            except (ValueError, ZeroDivisionError, OverflowError) as e:
                logger.debug(f"Invalid KRW input: {e}")
                self.usd_input.clear()

    def format_currency(self, value: float, currency: str) -> str:
        try:
            if currency == 'KRW':
                value = int(round(value))
                if value >= 100000000:
                    billions = value // 100000000
                    millions = (value % 100000000) // 10000
                    if millions > 0:
                        return f"{billions}억 {millions:,}만원"
                    else:
                        return f"{billions}억원"
                elif value >= 10000:
                    millions = value // 10000
                    remainder = value % 10000
                    if remainder >= 5000:
                        return f"{millions:,}만 {remainder:,}원"
                    return f"{millions:,}만원"
                else:
                    return f"{value:,}원"
            elif currency == 'USDT':
                if value >= 1000:
                    return f"{int(value):,}"
                elif value >= 1:
                    return f"{value:.2f}"
                else:
                    return f"{value:.4f}"
        except (ValueError, OverflowError) as e:
            logger.error(f"Error formatting {currency}: {e}")
            return "Error"
    
    def closeEvent(self, event) -> None:
        if hasattr(self, 'updater'):
            self.updater.timer.stop()
        event.accept()

def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle('fusion')
    app.setApplicationName('USDT-KRW Converter')
    
    converter = CurrencyConverter()
    converter.show()
    
    sys.exit(app.exec())

if __name__ == '__main__':
    main()