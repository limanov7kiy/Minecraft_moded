# packwiz-installer для клиентов (убирает ошибку 403 от api.github.com)

`packwiz-installer-bootstrap` при каждом запуске игры по умолчанию спрашивает у
`https://api.github.com/repos/comp500/packwiz-installer/releases/latest`, какая версия установщика последняя.
У неавторизованных запросов к GitHub API лимит 60 в час **с одного IP** — игроки за одним адресом
(общежитие, NAT) или частыми перезапусками его исчерпывают, и bootstrap падает с
«Server returned HTTP response code: 403» (R: скриншот владельца 22.12).

## Решение

- `packwiz-installer.jar` (v0.5.14, последняя на момент) закреплён в этом каталоге и раздаётся
  через raw.githubusercontent (без лимитов API).
- `packwiz-installer-update.json` — тот же JSON, что отдаёт GitHub API для релиза, но наш:
  загрузчик умеет читать такой формат, если передать его флагом `--bootstrap-update-url`
  (сверено по исходникам `packwiz/packwiz-installer-bootstrap`, Bootstrap.java: `tag_name`,
  `assets[].name/browser_download_url/url`; версия сверяется с `Implementation-Version` локального jar).
- Прекоманд запуска клиента (Prism → экземпляр → Настройки → Custom commands → Pre-launch command):

```
"$INST_JAVA" -jar packwiz-installer-bootstrap.jar --bootstrap-update-url https://raw.githubusercontent.com/limanov7kiy/Minecraft_moded/refs/heads/claude/affectionate-davinci-4gddoh/installer/packwiz-installer-update.json https://raw.githubusercontent.com/limanov7kiy/Minecraft_moded/refs/heads/claude/affectionate-davinci-4gddoh/pack/pack.toml
```

Кэш установщика по-прежнему в `minecraft/packwiz-installer.jar`; при смене `tag_name` в JSON
загрузчик сам скачает новую версию с raw.githubusercontent. Запросов к api.github.com больше нет.

## Проверка

- sha256 закреплённого jar совпадает с кешем игроков и с релизом (c9f64690…5598).
- Загрузчик, раздаваемый игрокам, содержит все нужные флаги (проверено по строкам классов).
- Живой тест в пустой папке: без кеша bootstrap скачивает jar с raw.githubusercontent и запускает
  установщик; с кешем v0.5.14 — «Already up to date!» (D:/mm-scratch/bootstrap-test*.out).

## Обновление установщика

Положить новый `packwiz-installer.jar` сюда, записать его версию в `tag_name` и `name` JSON,
проверить sha256. Игроки получат обновление при следующем запуске.
