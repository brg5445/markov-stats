import os
import glob
import sqlite3
from collections import defaultdict, Counter

DB_FILE = "markov_stats.db"
TEXT_DIR = "russian_texts"
MAX_N = 13
ALLOWED_CHARS = set("абвгдеёжзийклмнопрстуфхцчшщъыьэюя .,!?")

def init_db(conn):
    cur = conn.cursor()
    cur.execute("PRAGMA synchronous = OFF")
    cur.execute("PRAGMA journal_mode = MEMORY")
    cur.execute("PRAGMA temp_store = MEMORY")
    cur.execute("PRAGMA cache_size = -2000000")
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ngrams (
            n INTEGER,
            prefix TEXT,
            next_char TEXT,
            count INTEGER,
            PRIMARY KEY (n, prefix, next_char)
        ) WITHOUT ROWID
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS char_counts (
            char TEXT PRIMARY KEY,
            count INTEGER
        ) WITHOUT ROWID
    """)
    conn.commit()

def clean(text):
    text = text.lower()
    return ''.join(ch for ch in text if ch in ALLOWED_CHARS)

def process_file(conn, filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        raw_text = f.read()
    
    text = clean(raw_text)
    if not text:
        return

    cur = conn.cursor()

    char_count = Counter(text)
    batch = [(ch, count) for ch, count in char_count.items()]
    cur.executemany("""
        INSERT INTO char_counts (char, count) VALUES (?, ?)
        ON CONFLICT(char) DO UPDATE SET count = count + excluded.count
    """, batch)

    for n in range(1, MAX_N + 1):
        if n >= len(text):
            continue
        
        ngram_count = defaultdict(int)
        for i in range(n, len(text)):
            ngram_count[(text[i-n:i], text[i])] += 1

        batch = [(n, prefix, next_char, count) for (prefix, next_char), count in ngram_count.items()]
        
        cur.executemany("""
            INSERT INTO ngrams (n, prefix, next_char, count)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(n, prefix, next_char) DO UPDATE SET count = count + excluded.count
        """, batch)
    
    conn.commit()

def main():
    conn = sqlite3.connect(DB_FILE)
    init_db(conn)

    files = glob.glob(os.path.join(TEXT_DIR, "*.txt"))
    files.sort()

    for i, filepath in enumerate(files):
        process_file(conn, filepath)

    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS prefix_counts")
    cur.execute("""
        CREATE TABLE prefix_counts AS
        SELECT n, prefix, SUM(count) as prefix_count
        FROM ngrams
        GROUP BY n, prefix
    """)
    cur.execute("CREATE UNIQUE INDEX idx_prefix ON prefix_counts(n, prefix)")
    
    cur.execute("DROP TABLE IF EXISTS probabilities")
    cur.execute("""
        CREATE TABLE probabilities AS
        SELECT 
            n.n, 
            n.prefix, 
            n.next_char, 
            n.count AS ngram_count,
            p.prefix_count,
            CAST(n.count AS REAL) / p.prefix_count AS probability
        FROM ngrams n
        JOIN prefix_counts p ON n.n = p.n AND n.prefix = p.prefix
    """)
    
    cur.execute("CREATE INDEX idx_prob_prefix ON probabilities(n, prefix)")
    cur.execute("CREATE INDEX idx_prob_next ON probabilities(next_char)")
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    main()
