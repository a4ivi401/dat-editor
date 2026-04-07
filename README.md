# Geosite / GeoIP Editor (GUI + CLI)

Утилита для просмотра и редактирования `geosite.dat` и `geoip.dat` (формат V2Ray/Xray).

## Возможности
- GUI на tkinter: список категорий, просмотр доменов/CIDR, добавление/удаление.
- CLI: те же операции в терминале.
- Работает офлайн, без `protoc`.
- macOS: открытие файла при перетягивании на значок приложения/Dock.

## Запуск из исходников
```bash
python3 main.py gui --file path/to/geosite.dat   # GUI
python3 main.py cli geosite.dat list             # CLI
```

## Сборка
См. подробности в [README_BUILD.md](README_BUILD.md). Кратко:
```bash
python3 -m pip install -r requirements-build.txt
python3 build.py gui --mac-app --icon assets/icon.icns   # macOS .app (иконка опциональна)
python3 build.py cli --onefile                           # CLI бинарник
```
Результат в `dist/`:
- `geodat-gui.app` (macOS) или `geodat-gui(.exe)` — GUI.
- `geodat-cli(.exe)` — CLI.

## Drag & Drop (macOS)
- Если приложение уже запущено: перетащи dat‑файл на иконку в Dock или в Finder — окно откроет этот файл.
- Если приложение закрыто: то же действие запустит его с выбранным файлом.

## Структура
- `app/models.py` — датаклассы.
- `app/parser.py` — mini‑protobuf reader/writer.
- `app/storage.py` — выбор парсера, сохранение.
- `app/ui.py` — GUI.
- `app/cli.py` — CLI.
- `build.py` — сборка (PyInstaller).
- `entry_gui.py` / `entry_cli.py` — точки входа для PyInstaller.

## Типичные команды CLI
```bash
geodat-cli geosite.dat list
geodat-cli geosite.dat show google
geodat-cli geosite.dat add-domain google fonts.gstatic.com --domain-type=full --attr ads
geodat-cli geoip.dat add-cidr cn 1.2.3.0/24
```
