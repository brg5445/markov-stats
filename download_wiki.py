from datasets import load_dataset
import os

ds = load_dataset("its5Q/wikireading", split="train", streaming=True)

os.makedirs("russian_texts", exist_ok=True)

total = 0
target = 64 * 1024 * 1024
download_count = 0

for i, ex in enumerate(ds):
    if total >= target:
        break

    text = ex.get('text', '')
    if not text:
        continue

    filename = f"russian_texts/chapter_{i}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(text)
    
    size = len(text.encode('utf-8'))
    total += size
    download_count += 1

    if download_count % 100 == 0:
        current_mb = total / (1024 * 1024)
        print(f"Сохранено {download_count} глав, всего {current_mb:.1f} MB")

final = total / (1024 * 1024)
print(f"Общий объём: {final:.2f} MB")