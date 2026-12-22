# Похудело

Музей товаров из российских магазинов, у которых уменьшилась упаковка: было, стало, когда замечено и откуда это известно. Сейчас в нём 40 экспонатов

[![Реклама. SkyrimVPN, 3 дня бесплатно в Telegram. Попробовать](docs/skyrimvpn-banner.png)](https://t.me/SkyrimVPN_bot?start=pohudelo)

## [Открыть музей](https://kochurin.github.io/pohudelo/) · [Калькулятор](https://kochurin.github.io/pohudelo/kalkulyator/) · [Прислать находку](https://kochurin.github.io/pohudelo/prislat/)

![Пример карточки: шоколад «Алёнка», было 100 г, стало 75 г](docs/primer.png)

## Что внутри

- страница каждого товара с рисунком в масштабе, историей веса и источниками
- поиск, категории, калькулятор цены за 100 г, карточка для пересылки, RSS
- [CSV](https://kochurin.github.io/pohudelo/dannye/tovary.csv) и [JSON](https://kochurin.github.io/pohudelo/dannye/tovary.json) со всем каталогом
- исходные данные в `data/`, строгая проверка в `lib.py`

Рост цены за 100 г считается только там, где есть две настоящие цены. В остальных случаях сайт пишет, на сколько выросла бы цена при той же цене на полке

## Запуск

```
pip install -r requirements.txt
python build.py
python -m http.server 8805 --directory dist
```

Проверки: `python -m unittest discover -s tests` и `node --test tests/calc.test.js`

## Помочь

Нашли товар, который стал меньше, или ошибку? [Как добавить](CONTRIBUTING.md)

## Лицензии

Код: [MIT](LICENSE). Каталог: [CC BY 4.0](LICENSE-DATA). Названия и товарные знаки принадлежат их владельцам, рисунки упаковок условные

---

Реклама: [SkyrimVPN, 3 дня бесплатно в Telegram](https://t.me/SkyrimVPN_bot?start=pohudelo)
