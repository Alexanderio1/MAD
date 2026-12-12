# Набор verre

В [verre.csv](verre.csv) сохранена без изменений CSV-версия **French Medieval Glass Composition** из коллекции [Rdatasets](https://github.com/vincentarelbundock/Rdatasets/blob/master/csv/folio/verre.csv). В ней 398 записей, 17 полей набора и дополнительный номер строки `rownames`. Номер нужен для воспроизводимого сопоставления записей. Сочетание Site и Sample не всегда уникально.

- Публикация J. Barrera, B. Velde (1989). *A study of French medieval glass composition*. Archéologie médiévale 19, 81–130. [DOI 10.3406/arcme.1989.953](https://doi.org/10.3406/arcme.1989.953).
- Набор [verre из пакета folio](https://github.com/cran/folio/blob/master/man/verre.Rd) подготовлен для изучения количественных методов в археологии. Автор пакета — Nicolas Frerebeau. [Описание и лицензия пакета](https://github.com/cran/folio/blob/master/DESCRIPTION) — GNU GPL версии 3 или более поздней. [Текст GPL v3](COPYING) приложен к данным.
- [Прямая ссылка на CSV](https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/folio/verre.csv). SHA-256 сохранённого файла равна `a6bec59e2845a2ee65d66821d6cc34feeebb73e1c951d1c5aae1c3eaafaeeec7`.

| Поля | Смысл |
| --- | --- |
| Site, Sample, Reference | Место находки, код образца, справочный код |
| Type, Tint | Тип сосуда и окраска |
| Age, Periode | Датировка и укрупнённый исторический период |
| Na2O, CaO, K2O, MgO, Al2O3, SiO2 | Массовое содержание компонентов в процентах, положительные и полные столбцы |
| P2O5, FeO, MnO, Cl | Другие компоненты в процентах, есть нули или пропуски |

Задача — кластеризация по составу. Во внешнее сопоставление попадают только однозначные коды Periode от I до IV. Строки с I? и II-III? участвуют в самой кластеризации наравне с остальными.
