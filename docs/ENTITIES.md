# Сущности интеграции

Таблица сгенерирована из `custom_components/vitocom_dap/dap/points.py`
(`python3 tools/gen_entity_docs.py`). Всего точек: **95**.

Адрес — адрес точки данных VScotHO1 в шине LON (hex). «Запись» — можно ли
менять значение из Home Assistant.

## Сенсоры (только чтение) — 72

| Ключ | Название (RU) | Name (EN) | Адрес | Байт | Ед. | Запись |
|---|---|---|---|---:|---|---|
| `boiler_temp` | Температура котла | Boiler temperature | `0x0810` | 2 | °C | нет |
| `boiler_setpoint` | Заданная температура котла | Effective boiler setpoint | `0x555A` | 2 | °C | нет |
| `flow_temp_m1` | Подача — Контур 1 | Flow temperature — circuit 1 | `0x2900` | 2 | °C | нет |
| `flow_temp_m2` | Подача — Контур 2 | Flow temperature — circuit 2 | `0x3900` | 2 | °C | нет |
| `dhw_temp` | Температура ГВС | DHW temperature | `0x0812` | 2 | °C | нет |
| `dhw_setpoint_actual` | Текущая цель ГВС | Effective DHW setpoint | `0x6500` | 2 | °C | нет |
| `outside_temp` | Температура на улице | Outdoor temperature | `0x5525` | 2 | °C | нет |
| `outside_temp_mix` | Усреднённая температура на улице | Outdoor temperature (mixed) | `0x5527` | 2 | °C | нет |
| `exhaust_temp` | Температура дымовых газов | Flue gas temperature | `0x0816` | 2 | °C | нет |
| `room_temp_m2` | Температура в помещении — Контур 2 | Room temperature — circuit 2 | `0x0898` | 2 | °C | нет |
| `room_temp_m1` | Датчик помещения — Контур 1 (не подкл.) | Room sensor — circuit 1 (not connected) | `0x0896` | 2 | °C | нет |
| `supply_temp` | Общая подача VTS (не подкл.) | Common flow sensor (not connected) | `0x081A` | 2 | °C | нет |
| `storage_temp` | Датчик бойлера 2 (не подкл.) | Storage tank sensor 2 (not connected) | `0x0814` | 2 | °C | нет |
| `hydraulic_switch` | Гидрострелка (не подкл.) | Hydraulic separator (not connected) | `0x080C` | 2 | °C | нет |
| `flow_setpoint_m1` | Цель подачи — Контур 1 | Flow setpoint — circuit 1 | `0x2544` | 2 | °C | нет |
| `flow_setpoint_m2` | Цель подачи — Контур 2 | Flow setpoint — circuit 2 | `0x3544` | 2 | °C | нет |
| `burner_flame` | Пламя горелки | Burner flame | `0x55DD` | 1 |  | нет |
| `burner_modulation` | Мощность горелки | Burner modulation | `0xA305` | 2 | % | нет |
| `burner_lock` | Блокировка горелки | Burner lockout | `0x55D3` | 9 |  | нет |
| `burner_flame_gwg` | Горелка (блок состояния) | Burner state block | `0x55D3` | 9 |  | нет |
| `internal_pump_pct` | Внутренний насос котла | Internal boiler pump | `0x5731` | 1 | % | нет |
| `pump_state_m1` | Насос — Контур 1 | Pump — circuit 1 | `0x2906` | 1 |  | нет |
| `pump_state_m2` | Насос — Контур 2 | Pump — circuit 2 | `0x3906` | 1 |  | нет |
| `dhw_status` | Статус нагрева ГВС | DHW charging status | `0x650A` | 1 |  | нет |
| `dhw_charge_pump` | Насос загрузки бойлера | DHW charging pump | `0x6513` | 1 |  | нет |
| `circulation_pump` | Насос рециркуляции ГВС | DHW circulation pump | `0x6515` | 1 |  | нет |
| `valve_state` | Трёхходовой клапан | Three-way valve | `0x0A10` | 1 |  | нет |
| `active_fault_code` | Текущая неисправность | Active fault | `0xA132` | 29 |  | нет |
| `relay_fault` | Реле общей неисправности | Common fault relay | `0xA152` | 2 |  | нет |
| `boiler_status` | Статус котла | Boiler status | — | 0 |  | нет |
| `mode_m1` | Текущий режим — Контур 1 | Current mode — circuit 1 | `0x2500` | 22 |  | нет |
| `vt_setpoint_m1` | Расчётная подача — Контур 1 | Calculated flow setpoint — circuit 1 | `0x2500` | 22 | °C | нет |
| `ww_release_m1` | Разрешение ГВС — Контур 1 | DHW release — circuit 1 | `0x2500` | 22 |  | нет |
| `pump_cmd_m1` | Команда насосу — Контур 1 | Pump command — circuit 1 | `0x2500` | 22 |  | нет |
| `room_setpoint_act_m1` | Актуальная цель комнаты — Контур 1 | Active room setpoint — circuit 1 | `0x2500` | 22 | °C | нет |
| `frost_m1` | Защита от замерзания — Контур 1 | Frost protection — circuit 1 | `0x2500` | 22 |  | нет |
| `mode_m2` | Текущий режим — Контур 2 | Current mode — circuit 2 | `0x3500` | 22 |  | нет |
| `vt_setpoint_m2` | Расчётная подача — Контур 2 | Calculated flow setpoint — circuit 2 | `0x3500` | 22 | °C | нет |
| `ww_release_m2` | Разрешение ГВС — Контур 2 | DHW release — circuit 2 | `0x3500` | 22 |  | нет |
| `pump_cmd_m2` | Команда насосу — Контур 2 | Pump command — circuit 2 | `0x3500` | 22 |  | нет |
| `room_setpoint_act_m2` | Актуальная цель комнаты — Контур 2 | Active room setpoint — circuit 2 | `0x3500` | 22 | °C | нет |
| `frost_m2` | Защита от замерзания — Контур 2 | Frost protection — circuit 2 | `0x3500` | 22 |  | нет |
| `holiday_active_m1` | Отпуск активен — Контур 1 | Holiday active — circuit 1 | `0x2535` | 1 |  | нет |
| `holiday_active_m2` | Отпуск активен — Контур 2 | Holiday active — circuit 2 | `0x3535` | 1 |  | нет |
| `burner_hours` | Моточасы горелки | Burner hours | `0x0886` | 4 | h | нет |
| `burner_starts` | Количество пусков горелки | Burner starts | `0x088A` | 4 |  | нет |
| `burner_hours_service` | Моточасы горелки (сервис) | Burner hours (service) | `0x08A7` | 4 | h | нет |
| `internal_pump_rpm` | Обороты внутреннего насоса | Internal pump speed | `0x7660` | 2 | % | нет |
| `ext_flow_setpoint` | Внешняя уставка подачи | External flow setpoint | `0x779B` | 1 | °C | нет |
| `boiler_clock` | Часы котла | Boiler clock | `0x088E` | 8 |  | нет |
| `error_history_1` | История ошибок · запись 1 | Error history slot 1 | `0x7590` | 9 |  | нет |
| `error_history_2` | История ошибок · запись 2 | Error history slot 2 | `0x7599` | 9 |  | нет |
| `error_history_3` | История ошибок · запись 3 | Error history slot 3 | `0x75A2` | 9 |  | нет |
| `error_history_4` | История ошибок · запись 4 | Error history slot 4 | `0x75AB` | 9 |  | нет |
| `error_history_5` | История ошибок · запись 5 | Error history slot 5 | `0x75B4` | 9 |  | нет |
| `error_history_6` | История ошибок · запись 6 | Error history slot 6 | `0x75BD` | 9 |  | нет |
| `error_history_7` | История ошибок · запись 7 | Error history slot 7 | `0x75C6` | 9 |  | нет |
| `error_history_8` | История ошибок · запись 8 | Error history slot 8 | `0x75CF` | 9 |  | нет |
| `error_history_9` | История ошибок · запись 9 | Error history slot 9 | `0x75D8` | 9 |  | нет |
| `error_history_10` | История ошибок · запись 10 | Error history slot 10 | `0x75E1` | 9 |  | нет |
| `error_history_11` | История ошибок · запись 11 | Error history slot 11 | `0x75EA` | 9 |  | нет |
| `error_history_12` | История ошибок · запись 12 | Error history slot 12 | `0x75F3` | 9 |  | нет |
| `error_history_13` | История ошибок · запись 13 | Error history slot 13 | `0x75FC` | 9 |  | нет |
| `error_history_14` | История ошибок · запись 14 | Error history slot 14 | `0x7605` | 9 |  | нет |
| `error_history_15` | История ошибок · запись 15 | Error history slot 15 | `0x760E` | 9 |  | нет |
| `error_history_16` | История ошибок · запись 16 | Error history slot 16 | `0x7617` | 9 |  | нет |
| `error_history_17` | История ошибок · запись 17 | Error history slot 17 | `0x7620` | 9 |  | нет |
| `error_history_18` | История ошибок · запись 18 | Error history slot 18 | `0x7629` | 9 |  | нет |
| `error_history_19` | История ошибок · запись 19 | Error history slot 19 | `0x7632` | 9 |  | нет |
| `error_history_20` | История ошибок · запись 20 | Error history slot 20 | `0x763B` | 9 |  | нет |
| `error_count` | Ошибок в истории | Errors in history | — | 0 |  | нет |
| `error_last` | Последняя ошибка в истории | Last error in history | — | 0 |  | нет |

