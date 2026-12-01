"""
Провайдер данных приложения NextT.
Загружает Мономатрица.xlsx, предоставляет методы фильтрации.
"""

from pathlib import Path
from typing import List, Optional, Tuple
import re

import pandas as pd

from nextt.config import get_resource_path
from nextt.logger import get_logger

logger = get_logger(__name__)

# Регулярное выражение для распознавания артикулов EVRA радиаторов.
# Формат: F0 + серия(W/Z) + 10 цифр(высота/тип/длина) + P + тип подключения(0/K/L) + 0
# Примеры: F0Z1105005010P00, F0W1009004001PK0
EVRA_ARTICLE_PATTERN = re.compile(r'^F0[A-Z]\d{10}P[0KL]0$', re.IGNORECASE)


# ======================================================================
# МАППИНГ ПОДКЛЮЧЕНИЙ ИЗ ФАЙЛА → ВНУТРЕННИЕ КЛЮЧИ ПРОГРАММЫ
# ======================================================================
# В Мономатрица.xlsx колонка Connection содержит:
#   C-боковое, CV-правое, CV-левое, H-боковое, HV-правое, HV-левое
# В программе используются:
#   K-боковое, VK-правое, VK-левое, H-боковое, HV-правое, HV-левое
CONNECTION_MAP = {
    "C-боковое":  "K-боковое",
    "CV-правое":  "VK-правое",
    "CV-левое":   "VK-левое",
    "H-боковое":  "H-боковое",
    "HV-правое":  "HV-правое",
    "HV-левое":   "HV-левое",
}

# Допустимые типы радиаторов
VALID_TYPES = {"10", "11", "20", "21", "22", "30", "33"}

# Регулярка для извлечения размера из наименования.
# Поддерживает оба формата:
#   "... 10-300-400"          (дефисы, Мономатрица)
#   "... 10/300/400"          (слэши, старый формат)
#   "... 10-300-400 AF"       (с суффиксом)
SIZE_PATTERN = re.compile(r'(\d{2})[\-/](\d{3,4})[\-/](\d{3,4})')

# Регулярка для «починенного» формата со слэшами
SLASH_SIZE_PATTERN = re.compile(r'/(\d{2})/(\d{3,4})/(\d{3,4})')


