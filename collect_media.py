# -*- coding: utf-8 -*-
"""
Скрипт для автоматического сбора только нужных фото и видео (93 файла)
из архива Facebook для сайта azerbaijancenter.kz.
"""
import re
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def find_html_with_media():
    """Ищет HTML-файл в папке, внутри которого есть ссылки на media/."""
    candidates = []
    for name in ("azerbaijancenter_index.html", "index.html"):
        p = BASE_DIR / name
        if p.exists():
            candidates.append(p)
    for p in sorted(BASE_DIR.glob("*.html")):
        if p not in candidates:
            candidates.append(p)

    for p in candidates:
        text = p.read_text(encoding="utf-8", errors="ignore")
        paths = sorted(set(re.findall(r'media/[A-Za-z0-9_./-]+', text)))
        if paths:
            return p, paths

    return (candidates[0] if candidates else None), []


def pick_fb_folder():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        folder = filedialog.askdirectory(
            title="Выберите распакованную папку архива Facebook (или папку media внутри неё)"
        )
        root.destroy()
        if folder:
            return Path(folder)
    except Exception:
        pass

    print("Вставьте путь к распакованной папке архива Facebook (или к папке media) и нажмите Enter:")
    raw = input("> ").strip().strip('"').strip("'")
    return Path(raw) if raw else None


def resolve_media_root(selected: Path):
    """Находит папку media независимо от того, выбрал ли пользователь корень архива, posts или саму media."""
    candidates = [
        selected,
        selected / "media",
        selected / "posts" / "media",
        selected / "your_facebook_activity" / "posts" / "media",
    ]
    for c in candidates:
        if (c / "Foto_213298268752099").exists() or (c / "videos").exists():
            return c
    for p in selected.rglob("Foto_213298268752099"):
        if p.is_dir():
            return p.parent
    return selected


def main():
    html_file, rel_paths = find_html_with_media()
    if not html_file:
        print("Ошибка: рядом со скриптом не найден ни один .html файл.")
        print("Положите collect_media.py в папку с новым файлом azerbaijancenter_index.html и запустите снова.")
        input("\nНажмите Enter, чтобы закрыть...")
        sys.exit(1)

    print(f"Файл сайта: {html_file.name}")

    if not rel_paths:
        print("В HTML-файлах этой папки не найдено ссылок на папку media/.")
        print("Проверьте, что в эту папку скопирован именно НОВЫЙ файл azerbaijancenter_index.html.")
        input("\nНажмите Enter, чтобы закрыть...")
        return

    print(f"Нужно найти и скопировать файлов: {len(rel_paths)}")
    print("Сейчас откроется окно — выберите распакованную папку архива Facebook...")

    selected = pick_fb_folder()
    if not selected or not selected.exists():
        print("Папка не выбрана. Операция отменена.")
        input("\nНажмите Enter, чтобы закрыть...")
        return

    fb_media_dir = resolve_media_root(selected)
    print(f"Источник медиафайлов: {fb_media_dir}\n")

    copied = 0
    total_bytes = 0
    large_files = []
    missing = []

    for rel in rel_paths:
        sub = rel[len("media/"):]
        src = fb_media_dir / sub
        dst = BASE_DIR / rel

        if not src.exists():
            matches = list(fb_media_dir.rglob(Path(sub).name))
            if matches:
                src = matches[0]

        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            size = dst.stat().st_size
            total_bytes += size
            copied += 1
            if size > 95 * 1024 * 1024:
                large_files.append((rel, size / (1024 * 1024)))
        else:
            missing.append(rel)

    total_mb = total_bytes / (1024 * 1024)
    print("=" * 55)
    print(f"ГОТОВО! Скопировано файлов: {copied} из {len(rel_paths)}")
    print(f"Общий размер чистой папки media/: {total_mb:.1f} МБ")
    print(f"Папка сохранена здесь: {BASE_DIR / 'media'}")

    if large_files:
        print("\nВНИМАНИЕ (лимит GitHub 100 МБ на 1 файл):")
        for rel, mb in large_files:
            print(f"  - {rel}: {mb:.1f} МБ (нужно сжать или загрузить на YouTube)")

    if missing:
        print(f"\nНе найдено файлов ({len(missing)}):")
        for m in missing[:15]:
            print(f"  - {m}")
        if len(missing) > 15:
            print(f"  ... и ещё {len(missing) - 15}")

    print("=" * 55)
    input("\nНажмите Enter, чтобы закрыть окно...")


if __name__ == "__main__":
    main()
