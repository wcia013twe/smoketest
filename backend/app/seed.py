# TenX Assessment — do not modify this header
import os
import random
import sqlite3
import uuid
from datetime import datetime, timezone, timedelta

random.seed(42)

_ADJECTIVES = ["silent", "loud", "bold", "quiet", "brave", "sharp", "dark", "bright", "calm", "wild", "swift", "steady", "clever", "fuzzy", "grumpy", "fancy", "crispy", "gloomy", "spicy", "dusty"]
_NOUNS = ["hawk", "pickle", "storm", "otter", "wolf", "crane", "badger", "ferret", "raven", "coyote", "falcon", "lynx", "moose", "panda", "gecko", "lemur", "narwhal", "bison", "marmot", "weasel"]
_TAKES = [
    "pineapple belongs on pizza and i will die on this hill",
    "rust is just c++ for people who like compiler errors",
    "tabs are better than spaces and the universe knows it",
    "oat milk lattes taste exactly like cardboard with ambition",
    "remote work killed productivity and no one will admit it",
    "standing desks are a scam invented by people who can't sit still",
    "the oxford comma is mandatory. not optional. mandatory.",
    "dark mode is worse for your eyes and science agrees with me",
    "linkedin is just twitter for people afraid of fun",
    "cats are better pets because they respect boundaries",
    "dogs are better pets because they actually like you",
    "functional programming is just math homework with better marketing",
    "anyone who codes without tests deserves their 3am bugs",
    "morning people are not better people, they're just louder",
    "the office was better before michael left",
    "sourdough bread is normal bread with a better agent",
    "kubernetes is overengineering for 99% of teams using it",
    "email was a mistake and slack is a worse mistake",
    "four-day work weeks would fix most of what is broken",
    "avocado toast was never why millennials couldn't buy houses",
    "cold brew coffee is just coffee water and i respect that",
    "python is readable until someone writes a generator expression",
    "agile is fine until someone books a two-hour standup",
    "airpods are antisocial headbands with a good PR team",
    "hot dogs are sandwiches. this is geometry, not opinion.",
    "naps should be legally protected up to 20 minutes",
    "javascript frameworks multiply because developers get bored",
    "blockchain solved a problem that didn't exist",
    "good documentation is worth more than a second developer",
    "cereal is a valid dinner and society needs to move on",
    "the metric system just makes more sense",
    "vim is great for people who never want to leave the terminal",
    "you can't trust a developer who hasn't deleted production data",
    "the cloud is just someone else's server with mystical branding",
    "semicolons in javascript are like seatbelts — optional until they matter",
    "every startup that says 'we're a family' means 'expect overtime'",
    "movie trailers have gotten better than the actual movies",
    "butter is better than margarine and the 1990s were wrong",
    "a/b testing everything is just being indecisive with graphs",
    "every framework that calls itself 'minimal' ships 800 dependencies",
    "the best bug you ever wrote is still running in production",
    "three monitors is a personality disorder, not a productivity setup",
    "cheddar is the most overrated cheese in north america",
    "open offices were invented to make introverts miserable",
    "git rebase is cleaner than merge and i'll explain it to anyone",
    "streaming services have more content and less to watch than cable did",
    "the phrase 'move fast and break things' mostly broke things",
    "overloading operators in python is a red flag, not cleverness",
    "anyone who centers their identity on their text editor needs a hobby",
    "the best keyboard is the one you stop noticing",
]


def seed_if_empty() -> None:
    db_path = os.environ.get("DATABASE_URL", "app.db")
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        cur = conn.cursor()
        if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
            return

        now = datetime.now(timezone.utc)
        user_ids = [str(uuid.UUID(int=i + 1)) for i in range(20)]
        usernames = [f"{a}_{n}" for a, n in zip(_ADJECTIVES, _NOUNS)]

        for uid, uname in zip(user_ids, usernames):
            age = timedelta(days=random.randint(30, 365))
            cur.execute(
                "INSERT INTO users (id, username, created_at) VALUES (?, ?, ?)",
                (uid, uname, (now - age).isoformat()),
            )

        authors = user_ids[:5] * 6 + user_ids[5:12] * 2 + user_ids[12:]
        authors = authors[:50]
        random.shuffle(authors)

        post_ids: list[int] = []
        for author_id, take in zip(authors, _TAKES):
            age_days = random.choices(range(90), weights=[max(1, 90 - d) for d in range(90)])[0]
            created = now - timedelta(days=age_days, hours=random.randint(0, 23))
            cur.execute(
                "INSERT INTO posts (author_id, content, created_at) VALUES (?, ?, ?)",
                (author_id, take, created.isoformat()),
            )
            pid = cur.lastrowid
            post_ids.append(pid)
            cur.execute(
                "INSERT INTO post_stats (post_id, upvotes, downvotes) VALUES (?, 0, 0)",
                (pid,),
            )

        high, moderate, low = post_ids[:10], post_ids[10:30], post_ids[30:45]
        used: set[tuple] = set()

        def cast_votes(targets, count_range, up_bias):
            for pid in targets:
                n = random.randint(*count_range)
                voters = random.sample(user_ids, min(n, len(user_ids)))
                for uid in voters:
                    if (uid, pid) not in used:
                        direction = "up" if random.random() < up_bias else "down"
                        vote_at = now - timedelta(hours=random.randint(1, 90 * 24))
                        cur.execute(
                            "INSERT INTO votes (user_id, post_id, direction, created_at) VALUES (?, ?, ?, ?)",
                            (uid, pid, direction, vote_at.isoformat()),
                        )
                        col = "upvotes" if direction == "up" else "downvotes"
                        cur.execute(
                            f"UPDATE post_stats SET {col} = {col} + 1, last_vote_at = ? WHERE post_id = ?",
                            (vote_at.isoformat(), pid),
                        )
                        used.add((uid, pid))

        cast_votes(high, (15, 20), 0.75)
        cast_votes(moderate, (3, 8), 0.55)
        cast_votes(low, (1, 2), 0.60)

        recent_targets = random.sample(high + moderate, 5)
        for i, pid in enumerate(recent_targets):
            uid = user_ids[-(i + 1)]
            if (uid, pid) not in used:
                vote_at = now - timedelta(hours=random.uniform(0.1, 5.5))
                cur.execute(
                    "INSERT INTO votes (user_id, post_id, direction, created_at) VALUES (?, ?, ?, ?)",
                    (uid, pid, "up", vote_at.isoformat()),
                )
                cur.execute(
                    "UPDATE post_stats SET upvotes = upvotes + 1, last_vote_at = ? WHERE post_id = ?",
                    (vote_at.isoformat(), pid),
                )
                used.add((uid, pid))

        conn.commit()
    finally:
        conn.close()
