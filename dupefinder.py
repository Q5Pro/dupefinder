"""
Dupefinder
===========
Belirtilen klasör(ler)deki yinelenen (duplicate) dosyaları içerik
hash'ine (SHA-256) göre bulur. Dosya adı farklı olsa bile içerik aynıysa
yinelenen olarak tespit eder. İsteğe bağlı olarak yinelenenleri silebilir
veya bir klasöre taşıyabilir.

Kullanım:
    python dupefinder.py /yol/klasor                  # Sadece raporla
    python dupefinder.py /yol/klasor --delete          # En eskisini tut, gerisini sil
    python dupefinder.py /yol/klasor --move /yol/cikis # Kopyaları başka klasöre taşı
    python dupefinder.py /yol/a /yol/b --recursive     # Birden fazla klasör, alt klasörler dahil
    python dupefinder.py /yol/klasor --min-size 1024   # 1KB'den küçük dosyaları atla
"""

import argparse
import hashlib
import os
import shutil
import sys
from collections import defaultdict

CHUNK_SIZE = 65536  # 64 KB parçalar halinde okuma (büyük dosyalar için bellek dostu)


def file_hash(path: str) -> str:
    """Bir dosyanın SHA-256 hash'ini hesaplar."""
    sha256 = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
                sha256.update(chunk)
    except (PermissionError, OSError) as e:
        return None
    return sha256.hexdigest()


def collect_files(roots: list, recursive: bool, min_size: int):
    """Verilen klasörlerdeki uygun dosyaların yollarını toplar."""
    files = []
    for root in roots:
        if not os.path.isdir(root):
            print(f"Uyarı: '{root}' bir klasör değil, atlanıyor.")
            continue

        if recursive:
            for dirpath, _, filenames in os.walk(root):
                for name in filenames:
                    full_path = os.path.join(dirpath, name)
                    if os.path.isfile(full_path) and os.path.getsize(full_path) >= min_size:
                        files.append(full_path)
        else:
            for name in os.listdir(root):
                full_path = os.path.join(root, name)
                if os.path.isfile(full_path) and os.path.getsize(full_path) >= min_size:
                    files.append(full_path)
    return files


def find_duplicates(files: list) -> dict:
    """Önce dosya boyutuna göre gruplayıp (hızlı ön-eleme), sonra aynı
    boyuttaki dosyalar için hash hesaplayarak gerçek yinelenenleri bulur."""
    size_groups = defaultdict(list)
    for path in files:
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        size_groups[size].append(path)

    # Sadece aynı boyutta birden fazla dosya olan gruplar hash'lenmeye değer
    candidates = [paths for paths in size_groups.values() if len(paths) > 1]

    hash_groups = defaultdict(list)
    total_candidates = sum(len(c) for c in candidates)
    processed = 0

    for group in candidates:
        for path in group:
            processed += 1
            sys.stdout.write(f"\rHash hesaplanıyor: {processed}/{total_candidates}")
            sys.stdout.flush()
            h = file_hash(path)
            if h:
                hash_groups[h].append(path)

    if total_candidates:
        print()  # İlerleme satırını sonlandır

    return {h: paths for h, paths in hash_groups.items() if len(paths) > 1}


def format_size(num_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} PB"


def report(duplicates: dict):
    if not duplicates:
        print("\nYinelenen dosya bulunamadı.")
        return

    total_wasted = 0
    group_num = 0

    for file_hash_val, paths in duplicates.items():
        group_num += 1
        size = os.path.getsize(paths[0])
        wasted = size * (len(paths) - 1)
        total_wasted += wasted

        print(f"\nGrup {group_num} — {len(paths)} kopya, her biri {format_size(size)} ({file_hash_val[:12]}...)")
        for i, path in enumerate(paths):
            marker = "✓ (tutulacak)" if i == 0 else "  "
            print(f"  {marker} {path}")

    print(f"\n{'=' * 60}")
    print(f"Toplam {group_num} grup yinelenen dosya bulundu.")
    print(f"Tasarruf edilebilecek alan: {format_size(total_wasted)}")


def delete_duplicates(duplicates: dict, dry_run: bool = False):
    """Her grupta ilk dosyayı (en eski/ilk bulunan) tutar, gerisini siler."""
    deleted_count = 0
    freed_space = 0

    for paths in duplicates.values():
        # İlk dosyayı koru, gerisini sil
        keep, *rest = sorted(paths, key=lambda p: os.path.getmtime(p))
        for path in rest:
            size = os.path.getsize(path)
            if dry_run:
                print(f"[KURU ÇALIŞTIRMA] Silinecek: {path}")
            else:
                try:
                    os.remove(path)
                    print(f"Silindi: {path}")
                    deleted_count += 1
                    freed_space += size
                except OSError as e:
                    print(f"Hata: {path} silinemedi ({e})")

    if not dry_run:
        print(f"\n{deleted_count} dosya silindi, {format_size(freed_space)} alan boşaltıldı.")


def move_duplicates(duplicates: dict, destination: str):
    """Her gruptaki ilk dosya hariç kalanları belirtilen klasöre taşır."""
    os.makedirs(destination, exist_ok=True)
    moved_count = 0

    for paths in duplicates.values():
        keep, *rest = sorted(paths, key=lambda p: os.path.getmtime(p))
        for path in rest:
            base_name = os.path.basename(path)
            target = os.path.join(destination, base_name)

            # Hedefte aynı isim varsa numara ekleyerek çakışmayı önle
            counter = 1
            while os.path.exists(target):
                name, ext = os.path.splitext(base_name)
                target = os.path.join(destination, f"{name}_{counter}{ext}")
                counter += 1

            shutil.move(path, target)
            print(f"Taşındı: {path} -> {target}")
            moved_count += 1

    print(f"\n{moved_count} dosya '{destination}' klasörüne taşındı.")


def main():
    parser = argparse.ArgumentParser(description="İçerik hash'ine göre yinelenen dosyaları bulur")
    parser.add_argument("paths", nargs="+", help="Taranacak klasör(ler)")
    parser.add_argument("--recursive", "-r", action="store_true", help="Alt klasörleri de tara")
    parser.add_argument("--min-size", type=int, default=0, help="Bu boyuttan küçük dosyaları atla (byte)")
    parser.add_argument("--delete", action="store_true", help="Yinelenenleri sil (en eskisi/ilk bulunan korunur)")
    parser.add_argument("--move", type=str, metavar="KLASOR", help="Yinelenenleri belirtilen klasöre taşı")
    parser.add_argument("--dry-run", action="store_true", help="--delete ile birlikte: sadece ne silineceğini göster")
    args = parser.parse_args()

    print(f"Taranan klasörler: {', '.join(args.paths)}")
    files = collect_files(args.paths, args.recursive, args.min_size)
    print(f"Toplam {len(files)} dosya bulundu, analiz ediliyor...")

    duplicates = find_duplicates(files)
    report(duplicates)

    if duplicates and args.delete:
        print("\n--- Silme işlemi ---")
        delete_duplicates(duplicates, dry_run=args.dry_run)
    elif duplicates and args.move:
        print("\n--- Taşıma işlemi ---")
        move_duplicates(duplicates, args.move)


if __name__ == "__main__":
    main()
