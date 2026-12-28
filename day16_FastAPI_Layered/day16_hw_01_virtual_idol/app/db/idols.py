import json
import sqlite3


def list_idols(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute("SELECT id, name, image_urls FROM idols ORDER BY id").fetchall()
    return [{"id": row["id"], "name": row["name"],
             "image_urls": [f"/profiles/{name}" for name in json.loads(row["image_urls"])]} for row in rows]


def get_idol(connection: sqlite3.Connection, idol_id: int) -> dict | None:
    row = connection.execute("SELECT * FROM idols WHERE id = ?", (idol_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["image_urls"] = [f"/profiles/{name}" for name in json.loads(result.pop("image_urls"))]
    result["likes"] = json.loads(result["likes"])
    return result
