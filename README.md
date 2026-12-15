# Русификация The Quintessential Quintuplets: Five Memories Spent With You

Предварительный выпуск исходников перевода. Здесь нет готового установщика, игровых архивов, шрифтов и сторонних утилит. Для локальной сборки нужны файлы вашей Steam-копии.

> [!IMPORTANT]
> Это неофициальный некоммерческий патч. Он не содержит файлов игры и требует легальную Steam-копию. Все права на игру и её оригинальный текст принадлежат правообладателям. Если вы правообладатель и считаете, что материал нарушает ваши права, создайте issue или свяжитесь с владельцем репозитория - материал будет рассмотрен и при необходимости удалён.

## Прогресс перевода

Подготовлено 21 556 переводов реплик, включая восемь японских строк без английского поля. Переведены вступление, обучение, основные сцены `ca01`-`ca06`, события `mv`, диалоговые поля всех 13 файлов `gr` и большая часть концовок. В `ed01_01_02` и `ed04_01_02` восстановлены восемь строк, отсутствовавших в английской дорожке. Их применение и сборка отдельных сценариев проверены, отображение в игре ещё не проверено. В `ed04_01_02` реплика о включённом микрофоне восстановлена по контексту и китайской дорожке, но сама сцена в игре ещё не проверена.

Подготовлены варианты выбора и копии в scenelist. В исходники входят сценарии, варианты выбора и каталог окинавских субтитров; визуальные правки локальной сборки и универсальный установщик в эту публикацию не входят.

**Диалоговые поля с английским текстом: 100%** - `[████████████████████]`

**20 768 / 20 768** диалоговых полей, содержащих английские буквы в оригинале, охвачены подготовленными патчами. Строки, в которых английского поля нет, в этот показатель не входят. Это ориентир по распакованным сценариям, а не процент готовности всей игры: варианты выбора, интерфейс и графика в него не входят. Шкала округлена до ближайшего деления (5%). Подробная карта ресурсов и ограничения проверки - в [аудите](TRANSLATION_AUDIT.md).

Дополнительно найдено 104 японских диалоговых поля без английского текста: восемь переведены; 78 находятся в `op_03_01_alpha`, похожем на альтернативную версию вступления, назначение которой ещё не подтверждено; 18 находятся в технических файлах `dummy` и `standlist`.

Сценарный архив распакован в 360 ресурсов; среди них 355 файлов сценариев `*.txt.scn.m.json`. Их количество не означает количество сюжетных сцен или процент готовности перевода.

## Проверка текста

Рабочий [глоссарий](GLOSSARY.md) содержит согласованные имена. Вычитка реплик и переносов продолжается. Статическая сверка не гарантирует отображение в игре.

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

Найденные расхождения японского и английского текста собраны в [отдельном документе](JAPANESE_ENGLISH_DIFFERENCES.md).

## Структура

- `translation/` - отдельные JSON-патчи перевода; индексы `scene` и `text` относятся к распакованному сценарию.
- `scripts/Apply-DialogueBlock.ps1` - применение патча к распакованному сценарию.
- `scripts/Apply-ChoiceCatalog.cjs` - применение каталога выборов к сценариям и `scenelist` в распакованной рабочей копии.
- `work/` - локальные распакованные игровые ресурсы; исключены из Git.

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
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-ca05-choices.json"
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-ca06-choices.json"
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-tu-choices.json"
node "$repo\scripts\Apply-ChoiceCatalog.cjs" $scenario "$repo\translation\goto02-gr-choices.json"
node "$repo\scripts\Apply-ConfessionChoices.cjs" $scenario
$build = "$repo\work\build-output"
New-Item -ItemType Directory -Force $build | Out-Null
Push-Location $build
& 'D:\translate\tools\FreeMote\PsBuild.exe' info-psb "$repo\work\scenario\scenario_info.psb.m.json"
Pop-Location
```

После сообщения `Done.` и проверки сборки при закрытой игре замените в `windata` архивы `scenario_info.psb.m` и `scenario_body.bin` собранными файлами. Пути к инструментам и Steam-библиотеке измените при необходимости. Частичный перевод остаётся тестовым.

## Окинавские субтитры

Каталог translation/subtitles/oki-ru.json содержит 154 подписи. Распакуйте оригинальную пару config в work/config-source с теми же параметрами FreeMote и подготовьте отдельную рабочую копию в work/config-edited. Скрипт проверит SHA-256 исходных строк и заменит только английское поле:

~~~powershell
python scripts/Apply-OkiSubtitles.py work/config-source/config work/config-edited/config
~~~

Проверка скрипта не означает, что при запуске игры автоматически выберется дорожка субтитров. Для пересборки config используйте отдельную, полностью распакованную рабочую копию; не заменяйте одну часть архива без второй.

## Восстановление оригинала

Чтобы отменить локальную тестовую установку, закройте игру и верните сохранённые файлы `scenario_info.psb.m` и `scenario_body.bin` в папку `windata`. На текущем компьютере оригиналы сохранены в `D:\translate\goto02-ru\backup\scenario-before-translation-20261129`. При отсутствии резервной копии можно проверить целостность файлов игры через Steam.
