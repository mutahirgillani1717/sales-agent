import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("shop.db")

def setup():
    con = sqlite3.connect(DB)
    with con:
        con.execute("CREATE TABLE IF NOT EXISTS prices (service TEXT PRIMARY KEY, price INTEGER)")
        con.execute("CREATE TABLE IF NOT EXISTS leads (name TEXT, email TEXT, need TEXT)")
        con.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?)",
                        [("website", 300), ("chatbot", 500), ("seo", 150)])
    con.close()

def get_price(service):
    con = sqlite3.connect(DB)
    row = con.execute("SELECT price FROM prices WHERE service = ?", (service.lower(),)).fetchone()
    con.close()
    return row[0] if row else None

def save_lead(name, email, need):
    con = sqlite3.connect(DB)
    with con:
        con.execute("INSERT INTO leads VALUES (?, ?, ?)", (name, email, need))
    con.close()

if __name__ == "__main__":
    setup()
    print("Website price:", get_price("website"))
    print("Logo price:", get_price("logo"))
    save_lead("Alex", "alex@example.com", "chatbot")
    print("Lead saved")