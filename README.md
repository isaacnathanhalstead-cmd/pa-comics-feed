# Penny Arcade comics-only RSS feed

Filters https://www.penny-arcade.com/feed down to comic items only (no news posts)
and puts the full strip image in each item.

Feed: https://isaacnathanhalstead-cmd.github.io/pa-comics-feed/feed.xml

A GitHub Actions workflow rebuilds `docs/feed.xml` every 3 hours; GitHub Pages serves it
from the `/docs` folder. Run locally with `python3 build_feed.py` (Python 3.9+, no extra packages).
