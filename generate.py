import sqlite3
import random
import argparse

DB_FILE = "markov_stats.db"

def get_next_char(cur, prefix, max_n):
    for n in range(min(len(prefix), max_n), 0, -1):
        sub_pr = prefix[-n:]
        cur.execute("""
            SELECT next_char, probability 
            FROM probabilities 
            WHERE n = ? AND prefix = ?
        """, (n, sub_pr))
        
        rows = cur.fetchall()
        if rows:
            chars = [row[0] for row in rows]
            probs = [row[1] for row in rows]
            return random.choices(chars, weights=probs, k=1)[0]
    
    return " "

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix-size", type=int, default=13)
    parser.add_argument("--prompt", type=str, required=True)
    args = parser.parse_args()
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("PRAGMA query_only = ON")
    result = args.prompt
    for i in range(200):
        next_char = get_next_char(cur, result, args.prefix_size)
        result += next_char

    print(result)
    
    conn.close()

if __name__ == "__main__":
    main()