class DataProvider:
    """
    Единый источник данных о радиаторах и кронштейнах.
    Загружает Excel один раз при создании.
    """

    VALID_HEIGHTS = [200, 300, 400, 500, 600, 900]
    VALID_LENGTHS = list(range(400, 3100, 100))
    VALID_TYPES = ['10', '11', '20', '21', '22', '30', '33']
    CONNECTIONS = ['VK-правое', 'VK-левое', 'K-боковое']

    def __init__(self, file_path: Optional[str] = None):
        if file_path is None:
            file_path = get_resource_path("Мономатрица.xlsx")
            if not Path(file_path).exists():
                file_path = get_resource_path("Матрица.xlsx")

        logger.info(f"Загрузка данных из: {file_path}")
        self._file_path = file_path
        self._radiators_df: Optional[pd.DataFrame] = None
        self._brackets_df: Optional[pd.DataFrame] = None
        self._radiators_meteor_df: Optional[pd.DataFrame] = None
        self._meteor_loaded: bool = False
        self._load()

    # ==================================================================
    # ЗАГРУЗКА
    # ==================================================================

    def _load(self) -> None:
        """Загружает все листы Excel и обрабатывает данные."""
        try:
            all_sheets = pd.read_excel(self._file_path, sheet_name=None, engine='openpyxl')

            # --- Радиаторы ---
            if "Радиаторы" in all_sheets:
                self._radiators_df = all_sheets["Радиаторы"].copy()
            else:
                first_sheet = list(all_sheets.keys())[0]
                self._radiators_df = all_sheets[first_sheet].copy()
                logger.warning(f"Лист 'Радиаторы' не найден, используется: {first_sheet}")

            self._normalize_radiators_df()

            # --- Кронштейны ---
            if "Кронштейны" in all_sheets:
                self._brackets_df = all_sheets["Кронштейны"].copy()
                self._brackets_df['Артикул'] = self._brackets_df['Артикул'].astype(str).str.strip()
                self._brackets_df['Наименование'] = self._brackets_df['Наименование'].astype(str).str.strip()
            else:
                self._brackets_df = pd.DataFrame()
                logger.warning("Лист 'Кронштейны' не найден")

            logger.info(
                f"Загружено: {len(self._radiators_df)} радиаторов, "
                f"{len(self._brackets_df)} кронштейнов"
            )

        except FileNotFoundError:
            logger.error(f"Файл не найден: {self._file_path}")
            raise
        except Exception as e:
            logger.error(f"Ошибка загрузки данных: {e}")
            raise

    def _normalize_radiators_df(self) -> None:
        """
        Нормализует DataFrame радиаторов:
        • Маппит Connection (C-боковое → K-боковое, CV-правое → VK-правое и т.д.)
        • Приводит RadiatorType к строке
        • Извлекает Height/Length из наименования
        • Генерирует нормализованное Наименование в старом формате
          ".../тип/высота/длина" (для совместимости с regex-логикой
          в power_recalculator, dimension_selector, power_selector,
          radiator_selector, pallet_calculator)
        """
        df = self._radiators_df

        # --- Очистка базовых колонок ---
        df['Артикул'] = df['Артикул'].astype(str).str.strip()
        df['Наименование'] = df['Наименование'].astype(str).str.strip()

        if 'Connection' not in df.columns:
            df['Connection'] = ''
        if 'RadiatorType' not in df.columns:
            df['RadiatorType'] = ''

        df['Вес, кг'] = pd.to_numeric(df['Вес, кг'], errors='coerce').fillna(0)
        df['Объем, м3'] = pd.to_numeric(df['Объем, м3'], errors='coerce').fillna(0)
        if 'Мощность, Вт' not in df.columns:
            df['Мощность, Вт'] = 0
        df['Мощность, Вт'] = pd.to_numeric(df['Мощность, Вт'], errors='coerce').fillna(0)

        # --- Маппинг Connection и нормализация RadiatorType ---
        df['Connection'] = df['Connection'].astype(str).str.strip().map(
            lambda x: CONNECTION_MAP.get(x, x)
        )
        df['RadiatorType'] = df['RadiatorType'].astype(str).str.strip()

        # --- Извлекаем Height/Length из наименования ---
        heights = []
        lengths = []
        normalized_names = []

        for _, row in df.iterrows():
            name = str(row['Наименование'])
            h, l = self._parse_size_from_name(name)
            heights.append(h if h is not None else 0)
            lengths.append(l if l is not None else 0)

            # Нормализованное наименование для совместимости:
            # вставляем ".../h/l" перед концом строки, если размер найден
            if h is not None and l is not None:
                rt = str(row.get('RadiatorType', '')).strip()
                # Заменяем первый попавшийся блок тип-высота-длина
                # на слэш-формат
                normalized = SIZE_PATTERN.sub(f'/{rt}/{h}/{l}', name, count=1)
                # Если по какой-то причине не заменилось — дописываем
                if normalized == name:
                    normalized = f"{name}/{rt}/{h}/{l}"
                normalized_names.append(normalized)
            else:
                normalized_names.append(name)

        df['Height'] = heights
        df['Length'] = lengths
        # Сохраняем оригинальное имя отдельно, а Наименование делаем
        # в «старом» формате с слэшами — чтобы вся существующая
        # regex-логика (power_recalculator, *_selector, pallet_calculator)
        # продолжила работать без изменений.
        df['ОригинальноеНаименование'] = df['Наименование']
        df['Наименование'] = normalized_names

        self._radiators_df = df

        logger.info(
            f"Нормализация: распознано {sum(1 for h in heights if h > 0)} "
            f"из {len(heights)} наименований"
        )

    @staticmethod
    def _parse_size_from_name(name: str) -> Tuple[Optional[int], Optional[int]]:
        """
        Извлекает высоту и длину из наименования.

        Поддерживает:
          • "... 10-300-400"  (дефисы, Мономатрица)
          • "... 10/300/400"  (слэши, старый формат)
        """
        if not name:
            return None, None

        m = SIZE_PATTERN.search(name)
        if not m:
            return None, None
        try:
            height = int(m.group(2))
            length = int(m.group(3))
        except (ValueError, IndexError):
            return None, None

        if height not in DataProvider.VALID_HEIGHTS:
            return None, None
        if length not in DataProvider.VALID_LENGTHS:
            return None, None

        return height, length

    # ==================================================================
    # ЛЕНИВАЯ ЗАГРУЗКА МЕТЕОР
    # ==================================================================

    def _load_meteor_data(self) -> None:
        """Ленивая загрузка листа 'Радиаторы Метеор' (если есть)."""
        if self._meteor_loaded:
            return

        try:
            all_sheets = pd.read_excel(self._file_path, sheet_name=None, engine='openpyxl')

            if "Радиаторы Метеор" in all_sheets:
                df = all_sheets["Радиаторы Метеор"].copy()
                df['Артикул'] = df['Артикул'].astype(str).str.strip()
                self._radiators_meteor_df = df
                logger.info(f"Загружено радиаторов Метеор: {len(df)}")
            else:
                self._radiators_meteor_df = pd.DataFrame()
                logger.info("Лист 'Радиаторы Метеор' не найден — конвертация в Метеор недоступна")

            self._meteor_loaded = True
        except Exception as e:
            logger.error(f"Ошибка загрузки данных Метеор: {e}")
            self._radiators_meteor_df = pd.DataFrame()
            self._meteor_loaded = True

    # ==================================================================
    # ПУБЛИЧНЫЕ СВОЙСТВА
    # ==================================================================

    @property
    def radiators_df(self) -> pd.DataFrame:
        return self._radiators_df.copy()

    @property
    def brackets_df(self) -> pd.DataFrame:
        return self._brackets_df.copy()

    @property
    def radiators_meteor_df(self) -> pd.DataFrame:
        self._load_meteor_data()
        if self._radiators_meteor_df is None:
            return pd.DataFrame()
        return self._radiators_meteor_df.copy()

    # ==================================================================
    # ФИЛЬТРАЦИЯ
    # ==================================================================

    def filter_radiators(self, connection: str, radiator_type: str) -> pd.DataFrame:
        """
        Фильтрует радиаторы по подключению и типу.
        """
        if self._radiators_df is None or self._radiators_df.empty:
            return pd.DataFrame()

        try:
            type_str = str(int(radiator_type))
        except (ValueError, TypeError):
            type_str = str(radiator_type).strip()

        mask = (
            (self._radiators_df['Connection'] == connection) &
            (self._radiators_df['RadiatorType'] == type_str)
        )
        return self._radiators_df[mask].copy()

    # ==================================================================
    # ПОИСК
    # ==================================================================

    def find_by_article(self, article: str) -> Optional[pd.Series]:
        """Находит радиатор по артикулу (любой формат)."""
        if self._radiators_df is None or self._radiators_df.empty:
            return None
        article_clean = str(article).strip()
        mask = self._radiators_df['Артикул'].astype(str).str.strip() == article_clean
        matches = self._radiators_df[mask]
        if not matches.empty:
            return matches.iloc[0]
        return None

    @staticmethod
    def normalize_evra_article(article: str) -> Optional[str]:
        """
        Нормализует сырую строку артикула EVRA.

        Убирает пробелы, дефисы, приводит к верхнему регистру.
        Возвращает нормализованный артикул, если он соответствует формату EVRA,
        иначе None.

        Примеры:
            ' F0Z1105005010P00 '   -> 'F0Z1105005010P00'
            'f0z-1105-0050-10P00'  -> 'F0Z1105005010P00'
            'F0W1005004011PK0'     -> 'F0W1005004011PK0'
        """
        if not article:
            return None
        cleaned = re.sub(r'[\s\-]+', '', str(article)).upper()
        if EVRA_ARTICLE_PATTERN.match(cleaned):
            return cleaned
        return None

    @staticmethod
    def is_own_article(article: str) -> bool:
        """
        Проверяет, является ли артикул «своим» (EVRA / Meteor / LaggarTT).

        Используется для определения, нужно ли подбирать аналоги или можно
        загрузить позицию напрямую по артикулу.

        Форматы:
          • EVRA:     F0Z1105005010P00 (16 символов)
          • Meteor:   77246xxxxx (10 цифр)
          • LaggarTT: 77247xxxxx (10 цифр)
        """
        if not article:
            return False
        text = str(article).strip()
        if DataProvider.normalize_evra_article(text):
            return True
        digits = re.sub(r'\D', '', text)
        return len(digits) == 10 and digits.startswith(('77246', '77247'))

    def resolve_article(self, article: str) -> Optional[pd.Series]:
        """
        Единственная точка входа для поиска радиатора по артикулу.

        Пытается три формата в порядке приоритета:
        1. EVRA (F0...P0) — прямой поиск по нормализованному артикулу.
        2. Meteor/Laggar (77246/77247) — конвертирует 77246→77247, ищет.
        3. Точное сравнение (старая логика find_by_article) — для обратной
           совместимости и кронштейнов.

        Возвращает pd.Series строки радиатора или None.
        """
        # 1. EVRA-артикул (F0Z... / F0W...)
        norm_art = self.normalize_evra_article(article)
        if norm_art:
            found = self.find_by_article(norm_art)
            if found is not None:
                return found
            logger.debug(f"EVRA артикул '{norm_art}' не найден в базе")
            return None

        # 2. Meteor/Laggar (77246/77247)
        meteor_art, _ = self.convert_meteor_to_laggar(article)
        if meteor_art:
            found = self.find_by_article(meteor_art)
            if found is not None:
                return found

        # 3. Старая логика — точное сравнение
        return self.find_by_article(article)

    def find_meteor_by_article(self, article: str) -> Optional[pd.Series]:
        """Находит радиатор Метеор по артикулу (для 77246...)."""
        article_clean = str(article).strip()
        df = self.radiators_meteor_df
        if df.empty:
            return None
        mask = df['Артикул'].astype(str).str.strip() == article_clean
        matches = df[mask]
        if not matches.empty:
            return matches.iloc[0]
        return None

    @staticmethod
    def display_name(row: pd.Series) -> str:
        """
        Возвращает наименование для отображения — «как в Мономатрице» (через дефис).

        Колонка 'Наименование' нормализуется к слэш-формату «/тип/высота/длина»
        ради regex-логики (power_recalculator, *_selector, pallet_calculator),
        поэтому для показа человеку берётся 'ОригинальноеНаименование'.
        """
        if row is None:
            return ""
        original = row.get('ОригинальноеНаименование')
        if original is not None and not pd.isna(original) and str(original).strip():
            return str(original)
        return str(row.get('Наименование', ''))

    def find_analog(
        self,
        connection: str,
        rad_type: str,
        height: int,
        length: int,
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Ищет аналог EVRA по параметрам.
        Использует служебные колонки Height/Length (без regex).
        """
        try:
            type_int = int(rad_type)
        except (ValueError, TypeError):
            return None, None

        # 12 → 21
        if type_int == 12:
            type_int = 21
            rad_type = "21"

        # Универсальные типы не имеют левого/правого исполнения
        if connection == "VK-левое" and str(type_int) in ('20', '21', '22'):
            connection = "VK-правое"

        # --- Преобразование высоты (код → мм) ---
        actual_height = height
        if height < 100:
            actual_height = height * 100
            if actual_height == 200:
                actual_height = 300
            elif actual_height == 700:
                actual_height = 600
            elif actual_height == 800:
                actual_height = 900
            elif actual_height == 1000:
                actual_height = 900

        if actual_height not in self.VALID_HEIGHTS:
            closest = min(self.VALID_HEIGHTS, key=lambda h: abs(h - actual_height))
            if abs(closest - actual_height) <= 100:
                actual_height = closest
            else:
                return None, None

        # --- Преобразование длины (код → мм) ---
        actual_length = length
        if length < 100:
            actual_length = length * 100
        if actual_length not in self.VALID_LENGTHS:
            rounded = round(actual_length / 100) * 100
            if 400 <= rounded <= 3000:
                actual_length = rounded
            else:
                return None, None

        type_str = str(type_int)

        def _search_by_connection(conn: str) -> Optional[pd.Series]:
            mask = (
                (self._radiators_df['Connection'] == conn) &
                (self._radiators_df['RadiatorType'] == type_str) &
                (self._radiators_df['Height'] == actual_height) &
                (self._radiators_df['Length'] == actual_length)
            )
            matches = self._radiators_df[mask]
            if not matches.empty:
                return matches.iloc[0]
            return None

        # Шаг 1: по указанному подключению
        row = _search_by_connection(connection)
        if row is not None:
            return str(row['Артикул']), self.display_name(row)

        # Шаг 2: fallback по парному подключению
        fallback_map = {
            "H-боковое":  "K-боковое",
            "K-боковое":  "H-боковое",
            "HV-правое":  "VK-правое",
            "VK-правое":  "HV-правое",
            "HV-левое":   "VK-левое",
            "VK-левое":   "HV-левое",
        }
        fallback_connection = fallback_map.get(connection)
        if fallback_connection:
            row = _search_by_connection(fallback_connection)
            if row is not None:
                return str(row['Артикул']), self.display_name(row)

        return None, None

    def convert_meteor_to_laggar(self, article: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Конвертирует артикул Meteor (77246...) в LaggarTT (77247...) и ищет его.
        Для артикулов нового формата (F0Z...) — возвращает (None, None).
        """
        clean = re.sub(r'\D', '', article)
        if len(clean) != 10:
            return None, None

        if clean.startswith('77246'):
            laggar_art = clean[:4] + '7' + clean[5:]
        elif clean.startswith('77247'):
            laggar_art = clean
        else:
            return None, None

        found = self.find_by_article(laggar_art)
        if found is not None:
            return str(found['Артикул']), self.display_name(found)
        return None, None

    # ==================================================================
    # КРОНШТЕЙНЫ
    # ==================================================================

    def get_brackets_list(self) -> List[dict]:
        brackets = []
        if not self._brackets_df.empty:
            for _, row in self._brackets_df.iterrows():
                name = str(row['Наименование']).strip()
                brackets.append({
                    'article': str(row['Артикул']).strip(),
                    'name': name,
                })
        return brackets

    def find_bracket_by_article(self, article: str) -> Optional[pd.Series]:
        if self._brackets_df.empty:
            return None
        mask = self._brackets_df['Артикул'].astype(str).str.strip() == str(article).strip()
        matches = self._brackets_df[mask]
        if not matches.empty:
            return matches.iloc[0]
        return None