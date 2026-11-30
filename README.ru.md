[English](README.md) | **Русский**

# Конфиг ZMK для Sofle Choc (AliExpress/PandaKB)

Конфигурация [ZMK Firmware](https://zmk.dev/) для сплит-клавиатуры **Sofle Choc**.

**Kit:** Sofle Choc  
**Контроллер:** SuperMini nRF52840

## Оборудование

- Энкодер EC11 (low profile) — левая половина
- Дисплей OLED 128x32 — обе половины
- Светодиоды (LED)
- Аккумулятор
- Тачпад TPS43 — правая половина
- Донгл: третья SuperMini nRF52840, подключена по USB к хосту (центральное устройство)

## Сборка прошивки

Собираются четыре прошивки: `sofle_mod_left`, `sofle_mod_right`, `sofle_dongle` и `settings_reset`.
Клавиатура работает только с донглом; после смены прошивки `settings_reset` нужно прошить на все
три платы.

Прошивку можно собрать автоматически через **GitHub Actions** в этом репозитории. Готовые файлы `.uf2` будут доступны в запусках [Actions](https://github.com/IronWolf65/zmk-sofle-config/actions) или в директории `output/` после успешной сборки.

## Локальная сборка

Для локальной сборки используется [zmk-docker-build](https://github.com/IronWolf65/zmk-docker-build).  
Выполните `make build`

## Полезные ссылки

- [Документация ZMK](https://zmk.dev/docs)
- [Руководство по раскладкам ZMK](https://zmk.dev/docs/keymaps)
