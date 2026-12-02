# Русификация The Quintessential Quintuplets: Five Memories Spent With You

Здесь находятся JSON-патчи перевода. Файлы игры, её архивы, резервные копии и сторонние утилиты в репозиторий не входят.

> [!IMPORTANT]
> Это неофициальный некоммерческий патч. Он не содержит файлов игры и требует легальную Steam-копию. Все права на игру и её оригинальный текст принадлежат правообладателям. Если вы правообладатель и считаете, что материал нарушает ваши права, создайте issue или свяжитесь с владельцем репозитория — материал будет рассмотрен и при необходимости удалён.

## Прогресс перевода

Подготовлен перевод 13 441 реплики: вступления (`op_01_01`, `op_02_01`–`op_02_05`, `op_03_01`), обучения `tu_01`, всех диалоговых полей 46 файлов `ca01`, 47 файлов `ca02`, 49 файлов `ca03` и 44 файлов `ca04`, включая события `mv`, а также сцен `ca05_01`–`ca05_19`. Для `ca01` подготовлены 108 вариантов выбора и 22 реплики перед выбором, для `ca02` — 98 вариантов и 23 реплики, для `ca03` — 87 вариантов и 16 реплик, для `ca04` — 105 вариантов и 23 реплики; переведены и копии вариантов в `scenelist`. Для обучения подготовлены вопрос и варианты ответа. Установленная тестовая сборка содержит 13 441 реплику и выборы первых четырёх глав; варианты выбора в `ca05` ещё требуют перевода. Архивы сборки проверены повторной распаковкой. Остальные диалоги и варианты выбора, интерфейс и графика ещё требуют перевода; отображение новой сборки в игре не проверено.

**Переведённые диалоговые поля: 62,41%** — `[████████████░░░░░░░░]`

**12 961 / 20 768** диалоговых полей, содержащих английские буквы в оригинале, охвачены подготовленными патчами. Это ориентир по распакованным сценариям, а не процент готовности всей игры: варианты выбора, интерфейс и графика в него не входят. Шкала округлена до ближайшего деления (5%). Подробная карта ресурсов и ограничения проверки — в [аудите](TRANSLATION_AUDIT.md).

Сценарный архив распакован в 360 ресурсов; среди них 355 файлов сценариев `*.txt.scn.m.json`. Их количество не означает количество сюжетных сцен или процент готовности перевода.

## Подготовка

Нужны Steam-версия игры и [FreeMote Toolkit](https://github.com/UlyssesWu/FreeMote/releases). Распакуйте инструменты, например, в `D:\translate\tools\FreeMote`. Папка игры обычно находится в `<SteamLibrary>\steamapps\common\goto02\windata`.

Распаковка для исследования (пути можно изменить):

```powershell
$tool = 'D:\translate\tools\FreeMote\PsbDecompile.exe'
$game = 'W:\SteamLibrary\steamapps\common\goto02\windata'
$work = 'D:\translate\goto02-ru\work\scenario'
& $tool info-psb -k 523aad2de7132 -l 131 "$game\scenario_info.psb.m" -o $work -a
```

Ключ и параметры проверены распаковкой сценарного архива; английские реплики доступны в полученных JSON. Перед изменением распакованных файлов сохраните чистую копию.

## Структура

- `translation/` — отдельные JSON-патчи перевода; индексы `scene` и `text` относятся к распакованному сценарию.
- `scripts/Apply-DialogueBlock.ps1` — применение патча к распакованному сценарию.
- `scripts/Apply-ChoiceCatalog.cjs` — применение каталога выборов к сценариям и `scenelist` в распакованной рабочей копии.
- `work/` — локальные распакованные игровые ресурсы; исключены из Git.

## Применение и сборка

Применяйте патчи к отдельной свежераспакованной копии, сохранив оригинальные архивы игры. После команды распаковки выше:

```powershell
$repo = 'D:\translate\goto02-ru'
$scenario = "$repo\work\scenario\scenario"
& "$repo\scripts\Apply-AllDialogues.ps1" -ScenarioRoot $scenario
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-ca02-choices.json"
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-ca03-choices.json"
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-ca04-choices.json"
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-tu-choices.json"
$build = "$repo\work\build-output"
New-Item -ItemType Directory -Force $build | Out-Null
Push-Location $build
& 'D:\translate\tools\FreeMote\PsBuild.exe' info-psb "$repo\work\scenario\scenario_info.psb.m.json"
Pop-Location
```

После сообщения `Done.` и проверки сборки при закрытой игре замените в `windata` архивы `scenario_info.psb.m` и `scenario_body.bin` собранными файлами. Пути к инструментам и Steam-библиотеке измените при необходимости. Частичный перевод остаётся тестовым.

## Восстановление оригинала

Чтобы отменить локальную тестовую установку, закройте игру и верните сохранённые файлы `scenario_info.psb.m` и `scenario_body.bin` в папку `windata`. На текущем компьютере оригиналы сохранены в `D:\translate\goto02-ru\backup\scenario-before-translation-20261129`. При отсутствии резервной копии можно проверить целостность файлов игры через Steam.
