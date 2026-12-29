#!/usr/bin/env python3
"""記事ページの問い合わせ欄に、公式LINEの友だち追加ボタンを入れる。

使い方（リポジトリの一番上のフォルダで実行）:
  python3 -B scripts/apply_line_cta.py           # 未設置の記事に入れ、台帳の SHA-256 も更新する
  python3 -B scripts/apply_line_cta.py --check   # 未設置の記事を表示するだけ（変更しない）

何度実行しても結果は同じ（設置済みの記事は変更しない）。
LINE の URL を変えるときは LINE_URL を直して実行すると、設置済みの記事も書き換わる。
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEWS = ROOT / "news"
INDEX = NEWS / "articles_index.json"
LINE_URL = "https://lin.ee/WDgzRKl"

ANCHOR = re.compile(r'<a class="cta" href="\.\./index\.html#contact">[^<]*</a>')
START = "<!-- LINE_CTA_START -->"
END = "<!-- LINE_CTA_END -->"
BLOCK = f"""{START}
<p style="margin:22px 0 10px;">公式LINEで友だち追加をすると、親なきあとに関する制度のお知らせを受け取れます。ご相談の希望もトークから送れます。</p>
<a class="cta" style="background:#fff;color:var(--green-d);border:2px solid var(--green);" href="{LINE_URL}" target="_blank" rel="noopener">LINEで友だち追加する</a>
{END}"""


def sha256(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def with_cta(text: str, name: str) -> str:
    """問い合わせボタンの直後に LINE の案内を置いた HTML を返す。"""
    if START in text:
        return re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: BLOCK, text, flags=re.S)
    if len(ANCHOR.findall(text)) != 1:
        raise SystemExit(f"問い合わせボタンが1つではありません: {name}")
    return ANCHOR.sub(lambda m: m.group(0) + "\n" + BLOCK, text)


def main() -> int:
    check = "--check" in sys.argv[1:]
    index_text = INDEX.read_bytes().decode("utf-8")
    pending = {}
    for path in sorted(NEWS.glob("20*.html")):
        old = path.read_bytes().decode("utf-8")
        new = with_cta(old, path.name)
        if new == old:
            continue
        old_sha, new_sha = sha256(old), sha256(new)
        if index_text.count(old_sha) != 1:
            raise SystemExit(f"台帳の SHA-256 と記事が一致しません: {path.name}")
        index_text = index_text.replace(old_sha, new_sha)
        pending[path] = new
    for path in pending:
        print(("未設置: " if check else "設置: ") + path.name)
    if check:
        return 1 if pending else 0
    for path, text in pending.items():
        path.write_bytes(text.encode("utf-8"))
    if pending:
        INDEX.write_bytes(index_text.encode("utf-8"))
    print(f"{len(pending)}件を更新しました。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