## Бинарные сенсоры — 1

| Ключ | Название (RU) | Name (EN) | Адрес | Байт | Ед. | Запись |
|---|---|---|---|---:|---|---|
| `boiler_fault` | Авария котла | Boiler fault | — | 0 |  | да |

## Числовые уставки (чтение и запись) — 12

| Ключ | Название (RU) | Name (EN) | Адрес | Байт | Ед. | Запись |
|---|---|---|---|---:|---|---|
| `room_setpoint_m1` | Желаемая темп. — Контур 1 | Setpoint temperature — circuit 1 | `0x2306` | 1 | °C | да |
| `room_setpoint_m2` | Желаемая темп. — Контур 2 | Setpoint temperature — circuit 2 | `0x3306` | 1 | °C | да |
| `room_setpoint_red_m1` | Экономная темп. — Контур 1 | Reduced temperature — circuit 1 | `0x2307` | 1 | °C | да |
| `room_setpoint_red_m2` | Экономная темп. — Контур 2 | Reduced temperature — circuit 2 | `0x3307` | 1 | °C | да |
| `party_setpoint_m1` | Темп. вечеринки — Контур 1 | Party temperature — circuit 1 | `0x2308` | 1 | °C | да |
| `party_setpoint_m2` | Темп. вечеринки — Контур 2 | Party temperature — circuit 2 | `0x3308` | 1 | °C | да |
| `dhw_setpoint` | Желаемая темп. ГВС | DHW setpoint | `0x6300` | 1 | °C | да |
| `max_boiler_temp` | Макс. температура котла | Max boiler temperature | `0x5706` | 1 | °C | да |
| `heating_curve_slope_m1` | Наклон кривой — Контур 1 | Heating curve slope — circuit 1 | `0x27D3` | 1 |  | да |
| `heating_curve_slope_m2` | Наклон кривой — Контур 2 | Heating curve slope — circuit 2 | `0x37D3` | 1 |  | да |
| `heating_curve_level_m1` | Смещение кривой — Контур 1 | Heating curve shift — circuit 1 | `0x27D4` | 1 | K | да |
| `heating_curve_level_m2` | Смещение кривой — Контур 2 | Heating curve shift — circuit 2 | `0x37D4` | 1 | K | да |

