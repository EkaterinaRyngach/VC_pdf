#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Receipt Generator - генератор PDF чеков из CSV и HTML шаблона
Читает данные из CSV, подставляет в HTML шаблон, конвертирует в PDF
"""

import csv
import os
import webbrowser
import html as html_escape
from datetime import datetime
from pathlib import Path
from io import BytesIO

try:
    from xhtml2pdf import pisa
except ImportError:
    print("❌ Ошибка: xhtml2pdf не установлен")
    print("Установи: pip install xhtml2pdf")
    exit(1)


def read_csv(filename='products.csv'):
    """
    Читает CSV файл и возвращает список словарей
    
    Args:
        filename (str): путь к CSV файлу
        
    Returns:
        list: список товаров [{'product': '...', 'price': '...', 'qty': '...'}, ...]
    """
    try:
        if not os.path.exists(filename):
            raise FileNotFoundError(f"❌ Файл {filename} не найден!")
            
        items = []
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            # Проверка что колонки правильные
            if reader.fieldnames != ['product', 'price', 'qty']:
                raise ValueError(f"❌ CSV должен содержать колонки: product, price, qty")
            
            for row in reader:
                items.append(row)
        
        print(f"✅ CSV прочитан: {len(items)} товаров")
        return items
        
    except Exception as e:
        print(f"❌ Ошибка при чтении CSV: {e}")
        exit(1)


def calculate_totals(items):
    """
    Вычисляет итоговые суммы
    
    Args:
        items (list): список товаров
        
    Returns:
        tuple: (общая_сумма, список_товаров_с_итогами)
    """
    total = 0
    items_with_totals = []
    
    for item in items:
        try:
            price = float(item['price'])
            qty = int(item['qty'])
            item_total = price * qty
            total += item_total
            
            items_with_totals.append({
                'product': item['product'],
                'price': f"{price:.2f}",
                'qty': qty,
                'total': f"{item_total:.2f}"
            })
        except ValueError as e:
            print(f"❌ Ошибка в данных товара {item['product']}: {e}")
            exit(1)
    
    return total, items_with_totals


def generate_items_html(items_with_totals):
    """
    Генерирует HTML для каждого товара (строки таблицы)
    
    Args:
        items_with_totals (list): список товаров с вычисленными суммами
        
    Returns:
        str: HTML код для товаров (строки таблицы)
    """
    items_html = ""
    for item in items_with_totals:
        # Экранируем HTML символы, но сохраняем кириллицу
        product_name = html_escape.escape(item['product'])
        items_html += f"""
        <tr>
            <td>{product_name}</td>
            <td class="text-right">{item['price']}</td>
            <td class="text-right">{item['qty']}</td>
            <td class="text-right">{item['total']}</td>
        </tr>
        """
    return items_html


def load_template(filename='receipt_template.html'):
    """
    Загружает HTML шаблон
    
    Args:
        filename (str): путь к HTML файлу
        
    Returns:
        str: содержимое HTML шаблона
    """
    try:
        if not os.path.exists(filename):
            raise FileNotFoundError(f"❌ Файл {filename} не найден!")
            
        with open(filename, 'r', encoding='utf-8') as f:
            template = f.read()
        
        print(f"✅ Шаблон загружен")
        return template
        
    except Exception as e:
        print(f"❌ Ошибка при чтении шаблона: {e}")
        exit(1)


def render_template(template, items_html, total):
    """
    Подставляет данные в HTML шаблон
    
    Args:
        template (str): HTML шаблон
        items_html (str): HTML код товаров
        total (float): общая сумма
        
    Returns:
        str: готовый HTML с подставленными данными
    """
    now = datetime.now()
    date_str = now.strftime("%d.%m.%Y")
    datetime_str = now.strftime("%d.%m.%Y %H:%M:%S")
    
    # Подставляем плейсхолдеры
    html = template.replace('{{ product }}', items_html)
    html = html.replace('{{ items_html }}', items_html)  # На случай если используется в шаблоне
    html = html.replace('{{ total }}', f"{total:.2f}")
    html = html.replace('{{ subtotal }}', f"{total:.2f}")
    html = html.replace('{{ date }}', date_str)
    html = html.replace('{{ print_date }}', datetime_str)
    
    return html


def create_output_directory():
    """
    Создаёт папку output если её нет
    """
    output_dir = Path('output')
    output_dir.mkdir(exist_ok=True)
    return output_dir


def find_windows_font(font_name):
    """
    Находит системный шрифт Windows
    
    Args:
        font_name: Имя шрифта (например, 'arial', 'times')
        
    Returns:
        str: Абсолютный путь к шрифту в формате file:/// или None
    """
    windows_fonts = Path("C:/Windows/Fonts")
    possible_names = [
        f"{font_name}.ttf",
        f"{font_name}.TTF",
        f"{font_name.replace(' ', '')}.ttf",
        f"{font_name.replace(' ', '')}.TTF",
    ]
    
    for name in possible_names:
        font_path = windows_fonts / name
        if font_path.exists():
            abs_path = str(font_path.absolute())
            # Конвертируем в формат file:/// для xhtml2pdf
            return f"file:///{abs_path.replace(chr(92), '/')}"
    
    return None


def fix_fonts_in_html(html_content):
    """
    Заменяет пути к шрифтам в HTML на системные шрифты Windows для поддержки кириллицы
    
    Args:
        html_content: HTML содержимое
        
    Returns:
        str: HTML с исправленными путями к шрифтам
    """
    # Пытаемся найти Arial (точно есть в Windows и поддерживает кириллицу)
    arial_path = find_windows_font("arial")
    
    if arial_path:
        # Заменяем пути к встроенным шрифтам xhtml2pdf на системные
        # Используем правильный формат для xhtml2pdf
        html_content = html_content.replace(
            'url(xhtml2pdf/fonts/DejaVuSans.ttf)',
            f'url({arial_path})'
        )
        html_content = html_content.replace(
            'url(xhtml2pdf/fonts/DejaVuSans-Bold.ttf)',
            f'url({arial_path})'
        )
        # Заменяем имя шрифта везде
        html_content = html_content.replace('"DejaVu Sans"', '"Arial"')
        html_content = html_content.replace("'DejaVu Sans'", "'Arial'")
        html_content = html_content.replace('DejaVu Sans', 'Arial')
    else:
        # Если Arial не найден, пробуем Times New Roman
        times_path = find_windows_font("times")
        if times_path:
            html_content = html_content.replace(
                'url(xhtml2pdf/fonts/DejaVuSans.ttf)',
                f'url({times_path})'
            )
            html_content = html_content.replace(
                'url(xhtml2pdf/fonts/DejaVuSans-Bold.ttf)',
                f'url({times_path})'
            )
            html_content = html_content.replace('"DejaVu Sans"', '"Times New Roman"')
            html_content = html_content.replace("'DejaVu Sans'", "'Times New Roman'")
            html_content = html_content.replace('DejaVu Sans', 'Times New Roman')
    
    return html_content


def generate_pdf(html_content, output_dir='output'):
    """
    Генерирует PDF файл из HTML
    
    Args:
        html_content (str): готовый HTML код
        output_dir (str): папка для сохранения
        
    Returns:
        str: путь к сохранённому PDF файлу
    """
    try:
        # Генерируем имя файла с датой и временем
        now = datetime.now()
        filename = f"receipt_{now.strftime('%Y-%m-%d_%H-%M-%S')}.pdf"
        filepath = os.path.join(output_dir, filename)
        
        # Создаем директорию если её нет
        os.makedirs(output_dir, exist_ok=True)
        
        # Исправляем пути к шрифтам для поддержки кириллицы
        html_content = fix_fonts_in_html(html_content)
        
        # Отладочный вывод (можно закомментировать после проверки)
        if 'file:///' in html_content:
            print("✅ Использованы системные шрифты Windows для поддержки кириллицы")
        
        # Убеждаемся, что HTML использует правильную кодировку
        if not isinstance(html_content, bytes):
            html_bytes = html_content.encode('utf-8')
        else:
            html_bytes = html_content
        
        # Конвертируем HTML в PDF с правильной кодировкой UTF-8
        print(f"📄 Генерирую PDF...")
        
        with open(filepath, "wb") as result_file:
            pisa_status = pisa.CreatePDF(
                BytesIO(html_bytes),
                dest=result_file,
                encoding='UTF-8'
            )
        
        if pisa_status.err:
            raise Exception(f"Ошибка при создании PDF: {pisa_status.err}")
        
        print(f"✅ PDF создан: {filepath}")
        return filepath
        
    except Exception as e:
        print(f"❌ Ошибка при создании PDF: {e}")
        exit(1)


def open_pdf(filepath):
    """
    Открывает PDF в браузере или приложении по умолчанию
    
    Args:
        filepath (str): путь к PDF файлу
    """
    try:
        # Преобразуем в абсолютный путь
        absolute_path = os.path.abspath(filepath)
        
        # Открываем в браузере (правильный формат для Windows)
        webbrowser.open(f'file:///{absolute_path.replace(chr(92), "/")}')
        print(f"📄 Открываю PDF в браузере...")
        
    except Exception as e:
        print(f"⚠️  Не удалось открыть PDF автоматически: {e}")
        print(f"📂 Файл сохранён в: {filepath}")


def main():
    """
    Главная функция - координирует весь процесс
    """
    print("🔄 Генератор PDF чеков")
    print("=" * 50)
    
    # 1. Читаем CSV
    items = read_csv('products.csv')
    
    # 2. Вычисляем суммы
    total, items_with_totals = calculate_totals(items)
    print(f"✅ Суммы вычислены. Итого: {total:.2f} руб.")
    
    # 3. Генерируем HTML для товаров
    items_html = generate_items_html(items_with_totals)
    
    # 4. Загружаем шаблон
    template = load_template('receipt_template.html')
    
    # 5. Подставляем данные в шаблон
    html_content = render_template(template, items_html, total)
    print(f"✅ Шаблон заполнен")
    
    # 6. Создаём папку output
    output_dir = create_output_directory()
    
    # 7. Генерируем PDF
    pdf_path = generate_pdf(html_content, output_dir)
    
    # 8. Открываем PDF
    open_pdf(pdf_path)
    
    print("=" * 50)
    print("✅ Готово!")


if __name__ == '__main__':
    main()
