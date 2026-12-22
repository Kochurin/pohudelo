# Похудело

Статический сайт-музей товаров, у которых уменьшилась упаковка. Репозиторий `Kochurin/pohudelo`, сайт https://kochurin.github.io/pohudelo/

## Решения
- Данные: `data/tovary.yaml` и `data/istochniki.yaml`. Источник открывается и читается до добавления. Сомнительное не берём
- Не берём параллельные фасовки и новые линейки. Цены только настоящие, парой
- Тон фактический, без оценочных слов (проверка не пропустит)
- Без сторонних фото и логотипов: упаковки рисуются (`build.py: figure`)
- Реклама SkyrimVPN выключается настройкой `reklama` в `config.yaml`, факты только из главного файла о SkyrimVPN в рабочей папке владельца
- `zapusk/` не публикуется

## Запуск и проверка
- `python build.py` собирает `dist/`, локально порт 8805
- `python -m unittest discover -s tests` и `node --test tests/calc.test.js`
- Выкладка: push в `main`, GitHub Actions. По понедельникам пересобирается сама
- Новый товар: поправить число экспонатов в README

## Скиллы проекта
- Новые страницы и разделы под поиск: `programmatic-seo`, `schema`, `seo-audit`
- Интерфейс: `ui-ux-pro-max`, `ui-styling`
- Русский текст: `humanizer-ru`
- Продвижение: `public-relations`, `social`
