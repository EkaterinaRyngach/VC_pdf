# Генератор чеков из CSV

Скрипт для генерации PDF чеков из CSV файла с товарами.

## Установка

```bash
pip install -r requirements.txt
```

## Использование

1. Подготовьте CSV файл `products.csv` с колонками: `product`, `price`, `qty`
2. Запустите скрипт:
```bash
python receipt_generator.py
```

## Формат CSV

```csv
product,price,qty
Хлеб белый,45.50,2
Молоко 3.2%,78.90,1
```

## Результат

PDF файл будет сохранен в папке `output/` с именем `receipt_YYYY-MM-DD_HH-MM-SS.pdf` и автоматически откроется в браузере.
