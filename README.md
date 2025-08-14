# USDT Converter

A simple and elegant USDT to KRW currency converter application built with Python and PySide6.

## Features

- Real-time USDT to KRW exchange rate updates from Bithumb exchange
- Bidirectional conversion (USDT ↔ KRW)
- Clean and modern UI with Fusion style
- Automatic formatting for Korean currency (억원, 만원)
- Error handling with automatic retry mechanism
- Standalone Windows executable

## Requirements

- Python 3.8+
- PySide6
- ccxt

## Installation

1. Clone the repository:
```bash
git clone https://github.com/mingtchoco/USDT_Converter.git
cd USDT_Converter
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the application:
```bash
python main.py
```

Or use the pre-built Windows executable from the releases section.

## Building

To create a standalone executable:
```bash
pyinstaller build.spec
```

Or use the build script:
```bash
build.bat
```

## License

MIT License