## Перечисления / режимы (чтение и запись) — 6

| Ключ | Название (RU) | Name (EN) | Адрес | Байт | Ед. | Запись |
|---|---|---|---|---:|---|---|
| `betriebsart_m1` | Режим работы — Контур 1 | Operating mode — circuit 1 | `0x2323` | 1 |  | да |
| `betriebsart_m2` | Режим работы — Контур 2 | Operating mode — circuit 2 | `0x3323` | 1 |  | да |
| `spar_m1` | Экономный режим — Контур 1 | Economy mode — circuit 1 | `0x2302` | 1 |  | да |
| `spar_m2` | Экономный режим — Контур 2 | Economy mode — circuit 2 | `0x3302` | 1 |  | да |
| `party_m1` | Режим вечеринки — Контур 1 | Party mode — circuit 1 | `0x2303` | 1 |  | да |
| `party_m2` | Режим вечеринки — Контур 2 | Party mode — circuit 2 | `0x3303` | 1 |  | да |

## Даты (чтение и запись) — 4

| Ключ | Название (RU) | Name (EN) | Адрес | Байт | Ед. | Запись |
|---|---|---|---|---:|---|---|
| `holiday_begin_m1` | Начало отпуска — Контур 1 | Holiday start — circuit 1 | `0x2309` | 8 |  | да |
| `holiday_end_m1` | Конец отпуска — Контур 1 | Holiday end — circuit 1 | `0x2311` | 8 |  | да |
| `holiday_begin_m2` | Начало отпуска — Контур 2 | Holiday start — circuit 2 | `0x3309` | 8 |  | да |
| `holiday_end_m2` | Конец отпуска — Контур 2 | Holiday end — circuit 2 | `0x3311` | 8 |  | да |

